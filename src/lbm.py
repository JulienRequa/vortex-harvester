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
  body       : bounce-back (no-slip). A population that would enter the
               solid is sent back where it came from, reversed. v0.1: halfway
               (staircase); v0.1.1: interpolated to the true wall position
               (Bouzidi et al. 2001).
  left       : Zou-He velocity inlet, u = (U, 0), with an absorbing layer
               behind it (Amendment 2: without it the inlet went unstable
               at tau = 0.524, run re200_D20).
  right      : zero-gradient outflow (copy from neighbour), with an
               absorbing "sponge" layer in front of it (see `sponge` in
               step()). Without the sponge, vortices leaving the domain made
               pressure pulses that echoed around the channel and ruined the
               forces (DEVLOG 2026-11-25, run re100_D20_v1).
               Option (2026-11-27): convective outflow (outlet_mode 1).
  top/bottom : v0.1: free-slip (mirror reflection: vertical velocity flips
               sign, horizontal kept, no wall friction). v0.1.1: open far
               field (incoming populations = free stream) + absorbing layers.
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
# TRT "magic" parameter (Ginzburg): LAMBDA = (tau+ - 1/2)(tau- - 1/2) = 3/16
# makes the bounce-back wall position independent of the viscosity.
TRT_LAMBDA = 3.0 / 16.0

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
def step(f_in, f_out, solid, qlink, interp, omega, omega_m, ux_inf, uy_inf,
         gy, fx_rows, fy_rows, tb_mode, sponge, outlet_mode, obuf):
    """
    Advance the flow by ONE time step (stream + collide), in place into f_out.

    f_in    : (9, ny, nx) post-collision populations from the previous step
    f_out   : (9, ny, nx) output array (post-collision populations, this step)
    solid   : (ny, nx) bool mask of the body
    qlink   : (9, ny, nx) float32. For a fluid node x whose neighbour x - c_i
              is solid, qlink[i, y, x] = q = where the true wall sits along
              that link, as a fraction of the link length measured from x
              (0 < q <= 1). Ignored when interp is False.
    interp  : True  = interpolated bounce-back (Bouzidi et al. 2001, v0.1.1):
                      the wall is where the shape really is;
              False = halfway bounce-back (v0.1): the wall is always half a
                      cell from the fluid node (staircase).
    omega   : 1 / tau+, relaxation rate of the symmetric part (sets viscosity)
    omega_m : 1 / tau-, relaxation rate of the antisymmetric part.
              omega_m = omega  -> BGK (v0.1, v0.1.1)
              tau- = 1/2 + LAMBDA / (tau+ - 1/2), LAMBDA = 3/16 -> TRT (v0.1.2)
    ux_inf, uy_inf : free-stream velocity (lattice units). It is imposed at the
              inlet, at open top/bottom edges, and is the target of the sponge.
              uy_inf = 0 for a fixed body; in the moving frame of v0.2 it
              will be -(body velocity).
    gy      : uniform body force per unit mass in y (lattice units). 0 for a
              fixed body. In the moving frame of v0.2, gy = -(body
              acceleration): the "fictitious" force you feel in an
              accelerating car. Added with the Guo forcing scheme.
    fx_rows, fy_rows : (ny,) scratch arrays; row y receives the force on the
                       body from that row. Summed afterwards -> total force.
    tb_mode : top/bottom boundaries. 0 = free-slip walls, 1 = periodic,
              2 = open (far field): populations coming in from outside are
              set to the free-stream equilibrium.
    sponge  : (ny, nx) array, 0 almost everywhere. Where > 0 (an absorbing
              "sponge" layer near the domain edges) populations are pulled a
              fraction sponge[y, x] of the way towards the free-stream
              equilibrium every step. This soaks up pressure (sound) waves so
              they cannot bounce around the domain.
    outlet_mode : 0 = zero-gradient outflow (copy the last column; default,
              all runs up to v0.2). 1 = CONVECTIVE outflow (added
              2026-11-27 for the Sohankar-domain test): the populations that
              would come from a virtual column just beyond the outlet are
              taken from obuf, which update_convective_outlet() advances
              with the convective equation df/dt + Uc df/dx = 0.
    obuf    : (9, ny) populations of that virtual column (outlet_mode 1 only;
              pass any (9, ny) array otherwise).

    The rows (y) are processed in parallel on all CPU cores (prange).
    """
    ny = f_in.shape[1]
    nx = f_in.shape[2]

    for y in prange(ny):
        fl = np.empty(9)       # the 9 populations arriving at this node
        feq = np.empty(9)      # their local equilibrium
        src = np.zeros(9)      # forcing source term (stays 0 when gy == 0)
        # free-stream equilibrium (rho = 1, u = u_inf)
        feq_inf = np.empty(9)
        usq_inf = ux_inf * ux_inf + uy_inf * uy_inf
        for i in range(9):
            cu = CX[i] * ux_inf + CY[i] * uy_inf
            feq_inf[i] = W[i] * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * usq_inf)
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

                if ys < 0 or ys >= ny:
                    if tb_mode == 1:
                        # periodic: wrap around
                        ys = ys % ny
                    elif tb_mode == 2:
                        # open far field: what comes in from outside is
                        # undisturbed free stream
                        fl[i] = feq_inf[i]
                        continue
                    else:
                        # free-slip wall: the population came off the wall as
                        # a mirror image of one that hit it from beside us
                        j = MIRROR_Y[i]
                        ys = np.int64(y)

                # Right edge: outflow. No node beyond it, so reuse this column
                # (zero-gradient: "the flow keeps doing what it was doing").
                if xs >= nx:
                    if outlet_mode == 1:
                        # convective outflow: read the virtual column
                        fl[i] = obuf[j, ys]
                        continue
                    xs = np.int64(nx - 1)

                # Left edge: unknown populations, filled in by Zou-He below.
                if xs < 0:
                    fl[i] = 0.0
                    continue

                if solid[ys, xs]:
                    # BOUNCE-BACK: population o = OPP[i] left this node
                    # towards the body, hit the wall and comes back as i.
                    o = OPP[i]
                    fo = f_in[o, y, x]
                    if interp:
                        # Bouzidi linear interpolation. The wall is a fraction
                        # q of the way along the link. If q < 1/2 the wall is
                        # close: the bounced population "overshoots" our node,
                        # so we interpolate between this node and the next
                        # fluid node further away (x + c_i). If q >= 1/2 the
                        # wall is far: interpolate between what bounced and
                        # what is already here moving away from the wall.
                        q = qlink[i, y, x]
                        if q < 0.5:
                            xf = np.int64(x) + CX[i]
                            yf = np.int64(y) + CY[i]
                            if 0 <= xf < nx and 0 <= yf < ny and not solid[yf, xf]:
                                v = 2.0 * q * fo + (1.0 - 2.0 * q) * f_in[o, yf, xf]
                            else:
                                v = fo   # no second fluid node: plain bounce-back
                        else:
                            v = fo / (2.0 * q) + (2.0 * q - 1.0) / (2.0 * q) * f_in[i, y, x]
                    else:
                        v = fo           # halfway bounce-back (v0.1)
                    fl[i] = v
                    # MOMENTUM EXCHANGE: momentum c_o*fo went towards the wall,
                    # momentum c_i*v = -c_o*v came back, so the body received
                    # c_o*(fo + v). (Halfway case: v = fo -> 2*c_o*fo.)
                    fx_acc += CX[o] * (fo + v)
                    fy_acc += CY[o] * (fo + v)
                else:
                    fl[i] = f_in[j, ys, xs]

            # ---------------- 2. INLET (Zou-He) ---------------------------
            # At x = 0 the three populations moving right (1, 5, 8) are
            # unknown. Zou-He chooses them so that the node has exactly the
            # prescribed velocity (ux_inf, uy_inf), using the known
            # populations and the rule that non-equilibrium parts bounce back.
            if x == 0:
                rho_b = (fl[0] + fl[2] + fl[4]
                         + 2.0 * (fl[3] + fl[6] + fl[7])) / (1.0 - ux_inf)
                fl[1] = fl[3] + (2.0 / 3.0) * rho_b * ux_inf
                fl[5] = (fl[7] - 0.5 * (fl[2] - fl[4]) + (1.0 / 6.0) * rho_b * ux_inf
                         + 0.5 * rho_b * uy_inf)
                fl[8] = (fl[6] + 0.5 * (fl[2] - fl[4]) + (1.0 / 6.0) * rho_b * ux_inf
                         - 0.5 * rho_b * uy_inf)

            # ---------------- 3. MACROSCOPIC QUANTITIES -------------------
            rho = 0.0
            for i in range(9):
                rho += fl[i]
            ux = (fl[1] + fl[5] + fl[8] - fl[3] - fl[6] - fl[7]) / rho
            uy = (fl[2] + fl[5] + fl[6] - fl[4] - fl[7] - fl[8]) / rho
            if gy != 0.0:
                # Guo forcing: the velocity is taken half-way through the
                # force's action (+F/2), and a source term adds the force's
                # momentum to the populations.
                Fy = rho * gy
                uy += 0.5 * gy
                for i in range(9):
                    cu = CX[i] * ux + CY[i] * uy
                    src[i] = W[i] * (3.0 * (CY[i] - uy) * Fy + 9.0 * cu * CY[i] * Fy)
            usq = ux * ux + uy * uy

            # ---------------- 4. COLLISION (TRT; BGK if omega_m == omega) --
            # Split each population pair (i, opposite of i) into a symmetric
            # part (same in both directions: carries density and stress) and
            # an antisymmetric part (opposite: carries momentum flux). Relax
            # the symmetric part at rate omega (this sets the viscosity) and
            # the antisymmetric part at rate omega_m. BGK uses one rate for
            # both; TRT picks omega_m so that bounce-back walls sit at the
            # same place whatever the viscosity.
            for i in range(9):
                cu = CX[i] * ux + CY[i] * uy
                feq[i] = W[i] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * usq)
            for i in range(9):
                o = OPP[i]
                f_sym = 0.5 * (fl[i] + fl[o])
                f_asym = 0.5 * (fl[i] - fl[o])
                e_sym = 0.5 * (feq[i] + feq[o])
                e_asym = 0.5 * (feq[i] - feq[o])
                fpost = fl[i] - omega * (f_sym - e_sym) - omega_m * (f_asym - e_asym)
                if gy != 0.0:
                    # forcing term, split like the collision (TRT-consistent)
                    fpost += ((1.0 - 0.5 * omega) * 0.5 * (src[i] + src[o])
                              + (1.0 - 0.5 * omega_m) * 0.5 * (src[i] - src[o]))
                # ---------------- 5. SPONGE (only near edges) -------------
                sg = sponge[y, x]
                if sg > 0.0:
                    fpost += sg * (feq_inf[i] - fpost)
                f_out[i, y, x] = fpost

        fx_rows[y] = fx_acc
        fy_rows[y] = fy_acc


