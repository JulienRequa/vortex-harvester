"""
2D lattice Boltzmann solver: D2Q9 lattice, BGK collision, compiled with Numba.

THE IDEA IN ONE PARAGRAPH
Instead of solving the Navier-Stokes equations directly, the lattice Boltzmann
method (LBM) tracks "populations" f_i: at every grid node, f_i is the amount of
fluid moving with one of 9 fixed velocities c_i (rest, 4 straight, 4 diagonal
-> "D2Q9"). Each time step has two parts:
  1. STREAMING:  every population hops one node along its own velocity.
  2. COLLISION:  at each node, populations relax towards a local equilibrium
                 f_eq (what they would be if the fluid were perfectly settled
                 at the local density and velocity). How fast they relax is
                 set by tau, and tau sets the viscosity: nu = (tau - 1/2) / 3.
Density and velocity are just sums: rho = sum f_i,  rho*u = sum f_i c_i.
When the grid is fine enough and the flow slow enough (low Mach number),
this reproduces the incompressible Navier-Stokes equations.

UNITS
Everything here is in "lattice units": node spacing = 1, time step = 1,
reference density = 1. The speed of sound is c_s = 1/sqrt(3) ~ 0.577.
Physical meaning comes only through dimensionless numbers (Re, St, Cd, Cl).

BOUNDARIES (see VALIDATION_PLAN.md section 4 for the reasons)
  body       : halfway bounce-back (no-slip). A population that would enter
               the solid is sent back where it came from, reversed.
  left       : Zou-He velocity inlet, u = (U, 0), with an absorbing layer
               behind it (Amendment 2: without it the inlet went unstable
               at tau = 0.524, run re200_D20).
  right      : zero-gradient outflow (copy from neighbour), with an
               absorbing "sponge" layer in front of it (see `sponge` in
               step()). Without the sponge, vortices leaving the domain made
               pressure pulses that echoed around the channel and ruined the
               forces (DEVLOG 2026-11-25, run re100_D20_v1).
  top/bottom : free-slip (mirror reflection: vertical velocity flips sign,
               horizontal velocity is kept, so there is no wall friction).
               Periodic is available as an option.

IMPLEMENTATION NOTE ("pull" scheme)
We store post-collision populations in f_in. A node gathers ("pulls") each
incoming population from the neighbour it came from, then collides, and writes
the result to f_out. Streaming + collision happen in one pass over memory,
which is about twice as fast as doing them separately. Boundary rules are
applied while pulling.
"""

import numpy as np
from numba import njit, prange

# ---------------------------------------------------------------------------
# D2Q9 lattice constants
#
#   index:   0    1    2    3    4    5    6    7    8
#   dir  : rest   E    N    W    S   NE   NW   SW   SE
#
#        6   2   5
#         \  |  /
#        3 - 0 - 1
#         /  |  \
#        7   4   8
# ---------------------------------------------------------------------------
CX = np.array([0, 1, 0, -1, 0, 1, -1, -1, 1], dtype=np.int64)
CY = np.array([0, 0, 1, 0, -1, 1, 1, -1, -1], dtype=np.int64)

# Weights: rest 4/9, straight 1/9, diagonal 1/36 (they sum to 1)
W = np.array([4 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 9,
              1 / 36, 1 / 36, 1 / 36, 1 / 36])

# OPP[i] = direction opposite to i (used for bounce-back)
OPP = np.array([0, 3, 4, 1, 2, 7, 8, 5, 6], dtype=np.int64)

# MIRROR_Y[i] = direction i with its vertical component flipped (free-slip)
MIRROR_Y = np.array([0, 1, 4, 3, 2, 8, 7, 6, 5], dtype=np.int64)


def equilibrium(rho, ux, uy):
    """
    Equilibrium populations f_eq (NumPy version, used for initialisation).

    f_eq_i = w_i * rho * (1 + 3 (c_i.u) + 4.5 (c_i.u)^2 - 1.5 |u|^2)

    This is a Taylor expansion of the Maxwell-Boltzmann velocity distribution
    for small velocities, written on the 9 lattice directions.
    Returns an array of shape (9, ny, nx).
    """
    usq = ux**2 + uy**2
    feq = np.empty((9,) + rho.shape)
    for i in range(9):
        cu = CX[i] * ux + CY[i] * uy
        feq[i] = W[i] * rho * (1 + 3 * cu + 4.5 * cu**2 - 1.5 * usq)
    return feq


