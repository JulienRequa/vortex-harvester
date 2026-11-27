"""
Body shapes as solid MASKS.

A mask is a 2D boolean array the same size as the simulation grid:
True = this lattice node is inside the solid body, False = fluid.

Every shape is a small function that answers one question:
    "Is the point (X, Y) inside the body?"
where X, Y are measured
    - from the body's reference centre,
    - in units of the characteristic size D (so the shape is the same on any grid),
    - in the BODY's own frame (already un-rotated).

make_mask() takes care of the grid, the position of the body, and rotation,
so new shapes only need the geometry.

Adding a new shape (square, D-section, triangle, crescent, custom ...):
    1. write   def my_shape(X, Y): return <boolean array>
       using X (streamwise, flow goes towards +X) and Y (transverse),
       with the body's size D = 1;
    2. add it to SHAPES below.
The rotation angle (needed later for the quasi-steady model, where we measure
forces on a fixed body tilted by a small angle) then works automatically.
"""

import numpy as np


def circle(X, Y):
    """Circular cylinder of diameter 1 (radius 0.5) centred on the origin."""
    return X**2 + Y**2 < 0.25


def square(X, Y):
    """Square of side 1 centred on the origin (flat face towards the flow at 0 deg)."""
    return (np.abs(X) < 0.5) & (np.abs(Y) < 0.5)


from crescent import Crescent

# Registry: name -> shape function.
SHAPES = {
    "circle": circle,
    "square": square,
    # OpUM_P of Terrington, Thompson & Hourigan 2025 (CRESCENT_SPEC.md);
    # hollow side upstream. Added 2026-11-27 for the geometry check only:
    # no flow runs until the hard gate is lifted.
    "crescent": Crescent(),
}


def inside(px, py, D, xc, yc, shape="circle", angle_deg=0.0):
    """
    Is the point (px, py) (lattice units, any real numbers, arrays allowed)
    inside the body? Used for the mask (at nodes) and for locating the wall
    between nodes (link_fractions).
    """
    if shape not in SHAPES:
        raise ValueError(f"Unknown shape '{shape}'. Known: {sorted(SHAPES)}")
    dx = (np.asarray(px, dtype=np.float64) - xc) / D
    dy = (np.asarray(py, dtype=np.float64) - yc) / D
    # Rotating the body by +angle is the same as rotating every point by
    # -angle and then asking the un-rotated shape function.
    a = np.deg2rad(angle_deg)
    Xb = np.cos(a) * dx + np.sin(a) * dy
    Yb = -np.sin(a) * dx + np.cos(a) * dy
    return SHAPES[shape](Xb, Yb)


def link_fractions(solid, D, xc, yc, shape="circle", angle_deg=0.0, n_bisect=20):
    """
    For interpolated bounce-back: where exactly is the wall along each
    fluid->solid link?

    For every fluid node x and direction i such that the neighbour x - c_i is
    solid, find q in (0, 1] with the wall at x - q*c_i. We know the point at
    q = 0 (node x) is outside the body and the point at q = 1 (the solid
    node) is inside, so we halve the interval n_bisect times
    (20 halvings -> error below one millionth of a cell).

    Returns q as a float32 array (9, ny, nx), -1 where there is no such link.
    Also returns the number of links found.
    """
    from lbm import CX, CY     # same lattice directions as the solver
    ny, nx = solid.shape
    q = -np.ones((9, ny, nx), dtype=np.float32)
    n_links = 0
    Y, X = np.nonzero(~solid)  # all fluid nodes
    for i in range(1, 9):
        xs, ys = X - CX[i], Y - CY[i]
        ok = (xs >= 0) & (xs < nx) & (ys >= 0) & (ys < ny)
        xf, yf = X[ok], Y[ok]
        hit = solid[ys[ok], xs[ok]]
        xf, yf = xf[hit], yf[hit]
        if len(xf) == 0:
            continue
        lo = np.zeros(len(xf))      # outside (fluid side)
        hi = np.ones(len(xf))       # inside (solid side)
        for _ in range(n_bisect):
            mid = 0.5 * (lo + hi)
            ins = inside(xf - mid * CX[i], yf - mid * CY[i], D, xc, yc, shape, angle_deg)
            hi = np.where(ins, mid, hi)
            lo = np.where(ins, lo, mid)
        q[i, yf, xf] = 0.5 * (lo + hi)
        n_links += len(xf)
    return q, n_links


def make_mask(nx, ny, D, xc, yc, shape="circle", angle_deg=0.0):
    """
    Build the solid mask on an (ny, nx) grid.

    nx, ny     : grid size in lattice nodes (x = streamwise, y = transverse)
    D          : characteristic body size in lattice cells (diameter for a circle)
    xc, yc     : position of the body's reference centre, in lattice units
    shape      : key in SHAPES
    angle_deg  : body rotation, counter-clockwise, in degrees

    Returns a boolean array solid[y, x].
    """
    # Lattice node positions (node (i, j) sits at x = i, y = j)
    Xg, Yg = np.meshgrid(np.arange(nx, dtype=np.float64), np.arange(ny, dtype=np.float64))
    return inside(Xg, Yg, D, xc, yc, shape, angle_deg)
