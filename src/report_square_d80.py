"""
Square D80 check, CORNERED_VALIDATION_PLAN.md §3 (written 2026-11-27 before
the runs). It can only UPDATE the square's lift/power uncertainty U.

    python src/report_square_d80.py  -> figures/square_d80_report.json

U_new = max(30%, u_ref + u_place/2), rounded UP to the next whole 5%.
"""
import json
import math
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
REF_RMS = 0.377          # Sohankar et al. 1998, Re 200 finest grid (VALIDATION_PLAN.md Section A)
U_FLOOR = 0.30
D60_PLACE = 0.086


def load(n):
    p = os.path.join(FIG, f"{n}_results.json")
    return json.load(open(p)) if os.path.exists(p) else None


def round_up_5(x):
    return math.ceil(round(x * 100, 9) / 5) * 5 / 100


def update(r0, rsh):
    m = 0.5 * (r0 + rsh)
    u_place = abs(rsh - r0) / m
    u_ref = abs(m / REF_RMS - 1)
    U = max(U_FLOOR, round_up_5(u_ref + u_place / 2))
    return dict(mean_rms=m, u_place=u_place, u_ref=u_ref, U_new=U,
                convergence_like=bool(u_place <= 0.6 * D60_PLACE))


def main():
    a, b = load("sqT_re200_D80_a0"), load("sqT_re200_D80_a0_sh")
    if a is None or b is None:
        out = dict(verdict="INCOMPLETE")
    else:
        out = update(a["Cl_rms"], b["Cl_rms"])
        d60 = [load("sqT_re200_D60_a0"), load("sqT_re200_D60_a0_sh")]
        out["St_D80"] = [a["St"], b["St"]]
        out["Cd_D80"] = [a["Cd_mean"], b["Cd_mean"]]
        out["St_D60"] = [r["St"] for r in d60]
        out["Cd_D60"] = [r["Cd_mean"] for r in d60]
        out["unsettled"] = [n for n, r in (("a0", a), ("sh", b)) if not r["saturation"]["converged"]]
    json.dump(out, open(os.path.join(FIG, "square_d80_report.json"), "w"), indent=2)
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
