"""
Committed graders for tests that were graded by hand (RULE_AUDIT.md,
"Tests graded by hand"; owner approval 2026-11-27).

    python src/grade_hand_tests.py   -> figures/hand_tests_regrade.json

Each grader encodes the rule AS PRE-REGISTERED (including its strict "<"
where the plan wrote "<"), reads the recorded result files, and prints the
verdict next to the recorded one. This re-derives past verdicts; it does
NOT change them (owner: past verdicts unchanged). Future tests use the
audit fixes instead (inclusive "within").
"""
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
SOH = {200: dict(St=0.150, Cd=1.462, rms=0.377), 100: dict(St=0.146, Cd=1.478, rms=0.153)}
SOH_TOL = dict(St=0.05, Cd=0.10, rms=0.25)


def res(n):
    return json.load(open(os.path.join(FIG, f"{n}_results.json")))


def sohankar(r, Re):
    """St within 5%, mean Cd within 10%, rms Cl within 25% (strict, as the
    square follow-up script coded it)."""
    d = dict(St=r["St"] / SOH[Re]["St"] - 1, Cd=r["Cd_mean"] / SOH[Re]["Cd"] - 1,
             rms=r["Cl_rms"] / SOH[Re]["rms"] - 1)
    ok = {k: abs(v) < SOH_TOL[k] for k, v in d.items()}
    return dict(rel=d, pass_each=ok, passed=all(ok.values()))


def d60_square():
    """VALIDATION_PLAN.md 'Square D60 test': at BOTH Re, unshifted passes
    the benchmark AND |rms(sh) - rms(0)| / rms(0) < 5%."""
    out = {}
    for Re in (200, 100):
        a, b = res(f"sqT_re{Re}_D60_a0"), res(f"sqT_re{Re}_D60_a0_sh")
        g = sohankar(a, Re)
        shift = abs(b["Cl_rms"] - a["Cl_rms"]) / a["Cl_rms"]
        out[f"Re{Re}"] = dict(benchmark=g, shift_effect=shift, ok=g["passed"] and shift < 0.05)
    out["verdict"] = "PASS" if all(v["ok"] for v in out.values()) else "FAIL"
    out["recorded"] = "FAIL"
    return out


def sohankar_domain():
    """VALIDATION_PLAN.md 'Sohankar-domain test': PASS = both Re pass all three."""
    out = {f"Re{Re}": sohankar(res(f"sqS_re{Re}_D40_a0"), Re) for Re in (200, 100)}
    out["verdict"] = "PASS" if all(v["passed"] for v in out.values()) else "FAIL"
    out["recorded"] = "FAIL"
    return out


def zero_motion_stiff():
    """V02_VALIDATION_PLAN.md 5.2: stiff spring (U* 0.5) reproduces the fixed
    St and Cd (v012_re100_D20) within 0.5%."""
    s = json.load(open(os.path.join(FIG, "v02c_stiff_us0.5_spring.json")))
    f = res("v012_re100_D20")
    dst, dcd = s["f_lift"] / f["St"] - 1, s["Cd_mean"] / f["Cd_mean"] - 1
    ok = abs(dst) < 0.005 and abs(dcd) < 0.005
    return dict(St_rel=dst, Cd_rel=dcd, verdict="PASS" if ok else "FAIL", recorded="PASS")


def d30_adoption():
    """VALIDATION_PLAN.md 'D30 adoption test': a, b circle |Cl(D30)-Cl(D60)|/Cl(D60) < 2%;
    c square Re 200 rms Cl and mean Cd of D30 each within 2% of D40 (strict)."""
    g = json.load(open(os.path.join(FIG, "gridstudy_v012_with_re200_D60.json")))
    out = {}
    for part, Re in (("a", "Re100"), ("b", "Re200")):
        v = g[Re]["values"]
        d = abs(v["30"]["Cl"] - v["60"]["Cl"]) / v["60"]["Cl"]
        out[part] = dict(rel=d, passed=d < 0.02)
    s30, s40 = res("sqT_re200_D30_a0"), res("sqT_re200_D40_a0")
    dcd = abs(s30["Cd_mean"] - s40["Cd_mean"]) / s40["Cd_mean"]
    drms = abs(s30["Cl_rms"] - s40["Cl_rms"]) / s40["Cl_rms"]
    out["c"] = dict(Cd_rel=dcd, rms_rel=drms, passed=dcd < 0.02 and drms < 0.02)
    out["verdict"] = "PASS" if all(out[k]["passed"] for k in "abc") else "FAIL"
    out["recorded"] = "FAIL (part c, rms Cl 4.5%)"
    return out


def d30_amplitude_confirmation():
    """V02 Amendment 2 Change 2: REPORT ONLY (the plan sets no pass/fail limit)."""
    rows = {}
    for u in ("4.75", "6.0", "7.75"):
        a = json.load(open(os.path.join(FIG, f"v02c_us{u}_spring.json")))
        b = json.load(open(os.path.join(FIG, f"v02d30_us{u}_spring.json")))
        rows[u] = dict(A_D20=a["A_star"], A_D30=b["A_star"], rel=b["A_star"] / a["A_star"] - 1,
                       D30_settled=b["settled"], D30_energy=b["energy_check"])
    return dict(rows=rows, verdict="REPORT ONLY (no criterion in the plan)")


def main():
    out = dict(d60_square=d60_square(), sohankar_domain=sohankar_domain(),
               zero_motion_stiff=zero_motion_stiff(), d30_adoption=d30_adoption(),
               d30_amplitude_confirmation=d30_amplitude_confirmation())
    json.dump(out, open(os.path.join(FIG, "hand_tests_regrade.json"), "w"), indent=2)
    return out


if __name__ == "__main__":
    o = main()
    for k, v in o.items():
        print(f"{k:28s} {v['verdict']:10s} recorded: {v.get('recorded', '-')}")
