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


# Registry: name -> shape function. Later steps add "square", "dsection",
# "triangle", "crescent", ... here.
SHAPES = {
    "circle": circle,
}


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
    if shape not in SHAPES:
        raise ValueError(f"Unknown shape '{shape}'. Known: {sorted(SHAPES)}")

    # Lattice node positions (node (i, j) sits at x = i, y = j)
    x = np.arange(nx, dtype=np.float64)
    y = np.arange(ny, dtype=np.float64)
    Xg, Yg = np.meshgrid(x, y)  # both have shape (ny, nx)

    # Coordinates relative to the body centre, in units of D
    dx = (Xg - xc) / D
    dy = (Yg - yc) / D

    # Rotating the body by +angle is the same as rotating every grid point
    # by -angle and then asking the un-rotated shape function.
    a = np.deg2rad(angle_deg)
    Xb = np.cos(a) * dx + np.sin(a) * dy
    Yb = -np.sin(a) * dx + np.cos(a) * dy

    return SHAPES[shape](Xb, Yb)
