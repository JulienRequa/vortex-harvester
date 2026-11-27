"""
Analyse a FORCED (prescribed-motion) run: the body is moved as
y* = A* sin(2 pi f* t*) and we measure how the lift relates to that motion.

    python src/analyze_forced.py <run name>

In plain words: over whole cycles, split the lift into
    Cl(t*) ~ Cl_v cos(2 pi f* t*) + Cl_y sin(2 pi f* t*) + (other frequencies)
- Cl_v is in step with the body's VELOCITY: it does work on the body.
  Positive Cl_v = the flow pushes energy INTO the motion (a spring-mounted
  body would grow); negative = the flow takes energy out.
- Cl_y is in step with the DISPLACEMENT: it acts like an extra spring (or
  negative mass) and so shifts the frequency a free body would have.

Outputs (PRESCRIBED_MOTION_DRAFT.md Section 2):
    E*  = pi A* Cl_v         energy given to the body per cycle / (1/2 rho U^2 D^2)
    C_P = pi f* A* Cl_v      mean power / (1/2 rho U^3 D)
Settling check: Cl_v and Cl_y over the last two 5-cycle blocks.
Writes figures/<name>_forced.json and figures/<name>_forced.png.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze_spring import fft_peak   # refined estimator (Amendment 1, V03 plan)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(REPO, "figures")
N_ANALYSIS_CYCLES = 20      # analyse the last 20 whole cycles
BLOCK = 5                   # settling blocks of 5 cycles
SETTLE_REL, SETTLE_ABS = 0.01, 0.002   # pre-registered (V03 validation plan)


def project(t, cl, f):
    """Cl_v (cos part) and Cl_y (sin part) over a span of whole cycles."""
    th = 2 * np.pi * f * t
    return 2 * np.mean(cl * np.cos(th)), 2 * np.mean(cl * np.sin(th))


def analyse(name):
    run = os.path.join(REPO, "runs", name)
    cfg = json.load(open(os.path.join(run, "config.json")))
    fo = cfg["forced"]
    A, f = fo["A_star"], fo["f_star"]
    ts = np.load(os.path.join(run, "timeseries.npz"))
    cl, cd = ts["Cl"], ts["Cd"]
    spt = cfg["steps_per_tstar"]
    # the force at index n was computed with the body at time n steps
    t = np.arange(len(cl)) / spt
    per = 1.0 / f                       # period in t*
    n_per = int(round(per * spt))       # steps per period (rounded)
    n_cyc_total = int(len(cl) // (per * spt))
    ramp_cyc = int(np.ceil(fo["ramp_cycles"]))
    usable = n_cyc_total - ramp_cyc
    n_an = min(N_ANALYSIS_CYCLES, usable)

    def span(c0, c1):
        """index range covering whole cycles c0..c1 (exact phase via t)."""
        i0 = int(round(c0 * per * spt))
        i1 = int(round(c1 * per * spt))
        return slice(i0, i1)

    s = span(n_cyc_total - n_an, n_cyc_total)
    Cl_v, Cl_y = project(t[s], cl[s], f)
    blocks = []
    for k in (2, 1):
        b = span(n_cyc_total - k * BLOCK, n_cyc_total - (k - 1) * BLOCK)
        blocks.append(project(t[b], cl[b], f))
    dv = abs(blocks[1][0] - blocks[0][0])
    dy = abs(blocks[1][1] - blocks[0][1])
    settled = bool(dv < max(SETTLE_REL * abs(Cl_v), SETTLE_ABS)
                   and dy < max(SETTLE_REL * abs(Cl_y), SETTLE_ABS))

    # how much of the lift is NOT at the forcing frequency (harmonics, beating)
    resid = cl[s] - np.mean(cl[s]) - (Cl_v * np.cos(2 * np.pi * f * t[s]) + Cl_y * np.sin(2 * np.pi * f * t[s]))
    frac_other = float(np.std(resid) / np.std(cl[s])) if np.std(cl[s]) > 0 else 0.0
    # dominant lift frequency over the window
    x = cl[s] - cl[s].mean()
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    fr = np.fft.rfftfreq(len(x), d=1 / spt)
    f_dom = float(fr[np.argmax(spec[1:]) + 1])     # as coded before Amendment 1 (kept for the record)
    # Amendment 1 (V03_VALIDATION_PLAN.md, 2026-11-27): frequency-based tests use the
    # refined estimator: Hann window, 8x zero padding, parabolic peak refinement
    f_dom_refined = float(fft_peak(t[s], cl[s]))

    out = dict(name=name, A_star=A, f_star=f, Ustar_forced=fo["Ustar"], D=cfg["D"], Re=cfg["Re"],
               shape=cfg["shape"], t_end=cfg["tstar_end"], cycles_total=n_cyc_total,
               cycles_analysed=n_an,
               Cl_v=Cl_v, Cl_y=Cl_y, E_star=np.pi * A * Cl_v, C_P=np.pi * f * A * Cl_v,
               Cd_mean=float(np.mean(cd[s])), Cl_mean=float(np.mean(cl[s])),
               Cl_rms=float(np.std(cl[s])),
               frac_lift_not_at_forcing=frac_other,
               f_lift_dominant_plainFFT=f_dom, f_lift_dominant=f_dom_refined,
               f_lift_estimator="refined (fft_peak), V03 Amendment 1",
               f_lift_dominant_over_f=f_dom_refined / f,
               blocks_Clv_Cly=blocks, settled=settled)
    json.dump(out, open(os.path.join(FIG, f"{name}_forced.json"), "w"), indent=2)

    fig, ax = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True)
    ax[0].plot(t, ts["y_D"], lw=0.8)
    ax[0].set_ylabel("y/D (prescribed)")
    ax[1].plot(t, cl, lw=0.6, label="Cl")
    tt = t[s]
    ax[1].plot(tt, Cl_v * np.cos(2 * np.pi * f * tt) + Cl_y * np.sin(2 * np.pi * f * tt) + np.mean(cl[s]),
               "--", lw=0.8, label="fit at forcing frequency")
    ax[1].axvspan(tt[0], tt[-1], color="0.9", zorder=-1, label="analysis window")
    ax[1].set_xlabel("t* = t U / D")
    ax[1].set_ylabel("lift coefficient Cl")
    ax[1].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"{name}: A* = {A}, f* = {f:.4f}; Cl_v = {Cl_v:+.4f}, Cl_y = {Cl_y:+.4f}, "
                 f"C_P = {out['C_P']:+.5f}")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"{name}_forced.png"), dpi=110)
    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    analyse(sys.argv[1])