@njit(parallel=True, fastmath=True, cache=True)
def step(f_in, f_out, solid, omega, u_in, fx_rows, fy_rows, periodic_y, sponge):
    """
    Advance the flow by ONE time step (stream + collide), in place into f_out.

    f_in    : (9, ny, nx) post-collision populations from the previous step
    f_out   : (9, ny, nx) output array (post-collision populations, this step)
    solid   : (ny, nx) bool mask of the body
    omega   : 1 / tau, the relaxation rate
    u_in    : inlet velocity (lattice units)
    fx_rows, fy_rows : (ny,) scratch arrays; row y receives the force on the
                       body from that row. Summed afterwards -> total force.
    periodic_y : False = free-slip top/bottom walls; True = periodic
                 (what leaves through the top re-enters at the bottom)
    sponge  : (ny, nx) array, 0 almost everywhere. Where > 0 (an absorbing
              "sponge" layer near the domain edges) populations are pulled a
              fraction sponge[y, x] of the way towards the free-stream
              equilibrium (rho = 1, u = (u_in, 0)) every step. This soaks up
              pressure (sound) waves so they cannot bounce around the domain.

    The rows (y) are processed in parallel on all CPU cores (prange).
    """
    ny = f_in.shape[1]
    nx = f_in.shape[2]

    for y in prange(ny):
        fl = np.empty(9)       # the 9 populations arriving at this node
        # free-stream equilibrium (target of the sponge layer)
        feq_inf = np.empty(9)
        for i in range(9):
            cu = CX[i] * u_in
            feq_inf[i] = W[i] * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u_in * u_in)
        fx_acc = 0.0           # force on the body collected along this row
        fy_acc = 0.0

        for x in range(nx):
            if solid[y, x]:
                continue       # nothing to compute inside the body

            # ---------------- 1. STREAMING (pull) -------------------------
            for i in range(9):
                xs = np.int64(x) - CX[i]   # node this population comes FROM
                ys = np.int64(y) - CY[i]
                j = np.int64(i)            # which population we read there

                # Top / bottom, periodic: wrap around.
                if periodic_y:
                    ys = ys % ny
                # Top / bottom, free-slip: the population came off the wall
                # as a mirror image of one that hit it from the node beside us.
                elif ys < 0 or ys >= ny:
                    j = MIRROR_Y[i]
                    ys = np.int64(y)

                # Right edge: outflow. No node beyond it, so reuse this column
                # (zero-gradient: "the flow keeps doing what it was doing").
                if xs >= nx:
                    xs = np.int64(nx - 1)

                # Left edge: unknown populations, filled in by Zou-He below.
                if xs < 0:
                    fl[i] = 0.0
                    continue

                if solid[ys, xs]:
                    # BOUNCE-BACK: the population that left this node towards
                    # the body (direction OPP[i]) hit the wall halfway and
                    # came straight back as direction i.
                    o = OPP[i]
                    v = f_in[o, y, x]
                    fl[i] = v
                    # MOMENTUM EXCHANGE: it arrived with momentum c_o * v and
                    # left with -c_o * v, so the body received 2 * c_o * v.
                    fx_acc += 2.0 * CX[o] * v
                    fy_acc += 2.0 * CY[o] * v
                else:
                    fl[i] = f_in[j, ys, xs]

            # ---------------- 2. INLET (Zou-He) ---------------------------
            # At x = 0 the three populations moving right (1, 5, 8) are
            # unknown. Zou-He chooses them so that the node has exactly the
            # prescribed velocity (u_in, 0), using the known populations and
            # the rule that the non-equilibrium parts bounce back.
            if x == 0:
                rho_b = (fl[0] + fl[2] + fl[4]
                         + 2.0 * (fl[3] + fl[6] + fl[7])) / (1.0 - u_in)
                fl[1] = fl[3] + (2.0 / 3.0) * rho_b * u_in
                fl[5] = fl[7] - 0.5 * (fl[2] - fl[4]) + (1.0 / 6.0) * rho_b * u_in
                fl[8] = fl[6] + 0.5 * (fl[2] - fl[4]) + (1.0 / 6.0) * rho_b * u_in

            # ---------------- 3. MACROSCOPIC QUANTITIES -------------------
            rho = 0.0
            for i in range(9):
                rho += fl[i]
            ux = (fl[1] + fl[5] + fl[8] - fl[3] - fl[6] - fl[7]) / rho
            uy = (fl[2] + fl[5] + fl[6] - fl[4] - fl[7] - fl[8]) / rho
            usq = ux * ux + uy * uy

            # ---------------- 4. COLLISION (BGK) --------------------------
            # Relax each population a fraction omega of the way to equilibrium.
            for i in range(9):
                cu = CX[i] * ux + CY[i] * uy
                feq = W[i] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * usq)
                fpost = fl[i] + omega * (feq - fl[i])
                # ---------------- 5. SPONGE (only near edges) -------------
                sg = sponge[y, x]
                if sg > 0.0:
                    fpost += sg * (feq_inf[i] - fpost)
                f_out[i, y, x] = fpost

        fx_rows[y] = fx_acc
        fy_rows[y] = fy_acc


def macroscopic(f):
    """Density and velocity fields from populations (NumPy, for output only)."""
    rho = f.sum(axis=0)
    ux = np.tensordot(CX.astype(np.float64), f, axes=1) / rho
    uy = np.tensordot(CY.astype(np.float64), f, axes=1) / rho
    return rho, ux, uy


def vorticity(ux, uy):
    """Vorticity  w = dv/dx - du/dy  (central differences, lattice units)."""
    return np.gradient(uy, axis=1) - np.gradient(ux, axis=0)
