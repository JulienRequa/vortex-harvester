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

## 2026-11-25 — Step 5b: official validation runs (method = plan + Amendment 1)

All runs: 40D × 20D, U = 0.08 (Ma 0.139), 350 t*, analysis window t* 150–350,
outlet absorbing layer. Machine: Apple M3, 8 cores, Numba parallel.

| run | τ | St | mean Cd | Cl amp | periods | saturation (Cl / Cd change) | verdict | wall time | MLUPS |
|---|---|---|---|---|---|---|---|---|---|
| re100_D20 | 0.548 | 0.1675 PASS | 1.472 **FAIL** | 0.401 FAIL (sec.) | 33.5 | 0.03% / 0.005% | **FAIL** | 2.4 min | 193 |
| re100_D40 | 0.596 | 0.1692 PASS | 1.422 PASS | 0.375 PASS | 33.8 | 0.29% / 0.03% | **PASS** | 28.5 min | 131 |
| re200_D20 | 0.524 | — | — | — | — | — | **FAIL (blew up)** | <0.1 min | — |
| re200_D40 | 0.548 | 0.1989 PASS | 1.450 PASS | 0.765 (report) | 39.8 | 0.21% / 0.03% | **PASS** | 30.5 min | 122 |

Grid check, Re 100 (D20 vs D40): St changes 1.0% (< 3%) PASS; Cd changes
3.6% (< 5%) PASS → **PASS**. `figures/gridcheck_re100_D20_vs_re100_D40.json`.
Grid check, Re 200: **not possible** because the coarse run blew up. Graded as
FAIL (incomplete).

St from FFT and St from the mean spacing of lift peaks agree to 4 digits in
every run (independent cross-check).

Observations:
- The coarse Re 100 failure is marginal: Cd = 1.472 vs a limit of 1.463
  (0.6% over); Cl amplitude 0.401 vs 0.396. Coarse values sit above fine
  ones (Cd +3.6%, Cl +6.7%), as expected for a staircase body only 20 cells
  across.
- All fine-grid values sit above the unconfined targets (Re 100: St +3%,
  Cd +7%, Cl +14%). That is the direction confinement pushes them (5%
  blockage between free-slip walls speeds up the flow around the cylinder),
  and 2D also overpredicts at Re 200. I have not separated how much of the
  offset is blockage and how much is resolution. A blockage study (e.g. 40D
  tall domain) would do that if needed.
- Small residual acoustic peaks remain in the spectra (≈ 1% of the shedding
  peak at St 0.536, 0.89). Faint upstream stripes are visible in the Re 200
  vorticity plot. They are not large enough to affect the graded numbers.

## 2026-11-25 — Step 5c: coarse Re 200 blow-up diagnosis

`re200_D20` (τ = 0.524, the lowest τ in the plan) produced NaN before the
first log line (t* < 10). Tracing it step by step (scratch script) shows that
the velocity field stays bounded near the cylinder (max |u| ≈ 1.5–1.7 U at
the shoulders) until step ≈ 1250 (t* = 5). The blow-up then starts at
x = 0.25D from the inlet. So the cause is the **Zou–He velocity inlet**
becoming unstable at low τ while start-up pressure waves (from the impulsive
start) reflect off it. It is not caused by the body.

Diagnostic (not official): the same case with absorbing layers at inlet
**and** outlet (`runs/_diag_re200_D20_inletsponge`, 100 t*) stayed stable,
with normal shedding (Cl ≈ ±0.78 by t* = 100).

Not adopted. Changing the inlet would be a second post-hoc method change.
For consistency it should also mean re-running all four cases, so I am
leaving the decision to the project owner (proposed **Amendment 2**: inlet
+ outlet absorbing layers, re-run all four cases, ≈ 65 min).

## 2026-11-25 — Step 6: speed and cost estimates

Measured speed (whole run, including logging/checkpoints):
- coarse (D = 20, 320k nodes): ≈ 190–215 MLUPS → **≈ 0.4 s per t***
- fine (D = 40, 1.28M nodes): ≈ 120–130 MLUPS → **≈ 5.1 s per t***
  (slower per node: the 180 MB of populations no longer fit in CPU cache).

Why the fine grid costs ~12× more: 4× as many nodes, and 2× as many time
steps per t* (U is fixed in lattice units, so a cell twice as small takes
twice as many steps to cross). That makes 8× more work, plus the cache
slow-down, giving ~12× measured.

**Spring-mounted run (rough estimate, to be checked in Step 2 of the plan).**
At air-like mass ratio m* ~ 100–500 the body responds slowly. In a
quasi-steady picture the amplitude grows like e^(σ t*) with σ ≈ a₁/(4 m*)
(a₁ = slope of the lift curve, order 1). For m* = 200 that gives e-folding
times of order hundreds of t*, so reaching a steady amplitude probably takes
~1500–4000 t* rather than 350. A moving body also needs extra work each step
(moving mask, refilling uncovered nodes, moving-wall bounce-back), assumed
+20%.
- coarse: ≈ 12–32 min per spring run
- fine:   ≈ 2.5–7 h per spring run

**Full multi-shape study (assumptions: 5 shapes × 12 flow speeds = 60 spring
runs; quasi-steady model 5 shapes × 7 angles × 3 Re = 105 fixed runs of
350 t*):**

| | spring runs | quasi-steady runs | total |
|---|---|---|---|
| all coarse (D = 20) | 12–32 h | ≈ 4 h | ≈ 0.7–1.5 days |
| all fine (D = 40) | 150–420 h | ≈ 52 h | ≈ 8–20 days of continuous compute |

A practical route is to screen on D = 20 and confirm key points on D = 40,
provided D = 20 is stable at Re up to 250. As it stands it is not (τ = 0.519
at Re 250 is even lower than the case that blew up). These numbers are
order-of-magnitude only, mainly because the growth time at high m* is a guess
until the first spring run.
