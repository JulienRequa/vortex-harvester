"""
Amendment 2 pre-registered check: centreline streamwise velocity 3D upstream
of the cylinder centre must differ between the Amendment 1 and Amendment 2
fine runs by less than 0.5% of U (final snapshots).

    python src/check_inlet_layer.py re100_D40 re100_D40_a2
"""
import json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = {}
for n in sys.argv[1:3]:
    cfg = json.load(open(os.path.join(REPO, "runs", n, "config.json")))
    f = np.load(os.path.join(REPO, "runs", n, "fields.npz"))
    x = int(round(cfg["xc"] - 3 * cfg["D"]))
    yc = cfg["yc"]
    y0, y1 = int(np.floor(yc)), int(np.ceil(yc))   # centreline lies between two rows
    out[n] = float(0.5 * (f["ux"][y0, x] + f["ux"][y1, x]) / cfg["U"])
a, b = (out[k] for k in sys.argv[1:3])
res = dict(ux_over_U=out, difference_over_U=abs(b - a), limit=0.005,
           grade="PASS" if abs(b - a) < 0.005 else "FAIL")
print(json.dumps(res, indent=2))
json.dump(res, open(os.path.join(REPO, "figures", "inlet_layer_check.json"), "w"), indent=2)
