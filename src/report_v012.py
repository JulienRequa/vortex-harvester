"""
Grade the v0.1.2 TRT attempt exactly as pre-registered in VALIDATION_PLAN.md
(v0.1.2 section): all targets pass, lift gap shrinks at both Re vs v0.1.1
set A, St/Cd gaps not worse (new <= old, or new < 0.5%), grid check passes.

    python src/report_v012.py   -> figures/v012_report.json
"""
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
f = lambda n: json.load(open(os.path.join(FIG, f"{n}_results.json")))
old = json.load(open(os.path.join(FIG, "v011_report.json")))["A_final"]["grid"]

allpass, ok = True, True
out = {}
for re in (100, 200):
    c, fi = f(f"v012_re{re}_D20"), f(f"v012_re{re}_D40")
    runs = {}
    for r in (c, fi):
        runs[r["name"]] = dict(St=r["St"], Cd=r["Cd_mean"], Cl=r["Cl_amp"],
                               grades=r["grades"], overall=r["overall"],
                               converged=r["saturation"]["converged"])
        allpass &= r["overall"] == "PASS"
    g = {q: abs(c[k] - fi[k]) / fi[k] for q, k in [("St", "St"), ("Cd", "Cd_mean"), ("Cl", "Cl_amp")]}
    od = old[f"Re{re}"]
    cl_shrinks = g["Cl"] < od["Cl"]
    notworse = {q: bool(g[q] <= od[q] or g[q] < 0.005) for q in ("St", "Cd")}
    gridpass = g["St"] < 0.03 and g["Cd"] < 0.05
    ok &= cl_shrinks and all(notworse.values()) and gridpass
    out[f"Re{re}"] = dict(runs=runs, new_gaps=g, old_gaps={q: od[q] for q in ("St", "Cd", "Cl")},
                          Cl_shrinks=bool(cl_shrinks), St_Cd_not_worse=notworse,
                          grid_check="PASS" if gridpass else "FAIL")
out["all_targets_pass"] = bool(allpass)
out["verdict"] = "PASS" if (allpass and ok) else "FAIL"
json.dump(out, open(os.path.join(FIG, "v012_report.json"), "w"), indent=2)
print(json.dumps(out, indent=2))
