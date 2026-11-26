"""
Analyse a fixed-body run exactly as written in VALIDATION_PLAN.md section 5,
grade it against section 2, and make the figures.

    python src/analyze.py re100_D20                 # one run
    python src/analyze.py --grid re100_D20 re100_D40  # grid-convergence check

Outputs: figures/<name>_forces.png, _spectrum.png, _vorticity.png,
         figures/<name>_results.json
"""

import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import find_peaks

import lbm

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")

# ---- Pre-registered rules (VALIDATION_PLAN.md) — do not edit after runs ----
WINDOW_TSTAR = 200.0       # analysis window = last 200 t*
MIN_PERIODS = 20
SAT_CL_TOL = 0.02          # Cl amplitude halves agree within 2%
SAT_CD_TOL = 0.01          # mean Cd halves agree within 1%
ZERO_PAD = 8
TARGETS = {
    100: dict(St=(0.155, 0.175), Cd=(1.197, 1.463), Cl_amp=(0.264, 0.396)),
    200: dict(St=(0.180, 0.205), Cd=(1.170, 1.540), Cl_amp=None),
}
GRID_TOL = dict(St=0.03, Cd=0.05)
# ---------------------------------------------------------------------------


def strouhal_fft(t_star, cl):
    """Dominant frequency of Cl (in 1/t*, which IS the Strouhal number f D / U)."""
    x = (cl - cl.mean()) * np.hanning(len(cl))
    n = ZERO_PAD * len(x)
    spec = np.abs(np.fft.rfft(x, n=n))
    dt = t_star[1] - t_star[0]
    freq = np.fft.rfftfreq(n, d=dt)
    k = np.argmax(spec[1:]) + 1
    # parabola through the peak and its two neighbours -> sub-bin peak position
    a, b, c = np.log(spec[k - 1]), np.log(spec[k]), np.log(spec[k + 1])
    shift = 0.5 * (a - c) / (a - 2 * b + c)
    return (k + shift) * (freq[1] - freq[0]), freq, spec


def cl_peaks(t_star, cl, st):
    """Indices of Cl maxima and minima, at least half a period apart."""
    dt = t_star[1] - t_star[0]
    dist = max(1, int(0.5 / st / dt))
    imax, _ = find_peaks(cl, distance=dist)
    imin, _ = find_peaks(-cl, distance=dist)
    return imax, imin


def window_metrics(t, cd, cl):
    st, freq, spec = strouhal_fft(t, cl)
    imax, imin = cl_peaks(t, cl, st)
    cl_amp = 0.5 * (cl[imax].mean() - cl[imin].mean())
    st_peaks = 1.0 / np.mean(np.diff(t[imax])) if len(imax) > 2 else np.nan
    return dict(St=float(st), St_peak_spacing=float(st_peaks), Cd_mean=float(cd.mean()),
                Cl_mean=float(cl.mean()),
                Cl_amp=float(cl_amp), Cl_rms=float(cl.std()),
                Cd_amp=float(0.5 * (cd.max() - cd.min()))), freq, spec, imax, imin


def grade(value, band):
    if band is None:
        return "REPORT ONLY"
    return "PASS" if band[0] <= value <= band[1] else "FAIL"


