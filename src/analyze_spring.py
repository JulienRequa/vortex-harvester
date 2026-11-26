"""
Analyse spring-mounted (v0.2) runs exactly as written in V02_VALIDATION_PLAN.md
Section 4, and grade a U* sweep against Section 3.

    python src/analyze_spring.py v02c_us5.0 ...           # single runs
    python src/analyze_spring.py --sweep v02c_us          # all runs named v02c_us<U*>

Outputs: figures/<name>_spring.json, figures/<name>_spring.png,
         figures/<prefix>sweep.json, figures/<prefix>sweep.png
"""
import argparse
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import find_peaks

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")

# ---- Pre-registered rules (V02_VALIDATION_PLAN.md) — do not edit after runs ----
WINDOW_TSTAR = 200.0
LOCKIN_A = 0.1                 # large-amplitude branch: A* >= 0.1
SETTLE_BLOCK_PERIODS = 10
SETTLE_TOL = 0.01
SAME_FREQ_TOL = 0.02
ENERGY_TOL = 0.02
ONSET_BAND = (4.25, 5.0)
END_BAND = (7.0, 8.5)
# ---------------------------------------------------------------------------


def fft_peak(t, x):
    """Dominant frequency (per t*) with Hann window, 8x zero padding, parabolic refinement."""
    xx = (x - x.mean()) * np.hanning(len(x))
    n = 8 * len(xx)
    s = np.abs(np.fft.rfft(xx, n=n))
    fr = np.fft.rfftfreq(n, d=t[1] - t[0])
    k = np.argmax(s[1:]) + 1
    a, b, c = np.log(s[k - 1] + 1e-300), np.log(s[k] + 1e-300), np.log(s[k + 1] + 1e-300)
    den = a - 2 * b + c
    shift = 0.5 * (a - c) / den if den != 0 else 0.0
    return (k + shift) * (fr[1] - fr[0])


def half_p2p(t, x, f):
    """1/2 (mean of maxima - mean of minima), extrema at least half a period apart."""
    dist = max(1, int(0.5 / f / (t[1] - t[0])))
    imax, _ = find_peaks(x, distance=dist)
    imin, _ = find_peaks(-x, distance=dist)
    if len(imax) < 2 or len(imin) < 2:
        return 0.5 * (x.max() - x.min())
    return 0.5 * (x[imax].mean() - x[imin].mean())


def analyse(name):
    run = os.path.join(REPO, "runs", name)
    cfg = json.load(open(os.path.join(run, "config.json")))
    ts = np.load(os.path.join(run, "timeseries.npz"))
    t, y, cl, vU = ts["t_star"], ts["y_D"], ts["Cl"], ts["v_U"]
    Ustar = cfg["spring"]["Ustar"]
    fn = 1.0 / Ustar                                    # natural frequency in 1/t*

    w = t > t[-1] - WINDOW_TSTAR
    tw, yw, clw, vw = t[w], y[w], cl[w], vU[w]
    f_y = fft_peak(tw, yw)
    f_cl = fft_peak(tw, clw)
    A = half_p2p(tw, yw, f_y)
    Amax = float(np.abs(yw).max())

    # settling: block means of the amplitude over blocks of 10 periods (whole run)
    Tper = 1.0 / f_y
    blocks = []
    edges = np.arange(t[0], t[-1] + 1e-9, SETTLE_BLOCK_PERIODS * Tper)
    for a, b in zip(edges[:-1], edges[1:]):
        m = (t >= a) & (t < b)
        if m.sum() > 10:
            blocks.append(0.5 * (y[m].max() - y[m].min()))
    settled = (len(blocks) >= 2 and blocks[-1] > 0
               and abs(blocks[-1] - blocks[-2]) / blocks[-1] < SETTLE_TOL)
    # energy check: mean fluid power must be ~0 when zeta = 0
    # (Cl * v/U is power / (1/2 rho U^3 D))
    p = clw * vw
    denom = clw.std() * vw.std()
    energy_ratio = float(abs(p.mean()) / denom) if denom > 0 else 0.0
    # harvested power coefficient (zero when zeta = 0)
    s = cfg["spring"]
    D, U = cfg["D"], cfg["U"]
    Pbar = s["c_lattice"] * np.mean((vw * U) ** 2)
    Cp = float(Pbar / (0.5 * U**3 * D))

    # lock-in if on the large-amplitude branch (not-settled cases need A >= 0.1
    # throughout the last 200 t*, judged by the smallest 10-period block amplitude)
    if settled:
        locked = A >= LOCKIN_A
    else:
        win_blocks = [0.5 * (yw[(tw >= a) & (tw < a + SETTLE_BLOCK_PERIODS * Tper)].max()
                             - yw[(tw >= a) & (tw < a + SETTLE_BLOCK_PERIODS * Tper)].min())
                      for a in np.arange(tw[0], tw[-1] - SETTLE_BLOCK_PERIODS * Tper, SETTLE_BLOCK_PERIODS * Tper)]
        locked = len(win_blocks) > 0 and min(win_blocks) >= LOCKIN_A

    res = dict(name=name, Ustar=Ustar, mstar=s["mstar"], zeta=s["zeta"], D=D,
               Re=cfg["Re"], collision=cfg.get("collision"), t_end=float(t[-1]),
               A_star=float(A), A_star_max=Amax, f_y=float(f_y), f_y_over_fn=float(f_y / fn),
               f_lift=float(f_cl), same_frequency=bool(abs(f_cl - f_y) / f_y < SAME_FREQ_TOL),
               settled=bool(settled), last_block_amplitudes=[float(b) for b in blocks[-3:]],
               energy_ratio=energy_ratio, energy_check="PASS" if energy_ratio < ENERGY_TOL else "FAIL",
               Cp=Cp, Cd_mean=float(ts["Cd"][w].mean()), Cl_rms=float(clw.std()),
               large_amplitude_branch=bool(locked))

    fig, ax = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
    ax[0].plot(t, y, lw=0.7)
    ax[0].set_ylabel("y / D")
    ax[0].set_title(f"{name}: U* = {Ustar}, m* = {s['mstar']}, ζ = {s['zeta']}, D = {D}  "
                    f"(A* = {A:.3f}, f/fn = {f_y / fn:.3f})")
    ax[1].plot(t, cl, lw=0.7, color="C1")
    ax[1].set_ylabel("Cl")
    ax[1].set_xlabel("t* = t U / D")
    for a in ax:
        a.axvspan(tw[0], tw[-1], color="0.9", zorder=0)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{name}_spring.png"), dpi=110)
    plt.close(fig)
    json.dump(res, open(os.path.join(FIG, f"{name}_spring.json"), "w"), indent=2)
    return res


