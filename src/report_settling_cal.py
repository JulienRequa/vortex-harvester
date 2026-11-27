"""
Settling-time calibration, analysed exactly as pre-registered in
V02_VALIDATION_PLAN.md ("Settling-time calibration").

    python src/report_settling_cal.py

For every spring run at U* = 5.0, 6.0, 7.0 and m* = 10, 20, 50, 100:
- t_s: split the motion into blocks of 5 oscillation periods; A_final =
  amplitude of the last block; t_s = start of the first block after which
  EVERY block stays within 2% of A_final. If the run fails the Section 4
  settling rule (its analysis JSON says settled = False), t_s = "> run length".
- sigma: growth rate, slope of ln(block amplitude) vs time over the blocks
  whose amplitude is 10-50% of A_final during the first rise (>= 3 blocks).
- b: fit t_s = C m*^b per U* over the mass ratios with a measured t_s
  (graded only where there are >= 3 of them).
Writes figures/settling_calibration.json and .png
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze_spring import fft_peak

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
NAMES = {10: "v02c_us{U}", 20: "v02m20_us{U}", 50: "v02cal_m50_us{U}", 100: "v02cal_m100_us{U}"}
USTARS = ("5.0", "6.0", "7.0")
BLOCK_PERIODS, WITHIN, WINDOW = 5, 0.02, 200.0


def measure(name):
    run = os.path.join(REPO, "runs", name)
    js = os.path.join(FIG, f"{name}_spring.json")
    if not (os.path.exists(js) and os.path.exists(os.path.join(run, "timeseries.npz"))):
        return None
    res = json.load(open(js))
    ts = np.load(os.path.join(run, "timeseries.npz"))
    t, y = ts["t_star"], ts["y_D"]
    w = t > t[-1] - WINDOW
    T = 1.0 / fft_peak(t[w], y[w])
    edges = np.arange(t[0], t[-1] + 1e-9, BLOCK_PERIODS * T)
    starts, amps = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (t >= a) & (t < b)
        if m.sum() > 10:
            starts.append(a)
            amps.append(0.5 * (y[m].max() - y[m].min()))
    starts, amps = np.array(starts), np.array(amps)
    Af = amps[-1]
    ok = np.abs(amps - Af) <= WITHIN * Af
    k = len(ok)
    while k > 0 and ok[k - 1]:
        k -= 1
    t_s = float(starts[k]) if k < len(ok) else None
    settled = bool(res["settled"])
    # growth phase: blocks before the amplitude first exceeds 50% of A_final
    first50 = np.argmax(amps > 0.5 * Af) if np.any(amps > 0.5 * Af) else len(amps)
    g = [(s, a) for s, a in zip(starts[:first50], amps[:first50]) if 0.1 * Af <= a <= 0.5 * Af]
    sigma = None
    if len(g) >= 3:
        gs = np.array(g)
        sigma = float(np.polyfit(gs[:, 0] + 0.5 * BLOCK_PERIODS * T, np.log(gs[:, 1]), 1)[0])
    return dict(name=name, A_star=res["A_star"], f_y_over_fn=res["f_y_over_fn"],
                settled_section4=settled, energy_check=res.get("energy_check"),
                t_end=float(t[-1]), A_final_block=float(Af),
                t_s=(t_s if settled else None),
                t_s_text=(f"{t_s:.0f}" if settled and t_s is not None else f"> {t[-1]:.0f} (not settled)"),
                sigma=sigma, n_growth_blocks=len(g),
                block_starts=starts.tolist(), block_amps=amps.tolist())


def main():
    rep = {}
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for j, U in enumerate(USTARS):
        row = {}
        for ms, pat in NAMES.items():
            r = measure(pat.format(U=U))
            if r:
                row[ms] = r
        pts = [(ms, r["t_s"]) for ms, r in row.items() if r["t_s"]]
        fit = None
        if len(pts) >= 2:
            p = np.array(pts, dtype=float)
            b, lnC = np.polyfit(np.log(p[:, 0]), np.log(p[:, 1]), 1)
            fit = dict(b=float(b), C=float(np.exp(lnC)), n_points=len(pts),
                       graded=len(pts) >= 3,
                       linear_supported=(bool(0.7 <= b <= 1.3) if len(pts) >= 3 else None))
        sig = {ms: (r["sigma"], r["sigma"] * ms if r["sigma"] else None) for ms, r in row.items()}
        rep[f"Ustar_{U}"] = dict(runs=row, fit=fit, sigma_and_sigma_times_mstar=sig)
        if pts:
            p = np.array(pts, dtype=float)
            ax[0].loglog(p[:, 0], p[:, 1], "o-", color=f"C{j}", label=f"U* = {U}"
                         + (f", b = {fit['b']:.2f}" if fit else ""))
        for ms, r in row.items():
            ax[1].plot(np.array(r["block_starts"]) / ms, np.array(r["block_amps"]),
                       color=f"C{j}", lw=0.8, alpha=0.4 + 0.6 * (ms / 100))
    ax[0].set_xlabel("mass ratio m*")
    ax[0].set_ylabel("settling time t_s (t*)")
    ax[0].legend(fontsize=8)
    ax[0].set_title("settling time (settled runs only)")
    ax[1].set_xlabel("t* / m*  (time scaled by mass ratio)")
    ax[1].set_ylabel("5-period block amplitude A*")
    ax[1].set_xlim(0, 40)
    ax[1].set_title("growth histories (darker = larger m*)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "settling_calibration.png"), dpi=120)
    slim = {k: dict(fit=v["fit"], sigma_and_sigma_times_mstar=v["sigma_and_sigma_times_mstar"],
                    runs={ms: {kk: vv for kk, vv in r.items() if kk not in ("block_starts", "block_amps")}
                          for ms, r in v["runs"].items()}) for k, v in rep.items()}
    json.dump(slim, open(os.path.join(FIG, "settling_calibration.json"), "w"), indent=2)
    print(json.dumps(slim, indent=2))


if __name__ == "__main__":
    main()
