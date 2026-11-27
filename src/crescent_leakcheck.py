"""
Geometry-only check of the crescent (OpUM_P) on the lattice: NO flow is
simulated. Owner-approved 2026-11-27 (hard gate stays closed for flow runs).

    python src/crescent_leakcheck.py

For D = 40, 60, 80 and a few sub-cell placements of the body:
- thickness of the body in cells (max, from the geometry);
- solid nodes, and their total area vs the exact area;
- LEAKS: a lattice link between two FLUID nodes whose straight segment
  passes through the body. The solver never sees the body there, so flow
  goes straight through it. Counted on the 4 link directions (each link
  once), by testing 15 points along the segment;
- where the leaks are: distance from the nearest tip, in units of D;
- wall links whose interpolation partner is missing (plain bounce-back
  fallback, as counted in run_fixed.py);
- pieces: number of separate solid pieces (8-neighbour connectivity).
Writes figures/crescent_leakcheck.json and a zoomed picture per grid.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

import lbm
from shapes import make_mask, inside, link_fractions, SHAPES

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
SHIFTS = [(0.0, 0.0), (0.5, 0.0), (0.0, 0.5), (0.25, 0.25), (0.5, 0.5)]   # cells (x, y)
DIRS = [(1, 0), (0, 1), (1, 1), (1, -1)]
N_SAMPLE = 15


def check(D, sx, sy):
    cres = SHAPES["crescent"]
    nx, ny = int(2 * D), int(2 * D)               # small window around the body is enough
    xc, yc = nx / 2 + sx, (ny - 1) / 2 + sy
    solid = make_mask(nx, ny, D, xc, yc, "crescent")
    fluid = ~solid
    leaks = []
    ys_, xs_ = np.nonzero(fluid)
    for dx, dy in DIRS:
        x2, y2 = xs_ + dx, ys_ + dy
        ok = (x2 >= 0) & (x2 < nx) & (y2 >= 0) & (y2 < ny)
        x1, y1, x2, y2 = xs_[ok], ys_[ok], x2[ok], y2[ok]
        both = fluid[y2, x2]
        x1, y1, x2, y2 = x1[both], y1[both], x2[both], y2[both]
        # only links near the body can cross it
        near = (np.abs(x1 - xc) < 0.5 * D) & (np.abs(y1 - yc) < 0.6 * D)
        x1, y1, x2, y2 = x1[near], y1[near], x2[near], y2[near]
        hit = np.zeros(len(x1), dtype=bool)
        for t in np.linspace(0, 1, N_SAMPLE + 2)[1:-1]:
            hit |= inside(x1 + t * dx, y1 + t * dy, D, xc, yc, "crescent")
        for a, b in zip(x1[hit], y1[hit]):
            leaks.append((float(a + 0.5 * dx), float(b + 0.5 * dy)))
    # distance of each leak from the nearest tip, in D (tips at y = +-0.5 D)
    if leaks:
        L = np.array(leaks)
        dtip = 0.5 - np.abs((L[:, 1] - yc) / D)
        leak_from_tip_max = float(dtip.max())
    else:
        leak_from_tip_max = 0.0
    q, nlinks = link_fractions(solid, D, xc, yc, "crescent")
    nfb = 0
    for i in range(1, 9):
        yy, xx = np.nonzero((q[i] >= 0) & (q[i] < 0.5))
        x2, y2 = xx + lbm.CX[i], yy + lbm.CY[i]
        bad = (x2 < 0) | (x2 >= nx) | (y2 < 0) | (y2 >= ny)
        bad[~bad] = solid[y2[~bad], x2[~bad]]
        nfb += int(bad.sum())
    pieces = int(ndimage.label(solid, structure=np.ones((3, 3)))[1])
    exact_area = abs(np.trapz(cres.Y, cres.X)) * D * D   # polygon area (shoelace via trapz)
    return dict(D=D, shift_cells=[sx, sy], thickness_max_cells=float(cres.info["thickness"].max() * D),
                solid_nodes=int(solid.sum()), exact_area_cells=float(exact_area),
                leaks=len(leaks), leak_max_distance_from_tip_D=leak_from_tip_max,
                wall_links=int(nlinks), fallback_links=nfb, solid_pieces=pieces), solid, leaks, (xc, yc)


def main():
    out = []
    fig, ax = plt.subplots(1, 3, figsize=(12, 5))
    for k, D in enumerate((40, 60, 80)):
        for sx, sy in SHIFTS:
            r, solid, leaks, (xc, yc) = check(D, sx, sy)
            out.append(r)
            print(r)
            if (sx, sy) == (0.0, 0.0):
                cres = SHAPES["crescent"]
                a = ax[k]
                a.imshow(solid, origin="lower", cmap="Greys", interpolation="nearest")
                a.plot(cres.X * D + xc, cres.Y * D + yc, "C0", lw=0.8)
                if leaks:
                    L = np.array(leaks)
                    a.plot(L[:, 0], L[:, 1], "r.", ms=3, label=f"{len(leaks)} leaking links")
                    a.legend(fontsize=8, loc="lower right")
                a.set_xlim(xc - 0.2 * D, xc + 0.1 * D)
                a.set_ylim(yc + 0.3 * D, yc + 0.52 * D)        # zoom on the upper tip
                a.set_title(f"D = {D}: upper tip (grey = solid nodes)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "crescent_leakcheck.png"), dpi=120)
    json.dump(out, open(os.path.join(FIG, "crescent_leakcheck.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
