"""
Grade the v0.3 prescribed-motion validation exactly as pre-registered in
V03_VALIDATION_PLAN.md (Section 2 + Amendment 1).

    python src/report_v03.py    -> figures/v03_report.json, figures/v03_maps.png

Written 2026-11-27 before any T3 result was looked at (T1 and T2 U* 5, 6
had been seen; see the plan).

T1  zero motion: refined dominant lift frequency within 0.5% of St0 AND
    mean Cd within 0.5% of Cd0 (fixed body, v012_re100_D20).
T2  replay: |Cl_v| <= 0.10 sqrt(Cl_v^2 + Cl_y^2) AND f_pred within 2% of f*.
T3  map: A0 = smallest amplitude where Cl_v changes from + to - (linear
    interpolation); PASS if |A0 - A_free| <= max(0.10 A_free, 0.03) AND
    f_pred(A0) within 2% of f* (Cl_y interpolated the same way).
Overall PASS = T1 and all T2 and all T3.
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")

# ---- pre-registered values (V03_VALIDATION_PLAN.md) ----
MSTAR = 10.0
ST0, CD0 = 0.17131, 1.4190
FREE = {5.0: (0.5324, 0.19306), 6.0: (0.4675, 0.16510), 7.0: (0.3413, 0.14376), 7.5: (0.2319, 0.13469)}
AMPS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7)
T1_TOL, T2_PHASE, FREQ_TOL, A_REL, A_ABS = 0.005, 0.10, 0.02, 0.10, 0.03


def load(n):
    p = os.path.join(FIG, f"{n}_forced.json")
    return json.load(open(p)) if os.path.exists(p) else None


def f_pred(cl_y, A, Ustar):
    """Frequency a spring-mounted body (m* = MSTAR, natural U*) would have,
    given the displacement-in-phase lift Cl_y at amplitude A (draft Eq. 2)."""
    arg = 1 - cl_y * Ustar**2 / (4 * math.pi**2 * MSTAR * A)
    return (1 / Ustar) * math.sqrt(arg) if arg > 0 else float("nan")


def first_down_crossing(A, v):
    """Smallest A where v goes from + to - (linear interpolation).
    Returns (A0, index of the left point) or (None, None)."""
    for i in range(len(A) - 1):
        if v[i] > 0 and v[i + 1] <= 0:
            return A[i] + v[i] * (A[i + 1] - A[i]) / (v[i] - v[i + 1]), i
    return None, None


def grade_T1(r):
    if r is None:
        return dict(verdict="MISSING")
    df = r["f_lift_dominant"] / ST0 - 1
    dcd = r["Cd_mean"] / CD0 - 1
    ok = abs(df) <= T1_TOL and abs(dcd) <= T1_TOL
    return dict(f=r["f_lift_dominant"], f_rel=df, Cd=r["Cd_mean"], Cd_rel=dcd, settled=r["settled"],
                verdict="PASS" if ok else "FAIL")


def grade_T2(r, Ustar):
    if r is None:
        return dict(verdict="MISSING")
    A, f = FREE[Ustar]
    cv, cy = r["Cl_v"], r["Cl_y"]
    ratio = abs(cv) / math.hypot(cv, cy) if (cv or cy) else float("nan")
    fp = f_pred(cy, A, Ustar)
    ok = ratio <= T2_PHASE and abs(fp / f - 1) <= FREQ_TOL
    return dict(Cl_v=cv, Cl_y=cy, phase_ratio=ratio, f_pred=fp, f_rel=fp / f - 1,
                settled=r["settled"], verdict="PASS" if ok else "FAIL")


def grade_T3(rows, Ustar):
    """rows: list of forced-run dicts at this U*, any order."""
    Afree, f = FREE[Ustar]
    rows = sorted([r for r in rows if r], key=lambda r: r["A_star"])
    if len(rows) < len(AMPS):
        return dict(verdict="MISSING", n=len(rows))
    A = [r["A_star"] for r in rows]
    v = [r["Cl_v"] for r in rows]
    y = [r["Cl_y"] for r in rows]
    A0, i = first_down_crossing(A, v)
    others = [A[j] + v[j] * (A[j + 1] - A[j]) / (v[j] - v[j + 1])
              for j in range(len(A) - 1) if (v[j] > 0) != (v[j + 1] > 0) and j != i]
    out = dict(A=A, Cl_v=v, Cl_y=y, unsettled=[r["A_star"] for r in rows if not r["settled"]],
               A_free=Afree, other_sign_changes=others)
    if A0 is None:
        out.update(A0=None, prediction=("no oscillation above 0.1" if v[0] <= 0 else "no + to - crossing"),
                   verdict="FAIL")
        return out
    cy0 = y[i] + (A0 - A[i]) / (A[i + 1] - A[i]) * (y[i + 1] - y[i])
    fp = f_pred(cy0, A0, Ustar)
    okA = abs(A0 - Afree) <= max(A_REL * Afree, A_ABS)
    okf = abs(fp / f - 1) <= FREQ_TOL
    out.update(A0=A0, A0_minus_free=A0 - Afree, Cl_y_at_A0=cy0, f_pred=fp, f_rel=fp / f - 1,
               amp_pass=bool(okA), freq_pass=bool(okf), verdict="PASS" if okA and okf else "FAIL")
    return out


def main():
    rep = dict(T1=grade_T1(load("fm20_A0.01_U8")))
    rep["T2"] = {f"U{u}": grade_T2(load(f"fm20_rep_U{u}"), u) for u in (5.0, 6.0, 7.0)}
    rep["T3"] = {f"U{u}": grade_T3([load(f"fm20_U{u}_A{a}") for a in AMPS], u) for u in FREE}
    vs = [rep["T1"]["verdict"]] + [x["verdict"] for x in rep["T2"].values()] + [x["verdict"] for x in rep["T3"].values()]
    rep["overall"] = ("INCOMPLETE" if "MISSING" in vs else "PASS" if all(x == "PASS" for x in vs) else "FAIL")
    json.dump(rep, open(os.path.join(FIG, "v03_report.json"), "w"), indent=2)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for k, u in enumerate(FREE):
        t = rep["T3"][f"U{u}"]
        if "A" not in t:
            continue
        ax[0].plot(t["A"], t["Cl_v"], "o-", color=f"C{k}", label=f"U* = {u}")
        ax[0].axvline(t["A_free"], color=f"C{k}", ls=":", lw=0.8)
        ax[1].plot(t["A"], t["Cl_y"], "o-", color=f"C{k}")
    ax[0].axhline(0, color="k", lw=0.8)
    ax[0].set_xlabel("forced amplitude A*")
    ax[0].set_ylabel("Cl_v (lift in phase with velocity)")
    ax[0].set_title("energy map slices; dotted = free-vibration A* (m* = 10)")
    ax[0].legend(fontsize=8)
    ax[1].set_xlabel("forced amplitude A*")
    ax[1].set_ylabel("Cl_y (lift in phase with displacement)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "v03_maps.png"), dpi=120)
    return rep


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
