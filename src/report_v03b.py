"""
Grade V03_VALIDATION_PLAN.md Amendment 2 (air-like-m* hypothesis test).
Written 2026-11-27 before any fa20_* run.

    python src/report_v03b.py   -> figures/v03b_report.json, figures/v03b_maps.png

Map at f* = 1/U* (U* 5, 6, 7; A* 0.05-0.6), compared with the m* 50 / 100
free runs of the settling calibration (figures/v02cal_m{50,100}_us{U}_spring.json).
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from report_v03 import first_down_crossing

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
USTARS = (5.0, 6.0, 7.0)
AMPS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
MSTARS = (50, 100)
A_REL, A_ABS, FREQ_TOL = 0.10, 0.03, 0.02
# two-state flag (STUDY_PLAN.md draft): neighbouring points differ by more than
FLAG_DCD, FLAG_DCLY = 0.25, 0.75
# how each free target is graded (pre-registered table in Amendment 2)
KIND = {(5.0, 50): "settled", (5.0, 100): "growing", (6.0, 50): "settled", (6.0, 100): "settled",
        (7.0, 50): "drifting", (7.0, 100): "drifting"}


def tol(a):
    return max(A_REL * a, A_ABS)


def f_pred(cl_y, A, Ustar, m):
    arg = 1 - cl_y * Ustar**2 / (4 * math.pi**2 * m * A)
    return (1 / Ustar) * math.sqrt(arg) if arg > 0 else float("nan")


def load(p):
    p = os.path.join(FIG, p)
    return json.load(open(p)) if os.path.exists(p) else None


def two_state_flags(A, cd, cy):
    return [dict(between=[A[j], A[j + 1]], dCd=cd[j + 1] - cd[j], dCl_y=cy[j + 1] - cy[j])
            for j in range(len(A) - 1)
            if abs(cd[j + 1] - cd[j]) > FLAG_DCD or abs(cy[j + 1] - cy[j]) > FLAG_DCLY]


def grade_target(A0, cy0, U, m, free):
    kind = KIND[(U, m)]
    Af, fy = free["A_star"], free["f_y"]
    out = dict(kind=kind, free_A=Af, free_A_max=free["A_star_max"], free_last_block=free["last_block_amplitudes"][-1],
               free_f=fy, free_f_over_fn=free["f_y_over_fn"])
    if A0 is None:
        out.update(amp_pass=False, freq_pass=None if kind == "growing" else False, verdict="FAIL")
        return out
    fp = f_pred(cy0, A0, U, m)
    out.update(f_pred=fp, f_pred_rel_free=fp / fy - 1, f_pred_rel_forcing=fp * U - 1)
    if kind == "growing":
        lb = free["last_block_amplitudes"][-1] - tol(free["last_block_amplitudes"][-1])
        okA, okf = A0 >= lb, None
        out.update(A0_lower_bound=lb)
    else:
        okA = abs(A0 - Af) <= tol(Af)
        okf = abs(fp / fy - 1) <= FREQ_TOL
        out.update(A0_minus_free=A0 - Af, A0_minus_free_max=A0 - free["A_star_max"])
    out.update(amp_pass=bool(okA), freq_pass=None if okf is None else bool(okf),
               verdict="PASS" if okA and (okf is None or okf) else "FAIL")
    return out


def grade_U(U):
    rows = [load(f"fa20_U{U}_A{a}_forced.json") for a in AMPS]
    if any(r is None for r in rows):
        return dict(verdict="MISSING", n=sum(r is not None for r in rows))
    rows.sort(key=lambda r: r["A_star"])
    A = [r["A_star"] for r in rows]
    v = [r["Cl_v"] for r in rows]
    y = [r["Cl_y"] for r in rows]
    cd = [r["Cd_mean"] for r in rows]
    A0, i = first_down_crossing(A, v)
    others = [A[j] + v[j] * (A[j + 1] - A[j]) / (v[j] - v[j + 1])
              for j in range(len(A) - 1) if (v[j] > 0) != (v[j + 1] > 0) and j != i]
    cy0 = None if A0 is None else y[i] + (A0 - A[i]) / (A[i + 1] - A[i]) * (y[i + 1] - y[i])
    out = dict(A=A, Cl_v=v, Cl_y=y, Cd=cd, unsettled=[r["A_star"] for r in rows if not r["settled"]],
               A0=A0, Cl_y_at_A0=cy0, other_sign_changes=others,
               prediction=None if A0 is not None else ("no oscillation above 0.05" if v[0] <= 0 else "no + to - crossing"),
               two_state_flags=two_state_flags(A, cd, y))
    out["targets"] = {f"m{m}": grade_target(A0, cy0, U, m, load(f"v02cal_m{m}_us{U}_spring.json")) for m in MSTARS}
    out["verdict"] = "PASS" if all(t["verdict"] == "PASS" for t in out["targets"].values()) else "FAIL"
    return out


def main():
    rep = {f"U{u}": grade_U(u) for u in USTARS}
    vs = [r["verdict"] for r in rep.values()]
    rep["overall"] = "INCOMPLETE" if "MISSING" in vs else "PASS" if all(x == "PASS" for x in vs) else "FAIL"
    json.dump(rep, open(os.path.join(FIG, "v03b_report.json"), "w"), indent=2)
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    for k, u in enumerate(USTARS):
        r = rep[f"U{u}"]
        if "A" not in r:
            continue
        ax[0].plot(r["A"], r["Cl_v"], "o-", color=f"C{k}", label=f"U* = {u}")
        for m, ls in zip(MSTARS, (":", "--")):
            ax[0].axvline(r["targets"][f"m{m}"]["free_A"], color=f"C{k}", ls=ls, lw=0.8)
        ax[1].plot(r["A"], r["Cl_y"], "o-", color=f"C{k}")
        ax[2].plot(r["A"], r["Cd"], "o-", color=f"C{k}")
    ax[0].axhline(0, color="k", lw=0.8)
    ax[0].set_title("Cl_v at f* = 1/U*; free A*: dotted m* 50, dashed m* 100")
    ax[0].legend(fontsize=8)
    for a, lab in zip(ax, ("Cl_v", "Cl_y", "mean Cd")):
        a.set_xlabel("forced amplitude A*")
        a.set_ylabel(lab)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "v03b_maps.png"), dpi=120)
    return rep


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