def analyse(name):
    run = os.path.join(REPO, "runs", name)
    cfg = json.load(open(os.path.join(run, "config.json")))
    info = json.load(open(os.path.join(run, "run_info.json")))
    ts = np.load(os.path.join(run, "timeseries.npz"))
    t, cd, cl = ts["t_star"], ts["Cd"], ts["Cl"]

    # ---- rule 1: analysis window = last 200 t* ----
    w = t > t[-1] - WINDOW_TSTAR
    tw, cdw, clw = t[w], cd[w], cl[w]
    m, freq, spec, imax, imin = window_metrics(tw, cdw, clw)
    n_periods = m["St"] * (tw[-1] - tw[0])

    # ---- rule 2: saturation check (halves of the window) ----
    h = len(tw) // 2
    m1, *_ = window_metrics(tw[:h], cdw[:h], clw[:h])
    m2, *_ = window_metrics(tw[h:], cdw[h:], clw[h:])
    d_cl = abs(m2["Cl_amp"] - m1["Cl_amp"]) / m2["Cl_amp"]
    d_cd = abs(m2["Cd_mean"] - m1["Cd_mean"]) / m2["Cd_mean"]
    converged = (d_cl < SAT_CL_TOL) and (d_cd < SAT_CD_TOL) and (n_periods >= MIN_PERIODS)

    # ---- grading ----
    re_key = int(round(cfg["Re"]))
    # targets exist only for the circular cylinder
    tg = TARGETS.get(re_key) if cfg.get("shape", "circle") == "circle" else None
    grades = {}
    if tg:
        grades = dict(St=grade(m["St"], tg["St"]), Cd=grade(m["Cd_mean"], tg["Cd"]),
                      Cl_amp=grade(m["Cl_amp"], tg["Cl_amp"]))
    if not converged:
        overall = "NOT CONVERGED"
    elif tg:
        overall = "PASS" if grades["St"] == "PASS" and grades["Cd"] == "PASS" else "FAIL"
    else:
        overall = "NO TARGET"

    res = dict(name=name, shape=cfg.get("shape", "circle"), angle_deg=cfg.get("angle_deg", 0.0),
               bounceback=cfg.get("bounceback", "halfway"),
               collision=cfg.get("collision", "bgk"),
               topbottom=cfg.get("topbottom", "freeslip"),
               Re=cfg["Re"], D=cfg["D"], grid=[cfg["nx"], cfg["ny"]],
               tau=cfg["tau"], mach=cfg["mach"], blockage=cfg["blockage"],
               D_effective_area=cfg.get("D_effective_area"),
               interp_fallback_links=cfg.get("interp_fallback_links"),
               window_tstar=[float(tw[0]), float(tw[-1])], n_periods=float(n_periods),
               **m,
               saturation=dict(Cl_amp_change=float(d_cl), Cd_mean_change=float(d_cd),
                               converged=bool(converged)),
               targets=tg, grades=grades, overall=overall,
               runtime_min=info["wall_seconds"] / 60, mlups=info["mlups_overall"],
               steps=info["steps"], nodes=info["nodes"])

    # ---- figures ----
    label = f"{name}: Re={cfg['Re']:.0f}, D={cfg['D']}"
    fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    ax[0].plot(t, cd, lw=0.8, color="C0")
    ax[0].axhline(m["Cd_mean"], color="k", ls="--", lw=0.8, label=f"mean Cd = {m['Cd_mean']:.3f}")
    ax[0].set_ylabel("Cd (drag)")
    ax[0].set_ylim(np.percentile(cd, 1) - 0.2, np.percentile(cd, 99.5) + 0.2)
    ax[0].legend(loc="upper right")
    ax[1].plot(t, cl, lw=0.8, color="C1")
    ax[1].set_ylabel("Cl (lift)")
    ax[1].set_xlabel("t* = t U / D")
    for a in ax:
        a.axvspan(tw[0], tw[-1], color="0.9", zorder=0)
    ax[0].set_title(label + " (grey = analysis window)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{name}_forces.png"), dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(freq, spec / spec.max(), color="C1")
    ax.axvline(m["St"], color="k", ls="--", lw=0.8, label=f"St = {m['St']:.4f}")
    if tg:
        ax.axvspan(*tg["St"], color="g", alpha=0.15, label="accept band")
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("frequency × D / U  (Strouhal number)")
    ax.set_ylabel("normalised FFT amplitude of Cl")
    ax.set_title(label)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{name}_spectrum.png"), dpi=130)
    plt.close(fig)

    fl = np.load(os.path.join(run, "fields.npz"))
    vort = lbm.vorticity(fl["ux"].astype(float), fl["uy"].astype(float)) * cfg["D"] / cfg["U"]
    vort[fl["solid"]] = np.nan
    D = cfg["D"]
    ny, nx = vort.shape
    ext = [-cfg["xc"] / D, (nx - cfg["xc"]) / D, -cfg["yc"] / D, (ny - cfg["yc"]) / D]
    fig, ax = plt.subplots(figsize=(10, 5))
    im = ax.imshow(vort, origin="lower", cmap="RdBu_r", vmin=-3, vmax=3, extent=ext)
    ax.set_xlabel("x / D")
    ax.set_ylabel("y / D")
    ax.set_title(f"{label}: vorticity ωD/U at t* = {t[-1]:.0f}")
    fig.colorbar(im, ax=ax, shrink=0.7, label="ω D / U")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{name}_vorticity.png"), dpi=130)
    plt.close(fig)

    with open(os.path.join(FIG, f"{name}_results.json"), "w") as fh:
        json.dump(res, fh, indent=2)
    return res


def grid_check(coarse, fine):
    a = json.load(open(os.path.join(FIG, f"{coarse}_results.json")))
    b = json.load(open(os.path.join(FIG, f"{fine}_results.json")))
    dst = abs(b["St"] - a["St"]) / b["St"]
    dcd = abs(b["Cd_mean"] - a["Cd_mean"]) / b["Cd_mean"]
    res = dict(coarse=coarse, fine=fine, St_change=dst, Cd_change=dcd,
               St_grade="PASS" if dst < GRID_TOL["St"] else "FAIL",
               Cd_grade="PASS" if dcd < GRID_TOL["Cd"] else "FAIL")
    res["overall"] = "PASS" if res["St_grade"] == res["Cd_grade"] == "PASS" else "FAIL"
    with open(os.path.join(FIG, f"gridcheck_{coarse}_vs_{fine}.json"), "w") as fh:
        json.dump(res, fh, indent=2)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--grid", action="store_true", help="grid check: coarse fine")
    a = ap.parse_args()
    if a.grid:
        print(json.dumps(grid_check(*a.names), indent=2))
    else:
        for n in a.names:
            print(json.dumps(analyse(n), indent=2))
