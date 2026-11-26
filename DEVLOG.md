# DEVLOG

Full lab record: what was done, why, results, dates. Newest entries at the bottom.

---

## 2026-11-25 — Step 1: environment

Python 3.12.4 (Anaconda), numpy 1.26.4, scipy 1.13.1, matplotlib 3.8.4,
numba 0.59.1 already installed. Nothing installed. Machine: Apple M3, 8 cores,
8 GB RAM. `requirements.txt` pins these versions. Numba is used for the solver
because a pure-NumPy LBM step creates many temporary arrays and is several
times slower; Numba compiles the inner loop to machine code and can use all
CPU cores.

## 2026-11-25 — Step 2: repository setup

- `git init` (branch `main`), remote `origin` = the project's GitHub repo
  (nothing pushed).
- Local git identity uses the GitHub ID+username no-reply address format
  (same format as the other project repo; confirmed with `gh api user`).
- Created `src/`, `runs/` (gitignored), `figures/`, README, LICENSE (MIT),
  DEVLOG, PAPER_NOTES, VALIDATION_PLAN, `.gitignore`, `requirements.txt`.

## 2026-11-25 — Step 3: validation plan (pre-registered)

Wrote `VALIDATION_PLAN.md` with targets, acceptance bands, grid check,
domain/boundary settings, and analysis rules, and committed it before writing
or running any solver code. Choices made here (not given in the brief):
- Lattice inlet speed U = 0.08 (Mach 0.14). U = 0.05 would make τ = 0.515
  at Re 200 / D 20, too close to the 0.51 stability limit; 0.1 would raise
  compressibility error. 0.08 keeps every τ ≥ 0.524.
- Run length 350 t*, analysis window = last 200 t* (≥ 33 periods).
- Saturation check (2% Cl amplitude / 1% Cd between halves of the window).
- Re = 200 Cd band interpreted as 1.17–1.54 (10% below 1.3 to 10% above 1.4).
- Cl amplitude graded only at Re 100 (no target given for Re 200).

## 2026-11-25 — Step 4: solver

Files:
- `src/shapes.py` — shape functions → solid mask; registry `SHAPES`, rotation
  angle built in. Only `circle` implemented.
- `src/lbm.py` — D2Q9 BGK kernel (Numba, parallel over rows, fused
  "pull" stream+collide), Zou–He inlet, zero-gradient outlet, free-slip
  top/bottom, halfway bounce-back on the body, momentum-exchange forces.
- `src/run_fixed.py` — fixed-body runner: config, initial perturbation,
  progress log every 10 t*, atomic checkpoints every 10 000 steps, resume by
  re-running the same command (also used to extend a run: pass a larger
  `--tstar`).
- `src/analyze.py` — implements VALIDATION_PLAN.md §5 rules exactly; grades
  against §2; grid check §3; figures + results JSON.

Problem met: first compile failed (Numba inferred a float index because a
loop variable was reassigned); fixed by forcing integer types.

Smoke test (`runs/_smoke_test`, 25 t*, Re 100, D 20, not a validation run):
no NaN, max local Mach 0.18, Cd ≈ 1.25 at t* = 20 (before shedding is
established), checkpoint resume works. Speed ≈ 280 MLUPS (million lattice
updates per second) on 8 cores. Staircase circle at D = 20 has the area of a
circle with D = 19.93 (0.3% smaller than nominal).

## 2026-11-25 — Step 5a: first run failed (outlet echo) → diagnosis → Amendment 1

**Run `re100_D20` (now `re100_D20_v1`), 2.2 min, 216 MLUPS.**
Shedding started at t* ≈ 30. Between t* 40 and 100 the signal was clean:
St = 0.173, Cd = 1.44. After t* ≈ 100 a disturbance grew until lift spikes
reached ±10. The analysis gave St = 0.536, Cd = 1.575, Cl amplitude = 2.3, and
NOT CONVERGED (Cl amplitude halves differ by 25%). The vorticity snapshot
showed a normal wake, but also stripes filling the whole channel, upstream
too: pressure waves.

Spectrum check: lift peaks at St = 0.536 / 0.889 / 1.255 / 1.608 equal the
channel's transverse acoustic modes n·c_s/(2H)·√(1−Ma²) for n = 3, 5, 7, 9
(0.536 / 0.893 / 1.250 / 1.608). Drag peaks at the even modes (0.36, 0.72,
1.44). So sound waves were bouncing between the top and bottom walls and
being fed energy. (The LBM is slightly compressible, so it carries sound. Real
air at these speeds has acoustic frequencies far above the shedding frequency,
so this is purely a numerical artifact.)

Diagnostic runs (200 t*, Re 100, D 20; `runs/_diag_*`; summary script in the
session scratchpad, numbers copied here):

| variant | St (100–200) | Cd | lift power at St>0.4 |
|---|---|---|---|
| periodic top/bottom | 0.1675 | 1.473 | 0.002 |
| sponge outlet only | 0.1675 | 1.473 | 0.000 |
| sponge all edges | 0.1688 | 1.486 | 0.000 |
| U = 0.05 | blew up (NaN at τ = 0.530) | | |

Conclusion: the plain zero-gradient outflow reflects and amplifies the
pressure pulses that vortices make when they leave the domain. Fix: an
absorbing "sponge" layer over the last 3D before the outlet. This is a
standard technique. Free-slip walls are kept as planned. Written up as
**Amendment 1** in VALIDATION_PLAN.md and committed before the official runs.
Targets and analysis rules are unchanged. Disclosed: the diagnostics previewed
coarse Cd ≈ 1.47, just above the Re 100 acceptance band (≤ 1.463).

Code changes: `lbm.step` has new `periodic_y` and `sponge` arguments.
`run_fixed.py` has `--topbottom` and `--sponge` options; the default is now
`--sponge outlet`.
