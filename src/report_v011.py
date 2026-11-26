"""
Grade the v0.1.1 validation exactly as pre-registered in VALIDATION_PLAN.md
(v0.1.1 section): targets per run, grid checks, convergence improvement vs
v0.1, and the square angle check. Makes the comparison figures.

    python src/report_v011.py    -> figures/v011_report.json, figures/v011_*.png
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analyze import GRID_TOL

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")


def load(n):
    p = os.path.join(FIG, f"{n}_results.json")
    return json.load(open(p)) if os.path.exists(p) else None


def gap(c, f, k):
    return abs(c[k] - f[k]) / abs(f[k])


rep = {}
QTY = [("St", "St"), ("Cd", "Cd_mean"), ("Cl", "Cl_amp")]

# ---- 1. per-run verdicts and grid checks for sets A (v011_) and B (v011fs_) ----
for tag, pre in [("A_final", "v011_"), ("B_freeslip", "v011fs_"), ("v01_a2", "")]:
    sfx = "_a2" if tag == "v01_a2" else ""
    runs = {}
    grid = {}
    for re in (100, 200):
        c, f = load(f"{pre}re{re}_D20{sfx}"), load(f"{pre}re{re}_D40{sfx}")
        for n, r in [(f"re{re}_D20", c), (f"re{re}_D40", f)]:
            if r:
                runs[n] = dict(St=r["St"], Cd=r["Cd_mean"], Cl=r["Cl_amp"],
                               grades=r["grades"], overall=r["overall"])
        if c and f:
            g = {q: gap(c, f, k) for q, k in QTY}
            g["grid_check"] = ("PASS" if g["St"] < GRID_TOL["St"] and g["Cd"] < GRID_TOL["Cd"]
                               else "FAIL")
            grid[f"Re{re}"] = g
    rep[tag] = dict(runs=runs, grid=grid)

# ---- 2. convergence improvement: B vs v0.1 (both free-slip) ----
old, new = rep["v01_a2"]["grid"], rep["B_freeslip"]["grid"]
if len(old) == 2 and len(new) == 2:
    pairs = [(re, q) for re in ("Re100", "Re200") for q in ("St", "Cd", "Cl")]
    smaller = sum(new[re][q] < old[re][q] for re, q in pairs)
    within = all(new[re]["grid_check"] == "PASS" for re in new)
    rep["convergence"] = dict(
        gaps_old={f"{re}_{q}": old[re][q] for re, q in pairs},
        gaps_new={f"{re}_{q}": new[re][q] for re, q in pairs},
        n_smaller=int(smaller), verdict="IMPROVED" if smaller >= 5 and within else "NOT IMPROVED")
    rep["convergence"]["gaps_final_config"] = {
        f"{re}_{q}": rep["A_final"]["grid"][re][q] for re, q in pairs
        if re in rep["A_final"]["grid"]}

# ---- 3. square angle check ----
def square_check(pre, D):
    cl = {}
    for a in (0, 2, 5):
        r = load(f"{pre}sq{a}_re200_D{D}")
        if r is None:
            return None
        cl[a] = r["Cl_mean"]
    s1 = (cl[2] - cl[0]) / 2.0
    s2 = (cl[5] - cl[2]) / 3.0
    S1 = abs(cl[0]) < 0.02
    S2 = (cl[2] - cl[0]) * (cl[5] - cl[2]) > 0
    S3 = (s1 * s2 > 0) and (0.5 <= s2 / s1 <= 2.0)
    return dict(Cl_mean=cl, slope1_per_deg=s1, slope2_per_deg=s2,
                ratio=s2 / s1 if s1 != 0 else None,
                S1=bool(S1), S2=bool(S2), S3=bool(S3),
                verdict="PASS" if (S1 and S2 and S3) else "FAIL")

rep["square"] = {
    "interp_D40 (graded)": square_check("v011_", 40),
    "interp_D20": square_check("v011_", 20),
    "staircase_D20 (comparison)": square_check("v011stair_", 20),
}

with open(os.path.join(FIG, "v011_report.json"), "w") as fh:
    json.dump(rep, fh, indent=2)
print(json.dumps(rep, indent=2))

# ---- figure: mean Cl vs angle ----
fig, ax = plt.subplots(figsize=(6, 4))
for key, lab, st in [("interp_D40 (graded)", "interpolated, D = 40", "o-"),
                     ("interp_D20", "interpolated, D = 20", "s--"),
                     ("staircase_D20 (comparison)", "staircase (v0.1), D = 20", "x:")]:
    r = rep["square"][key]
    if r:
        ax.plot([0, 2, 5], [r["Cl_mean"][a] for a in (0, 2, 5)], st, label=lab)
ax.axhline(0, color="0.7", lw=0.8)
ax.set_xlabel("square angle α (degrees)")
ax.set_ylabel("mean lift coefficient")
ax.set_title("Square, Re = 200: mean lift vs small angle")
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(FIG, "v011_square_Cl_vs_angle.png"), dpi=130)

# ---- figure: coarse-fine gaps, v0.1 vs v0.1.1 ----
if "convergence" in rep:
    c = rep["convergence"]
    keys = list(c["gaps_old"])
    x = range(len(keys))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    w = 0.27
    ax.bar([i - w for i in x], [100 * c["gaps_old"][k] for k in keys], w, label="v0.1 (staircase, free-slip)")
    ax.bar(list(x), [100 * c["gaps_new"][k] for k in keys], w, label="v0.1.1 interp, free-slip")
    if len(c["gaps_final_config"]) == len(keys):
        ax.bar([i + w for i in x], [100 * c["gaps_final_config"][k] for k in keys], w,
               label="v0.1.1 interp, open (final)")
    ax.set_xticks(list(x), [k.replace("_", "\n") for k in keys])
    ax.set_ylabel("|coarse − fine| / fine  (%)")
    ax.set_title("Grid convergence: gap between D = 20 and D = 40")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "v011_convergence.png"), dpi=130)
