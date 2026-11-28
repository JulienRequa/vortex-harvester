"""
Grade the square follow-up (Option B) exactly as pre-registered in
VALIDATION_PLAN.md ("Square follow-up (Option B)") and part c of the
"D30 adoption test".   python src/report_square_followup.py
"""
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
# Sohankar, Norberg & Davidson 1998, Table IV finest grids (pre-registered)
REF = {200: dict(St=0.150, Cd=1.462, rms=0.377), 100: dict(St=0.146, Cd=1.478, rms=0.153)}
TOL = dict(St=0.05, Cd=0.10, rms=0.25)


def get(n):
    r = json.load(open(os.path.join(FIG, f"{n}_results.json")))
    return dict(St=r["St"], Cd=r["Cd_mean"], rms=r["Cl_rms"], mean=r["Cl_mean"], amp=r["Cl_amp"],
                converged=r["saturation"]["converged"])


rep = {}
# A. benchmark
A = {}
for re in (200, 100):
    v = get(f"sqT_re{re}_D40_a0")
    d = {q: (v[q] - REF[re][q]) / REF[re][q] for q in ("St", "Cd", "rms")}
    ok = {q: abs(d[q]) < TOL[q] for q in d}
    A[f"Re{re}"] = dict(values=v, reference=REF[re], rel_diff=d, pass_each=ok, verdict="PASS" if all(ok.values()) else "FAIL")
rep["A_benchmark"] = A
# B. smoothness (S1-S3), D40, Re 200
m = [get(f"sqT_re200_D40_a{a}")["mean"] for a in (0, 2, 5)]
s1, s2 = (m[1] - m[0]) / 2, (m[2] - m[1]) / 3
S1 = abs(m[0]) < 0.02
S2 = (m[1] - m[0]) * (m[2] - m[1]) > 0
S3 = s1 * s2 > 0 and 0.5 <= s2 / s1 <= 2
rep["B_smoothness"] = dict(mean_Cl_0_2_5=m, amp_0_2_5=[get(f"sqT_re200_D40_a{a}")["amp"] for a in (0, 2, 5)],
                           slope_ratio=(s2 / s1 if s1 != 0 else None), S1=S1, S2=bool(S2), S3=bool(S3),
                           verdict="PASS" if S1 and S2 and S3 else "FAIL")
# C. shift diagnostic
C = {}
for D in (40, 20):
    a, b = get(f"sqT_re200_D{D}_a0"), get(f"sqT_re200_D{D}_a0_sh")
    diff = dict(St=abs(b["St"] - a["St"]) / a["St"], Cd=abs(b["Cd"] - a["Cd"]) / a["Cd"],
                rms=abs(b["rms"] - a["rms"]) / a["rms"], mean_abs=abs(abs(b["mean"]) - abs(a["mean"])))
    sig = diff["St"] > 0.01 or diff["Cd"] > 0.02 or diff["rms"] > 0.05 or diff["mean_abs"] > 0.02
    C[f"D{D}"] = dict(unshifted=a, shifted=b, diff=diff, verdict="SIGNIFICANT" if sig else "NOT SIGNIFICANT")
rep["C_shift"] = C
rep["square_overall"] = "PASS" if all(x["verdict"] == "PASS" for x in A.values()) and rep["B_smoothness"]["verdict"] == "PASS" else "FAIL"
# D30 adoption test, part c
a30, a40 = get("sqT_re200_D30_a0"), get("sqT_re200_D40_a0")
dc = dict(rms=abs(a30["rms"] - a40["rms"]) / a40["rms"], Cd=abs(a30["Cd"] - a40["Cd"]) / a40["Cd"])
rep["D30_test_part_c"] = dict(D30=a30, D40=a40, rel_diff=dc, verdict="PASS" if max(dc.values()) < 0.02 else "FAIL")
json.dump(rep, open(os.path.join(FIG, "square_followup_report.json"), "w"), indent=2)
print(json.dumps(rep, indent=2))