@njit(cache=True)
def update_convective_outlet(obuf, f_in, uc):
    """
    Advance the virtual column beyond the outlet by one step with the
    convective outflow condition (Sohankar et al. 1998 use it at their outlet):
        df/dt + Uc df/dx = 0,  discretised implicitly and upwind:
        f_N(new) = (f_N(old) + Uc * f_{N-1}(new)) / (1 + Uc)
    where N is the virtual column and N-1 the last real column (its current
    post-collision populations, f_in[:, :, nx-1]). Uc = convection speed in
    lattice units (cells per step); here the free-stream speed U.
    Called once per step, BEFORE step(), so the kernel reads a finished obuf.
    """
    nx = f_in.shape[2]
    for i in range(9):
        for y in range(f_in.shape[1]):
            obuf[i, y] = (obuf[i, y] + uc * f_in[i, y, nx - 1]) / (1.0 + uc)


def macroscopic(f):
    """Density and velocity fields from populations (NumPy, for output only)."""
    rho = f.sum(axis=0)
    ux = np.tensordot(CX.astype(np.float64), f, axes=1) / rho
    uy = np.tensordot(CY.astype(np.float64), f, axes=1) / rho
    return rho, ux, uy


def vorticity(ux, uy):
    """Vorticity  w = dv/dx - du/dy  (central differences, lattice units)."""
    return np.gradient(uy, axis=1) - np.gradient(ux, axis=0)