def sweep(prefix):
    rs = []
    for p in sorted(glob.glob(os.path.join(REPO, "runs", prefix + "*", "timeseries.npz"))):
        n = os.path.basename(os.path.dirname(p))
        rs.append(analyse(n))
    rs.sort(key=lambda r: r["Ustar"])
    U = np.array([r["Ustar"] for r in rs])
    on = np.array([r["large_amplitude_branch"] for r in rs])
    out = dict(prefix=prefix, runs=[{k: r[k] for k in ("name", "Ustar", "A_star", "A_star_max",
                                                        "f_y_over_fn", "same_frequency", "settled",
                                                        "energy_check", "large_amplitude_branch")}
                                    for r in rs])
    if on.any():
        ipk = int(np.argmax([r["A_star"] for r in rs]))
        i0 = ipk
        while i0 - 1 >= 0 and on[i0 - 1]:
            i0 -= 1
        i1 = ipk
        while i1 + 1 < len(rs) and on[i1 + 1]:
            i1 += 1
        onset, end = float(U[i0]), float(U[i1])
        out.update(onset=onset, end=end, peak_A=rs[ipk]["A_star"], peak_Ustar=float(U[ipk]),
                   onset_grade="PASS" if ONSET_BAND[0] <= onset <= ONSET_BAND[1] else "FAIL",
                   end_grade="PASS" if END_BAND[0] <= end <= END_BAND[1] else "FAIL",
                   isolated_branch_points=[float(u) for j, u in enumerate(U) if on[j] and not (i0 <= j <= i1)])
        out["benchmark"] = "PASS" if out["onset_grade"] == out["end_grade"] == "PASS" else "FAIL"
    else:
        out["benchmark"] = "FAIL (no large-amplitude branch)"
    out["energy_checks_all_pass"] = all(r["energy_check"] == "PASS" for r in rs)
    json.dump(out, open(os.path.join(FIG, f"{prefix}sweep.json"), "w"), indent=2)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(U, [r["A_star"] for r in rs], "o-", label="A* (mean of peaks)")
    ax[0].plot(U, [r["A_star_max"] for r in rs], "x", color="0.4", label="A*max")
    ax[0].axhline(LOCKIN_A, color="k", ls=":", lw=0.8)
    ax[0].axvspan(*ONSET_BAND, color="g", alpha=0.12, label="onset accept band")
    ax[0].axvspan(*END_BAND, color="b", alpha=0.10, label="end accept band")
    ax[0].set_xlabel("U*")
    ax[0].set_ylabel("amplitude / D")
    ax[0].legend(fontsize=8)
    ax[1].plot(U, [r["f_y_over_fn"] for r in rs], "o-")
    ax[1].axhline(1, color="k", ls=":", lw=0.8)
    ax[1].set_xlabel("U*")
    ax[1].set_ylabel("oscillation frequency / f_n")
    fig.suptitle(f"Spring-mounted cylinder, Re = 100, m* = {rs[0]['mstar']}, ζ = 0 ({prefix})")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{prefix}sweep.png"), dpi=130)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--sweep", default=None, help="run-name prefix of a U* sweep")
    a = ap.parse_args()
    if a.sweep:
        print(json.dumps(sweep(a.sweep), indent=2))
    for n in a.names:
        print(json.dumps(analyse(n), indent=2))
