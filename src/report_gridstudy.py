"""
Lift grid study, analysed as pre-registered in VALIDATION_PLAN.md
("Lift grid study" section).

    python src/report_gridstudy.py v011     (or v012: the winning method)

Richardson extrapolation in plain words: if the grid is fine enough, the error
of a result shrinks like C * h^p as the cell size h shrinks (here h ~ 1/D).
With three grids we can solve for the three unknowns (the exact answer f_inf,
C, and the order p) and so "extrapolate to an infinitely fine grid".
The Grid Convergence Index (GCI) turns the difference between the two finest
grids into a conservative error bar (safety factor 1.25).
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
CONV_TOL = 0.02
P_RANGE = (0.5, 4.0)


def load(n):
    p = os.path.join(FIG, f"{n}_results.json")
    return json.load(open(p)) if os.path.exists(p) else None


def richardson(Ds, fs):
    """Ds ascending (coarse -> fine). Fit f = f_inf + C D^-p exactly through 3 points."""
    (D1, D2, D3), (f1, f2, f3) = Ds, fs
    num, den = f1 - f2, f2 - f3
    out = dict(D=list(Ds), values=list(fs))
    if den == 0 or num / den <= 0:
        out.update(reliable=False, reason="oscillatory or no change between grids")
        return out
    ratio = num / den
    g = lambda p: (D1**-p - D2**-p) / (D2**-p - D3**-p) - ratio
    try:
        p = brentq(g, 0.01, 20.0)
    except ValueError:
        out.update(reliable=False, reason="no order p found in 0.01-20")
        return out
    C = (f2 - f3) / (D2**-p - D3**-p)
    finf = f3 - C * D3**-p
    r = D3 / D2
    gci = 1.25 * abs(f3 - f2) / abs(f3) / (r**p - 1)
    ok = P_RANGE[0] <= p <= P_RANGE[1]
    out.update(p=p, f_inf=finf, GCI_fine=gci, reliable=bool(ok),
               reason=None if ok else f"order p = {p:.2f} outside {P_RANGE}")
    return out


def main(method, addition=False):
    pre = {"v011": "v011_", "v012": "v012_"}[method]
    rep = dict(method=method)
    for re, grids in [(100, (20, 30, 40, 60)), (200, (20, 30, 40, 60) if addition else (20, 30, 40))]:
        vals = {}
        for D in grids:
            name = f"{pre}re{re}_D{D}" if D in (20, 40) else f"gs_{method}_re{re}_D{D}"
            r = load(name)
            if r:
                vals[D] = dict(name=name, St=r["St"], Cd=r["Cd_mean"], Cl=r["Cl_amp"])
        block = dict(values=vals)
        Ds = sorted(vals)
        if len(Ds) >= 3:
            use = Ds[-3:]
            for q in ("Cl", "St", "Cd"):
                rr = richardson(use, [vals[D][q] for D in use])
                if not rr["reliable"]:
                    fsv = [vals[D][q] for D in use]
                    rr["error_bar_rel"] = (max(fsv) - min(fsv)) / abs(fsv[-1])
                else:
                    rr["error_bar_rel"] = rr["GCI_fine"]
                block[f"richardson_{q}"] = rr
        if 40 in vals and 60 in vals:
            d = abs(vals[40]["Cl"] - vals[60]["Cl"]) / vals[60]["Cl"]
            block["Cl_D40_vs_D60"] = d
            if d < CONV_TOL:
                block["lift_converged_grid"] = 40
            else:
                ok = [D for D in (20, 30) if abs(vals[D]["Cl"] - vals[60]["Cl"]) / vals[60]["Cl"] < CONV_TOL]
                block["lift_converged_grid"] = min(ok) if ok else "none below D = 60"
            block["verdict_D40"] = "CONVERGED" if d < CONV_TOL else "NOT CONVERGED"
        if re == 200 and 60 not in vals and "richardson_Cl" in block:
            e = block["richardson_Cl"]["error_bar_rel"]
            block["verdict_D40"] = "CONVERGED (Richardson estimate)" if e < CONV_TOL else "FLAGGED"
        if 30 in vals and 60 in vals:
            block["Cl_D30_vs_D60"] = abs(vals[30]["Cl"] - vals[60]["Cl"]) / vals[60]["Cl"]
        if "richardson_Cl" in block:
            block["power_error_bar_rel_first_estimate"] = 2 * block["richardson_Cl"]["error_bar_rel"]
        rep[f"Re{re}"] = block
    tag = f"gridstudy_{method}" + ("_with_re200_D60" if addition else "")
    json.dump(rep, open(os.path.join(FIG, f"{tag}.json"), "w"), indent=2)
    print(json.dumps(rep, indent=2))

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for k, re in enumerate((100, 200)):
        b = rep[f"Re{re}"]
        Ds = sorted(b["values"])
        h = [1 / D for D in Ds]
        ax[k].plot(h, [b["values"][D]["Cl"] for D in Ds], "o-", label="Cl amplitude")
        rr = b.get("richardson_Cl")
        if rr and rr.get("reliable"):
            hh = np.linspace(0, max(h), 50)
            ax[k].plot(hh, rr["f_inf"] + (rr["values"][-1] - rr["f_inf"]) * (hh * rr["D"][-1]) ** rr["p"],
                       "--", color="0.5", label=f"Richardson fit, p = {rr['p']:.2f}")
            ax[k].plot(0, rr["f_inf"], "*", ms=12, color="C3", label=f"extrapolated {rr['f_inf']:.3f}")
        ax[k].set_xlabel("grid spacing h = 1/D (D = cells per diameter)")
        ax[k].set_ylabel("lift amplitude Cl'")
        ax[k].set_title(f"Re = {re}")
        ax[k].set_xlim(left=-0.002)
        ax[k].legend(fontsize=8)
    fig.suptitle(f"Lift grid study ({method})")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{tag}.png"), dpi=130)


if __name__ == "__main__":
    # --addition: include the Re 200 D = 60 run (owner decision, D30 adoption test);
    # writes gridstudy_<method>_with_re200_D60.* and leaves the original report untouched
    main(sys.argv[1], addition="--addition" in sys.argv)
