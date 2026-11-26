"""
One-page summary of the fixed-cylinder validation: each run's St, mean Cd and
Cl amplitude against the pre-registered acceptance bands.

    python src/summary_figure.py            -> figures/validation_summary.png (Amendment 1 runs)
    python src/summary_figure.py _a2        -> figures/validation_summary_a2.png (Amendment 2 runs)
"""
import sys
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analyze import TARGETS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
SUFFIX = sys.argv[1] if len(sys.argv) > 1 else ""
RUNS = [n + SUFFIX for n in ["re100_D20", "re100_D40", "re200_D20", "re200_D40"]]
RUNS = [n for n in RUNS if os.path.exists(os.path.join(FIG, f"{n}_results.json"))
        and "St" in json.load(open(os.path.join(FIG, f"{n}_results.json")))]  # skip runs with no result

res = {n: json.load(open(os.path.join(FIG, f"{n}_results.json"))) for n in RUNS}
qty = [("St", "St", "Strouhal number St"), ("Cd", "Cd_mean", "mean drag Cd"),
       ("Cl_amp", "Cl_amp", "lift amplitude Cl'")]

fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
for ax, (tkey, rkey, title) in zip(axes, qty):
    for k, re in enumerate([100, 200]):
        band = TARGETS[re][tkey]
        if band:
            ax.fill_between([k - 0.35, k + 0.35], band[0], band[1], color="g", alpha=0.15,
                            label="accept band" if k == 0 else None)
        for n, r in res.items():
            if int(r["Re"]) != re:
                continue
            dx = -0.12 if r["D"] == 20 else 0.12
            ax.plot(k + dx, r[rkey], "o" if r["D"] == 40 else "s",
                    color="C0" if r["D"] == 40 else "C1", ms=8,
                    label=f"D = {r['D']}" if (k, r["D"]) in [(0, 20), (0, 40)] else None)
        if re == 200 and not any(int(r["Re"]) == 200 and r["D"] == 20 for r in res.values()):
            ax.text(k, 0.02, "D = 20: blew up,\nno result", transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=8, color="C3")
    ax.set_xticks([0, 1], ["Re = 100", "Re = 200"])
    ax.set_xlim(-0.6, 1.6)
    ax.set_title(title)
axes[0].legend(fontsize=8, loc="upper left")
fig.suptitle("Fixed circular cylinder validation (2D LBM, 5% blockage)"
             + (", Amendment 2 (inlet + outlet absorbing layers)" if SUFFIX else ", Amendment 1"))
fig.tight_layout()
out = f"validation_summary{SUFFIX}.png"
fig.savefig(os.path.join(FIG, out), dpi=130)
print("saved figures/" + out)
