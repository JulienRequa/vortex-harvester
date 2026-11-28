"""
Grade the crescent grid rule, CORNERED_VALIDATION_PLAN.md §2 (written
2026-11-27 before any crescent flow run).

    python src/report_crescent_grid.py  -> figures/crescent_grid_report.json

Crescent grid = smallest grid whose St, mean Cd and rms Cl are all within
5% (inclusive) of the next finer grid. D80 cannot qualify. None -> STOP.
"""
import json
import math
import os

from rules import within_abs   # inclusive 'within' (RULE_AUDIT fix 4)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
GRIDS = (40, 60, 80)
TOL = 0.05
NO_SHED = 1e-3
QTY = ("St", "Cd_mean", "Cl_rms")


def load(D):
    p = os.path.join(FIG, f"crF_re100_D{D}_a0_results.json")
    if not os.path.exists(p):
        return None
    r = json.load(open(p))
    ok = all(isinstance(r.get(q), (int, float)) and math.isfinite(r[q]) for q in QTY)
    return r if ok else dict(incomplete=True)


def compare(c, f):
    """c, f: result dicts (coarse, fine). Returns dict with per-quantity diffs and verdict."""
    if c is None or f is None:
        return dict(verdict="MISSING")
    if c.get("incomplete") or f.get("incomplete"):
        return dict(verdict="DOES NOT QUALIFY", reason="run not completed")
    if c["Cl_rms"] < NO_SHED or f["Cl_rms"] < NO_SHED:
        return dict(verdict="DOES NOT QUALIFY", reason="no shedding")
    d = {q: c[q] / f[q] - 1 for q in QTY}
    ok = all(within_abs(v, TOL) for v in d.values())
    return dict(rel_diff=d, verdict="QUALIFIES" if ok else "DOES NOT QUALIFY")


def decide(res):
    c1 = compare(res[40], res[60])
    c2 = compare(res[60], res[80])
    if "MISSING" in (c1["verdict"], c2["verdict"]) and c1["verdict"] != "QUALIFIES":
        grid = "INCOMPLETE"
    elif c1["verdict"] == "QUALIFIES":
        grid = "D40"
    elif c2["verdict"] == "QUALIFIES":
        grid = "D60"
    else:
        grid = "NONE -> STOP, tell the owner"
    return dict(D40_vs_D60=c1, D60_vs_D80=c2, crescent_grid=grid)


def main():
    res = {D: load(D) for D in GRIDS}
    out = decide(res)
    out["runs"] = {f"D{D}": (None if r is None else {k: r.get(k) for k in
                   ("St", "Cd_mean", "Cl_rms", "Cl_mean", "saturation", "interp_fallback_links", "incomplete")})
                   for D, r in res.items()}
    out["unsettled"] = [f"D{D}" for D, r in res.items()
                        if r and not r.get("incomplete") and not r["saturation"]["converged"]]
    json.dump(out, open(os.path.join(FIG, "crescent_grid_report.json"), "w"), indent=2)
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
