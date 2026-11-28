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

## 2026-11-25 — Amendment 2 approved; coarse-grid role decided; V02 proposal

- Project owner approved Amendment 2 (inlet + outlet absorbing layers) and a
  rerun of all four cases. Before running, I wrote Amendment 2 and the
  "role of the coarse grid" decision into VALIDATION_PLAN.md and committed
  them (commit e51603b). `run_fixed.py` default is now `--sponge inlet,outlet`.
  The Amendment 1 runs keep their own config.json, which records
  `edges: [outlet]`.
- Project decision recorded: ONE combined paper (simulation + box-fan
  experiment), draft by end of winter break. PAPER_NOTES.md reorganised
  around it.
- Wrote V02_PROPOSAL.md (spring-mounted cylinder): recommends a moving
  reference frame. The Re = 100, m* = 10 benchmark bands are PROVISIONAL.
  I could not read the full PDFs (no PDF text tool installed; nothing
  installed). Verified only: onset U* ≈ 4.6 (Cheng, Lien & Dowell 2024,
  arXiv:2406.04538, text); peak ≈ 0.6D at m* = 10 (abstract of Prasanth &
  Mittal 2008 blockage paper); A/D = 0.47 for m = c = k = 0 (Shiels et al.
  2001 abstract). The lock-in end (≈ 8 according to other papers' summaries)
  is unverified.

## 2026-11-25 — Step 5 (rerun): Amendment 2 validation runs

Same settings as before, plus an inlet absorbing layer (x = 0–3D).

**Old (Amendment 1) vs new (Amendment 2):**

| run | St | mean Cd | Cl amp | verdict |
|---|---|---|---|---|
| re100_D20 (A1) | 0.1675 | 1.472 ✗ | 0.401 ✗ | **FAIL** (stays recorded) |
| re100_D20_a2 | 0.1687 | 1.482 ✗ | 0.416 ✗ | **FAIL** (Cd 1.3% over 1.463) |
| re100_D40 (A1) | 0.1692 | 1.422 | 0.375 | PASS |
| re100_D40_a2 | 0.1707 | 1.435 | 0.398 ✗ (sec.) | **PASS** (primary); secondary Cl FAIL, 0.6% over 0.396 |
| re200_D20 (A1) | — | — | — | FAIL (blew up) |
| re200_D20_a2 | 0.1976 | 1.510 | 0.797 | **PASS** (stable, τ = 0.524) |
| re200_D40 (A1) | 0.1989 | 1.450 | 0.765 | PASS |
| re200_D40_a2 | 0.2008 | 1.445 | 0.760 | **PASS** |

All `_a2` runs: saturation check passed (Cl amplitude halves agree within
0.03%, Cd within 0.07%), ≥ 33 periods, St from FFT = St from peak spacing to
4 digits. Times: coarse 2.3–2.5 min (190–200 MLUPS); fine 26 min (142–144
MLUPS).

**Grid checks (`_a2`):**
- Re 100: St 1.21% (< 3%), Cd 3.23% (< 5%) → **PASS**
- Re 200: St 1.60% (< 3%), Cd 4.46% (< 5%) → **PASS** (the Cd margin is
  modest)
- Coarse St within 3% of fine at both Re: **yes** (1.2% and 1.6%).

**Coarse-vs-fine bias (known correction for coarse screening), (coarse − fine)/fine:**

| Re | St | Cd | Cl amp |
|---|---|---|---|
| 100 | −1.2% | +3.2% | +4.3% |
| 200 | −1.6% | +4.5% | +5.0% |

So on the coarse grid, St reads slightly low, while Cd and Cl read 3–5% high.

**Amendment 2 pre-registered upstream check:** centreline u/U at 3D upstream
of the cylinder = 0.9480 (A1) vs 0.9500 (A2), difference 0.20% of U
(limit 0.5%) → **PASS** (`figures/inlet_layer_check.json`, script
`src/check_inlet_layer.py`).

**Unexpected: Re 100 lift amplitude moved +6.1% from A1 to A2**
(0.375 → 0.398). St (+0.9%) and Cd (+1.0%) barely moved, and at Re 200 all
three moved < 1%. Investigation: the A1 run had ~10× more lift power at
acoustic frequencies (8.5e-5 vs 8.1e-6 of total), and its lift peak heights
wandered between 0.366 and 0.384. The A2 run's peaks are steady at
0.3975–0.3999. This suggests the A1 lift was disturbed by pressure waves
reflected off the (then non-absorbing) inlet, and A2 is the cleaner
measurement. But the wandering (±2.5%) does not obviously account for the
full 6% shift, so I have not proven this explanation. Practical consequence:
**Cl amplitude should be treated as uncertain by several percent from
boundary treatment**, while St and Cd are robust to ~1%. This matters for
later: harvested power depends on lift, so the boundary set-up must be kept
identical across all shapes, and some sensitivity check should be planned.

The secondary Cl criterion (≤ 0.396) is now missed by 0.6% on the fine grid.
Per the plan it does not change the run's PASS verdict. Recorded as a
secondary FAIL and not re-graded.

## 2026-11-26 — Step 1: tag v0.1-validation, push, release

Approved by the project owner. Annotated tag `v0.1-validation` on 9521942.
Pushed `main` and the tag to origin. Created a GitHub release with notes
stating: fine grid passes primary targets at Re 100 and 200; coarse Re 100
fails Cd (coarse = screening only, with documented bias); fine Re 100
secondary Cl misses by 0.6%; lift is boundary-sensitive by a few %.

## 2026-11-26 — Step 2: pypdf installed; VIV benchmark confirmation (partial)

`pip install pypdf` (7.1.1), approved; added to requirements.txt.
The requested primary sources (Singh & Mittal 2005; Prasanth & Mittal 2008)
are paywalled. No legal free copy was found (the author's page links only
to DOIs; the IAS repository says "full text not available"). Read in full
with pypdf instead: Menon & Mittal 2021 (JFM 907 A37; arXiv 2006.11649),
which gives Re = 100, ζ = 0, m* = 10: lock-in ends between U* = 7.5 and 8.0.
Onset U* ≈ 4.6 comes from Cheng et al. 2024 (HTML text). The peak amplitude
at exactly Re = 100 is **not confirmed from any full text**: it sits in
figures I cannot render, and the ~0.6D figure is from an abstract with
varying Re. Found inconsistent mass-ratio definitions across papers (factor
up to ~2.5); this must be resolved before freezing the V02 plan. Details in
V02_PROPOSAL.md §2b.

## 2026-11-26 — Step 3: v0.1.1 plan, then code

Plan written into VALIDATION_PLAN.md (v0.1.1 section) and committed before
any code. Code changes:
- `lbm.step`: new arguments `qlink`, `interp` (Bouzidi linear interpolated
  bounce-back), `ux_inf, uy_inf` (free-stream vector, ready for the moving
  frame), `tb_mode` (0 free-slip, 1 periodic, 2 open far field). The
  momentum-exchange force uses the actual leaving + returning populations.
  The Zou–He inlet now accepts uy_inf.
- `shapes.py`: `inside()` point test, `link_fractions()` (bisection for the
  wall position q on each boundary link), new `square` shape.
- `run_fixed.py`: `--bounceback {interp,halfway}` (default interp),
  `--topbottom {open,freeslip,periodic}` (default open; open adds top/bottom
  absorbing layers). Config records boundary-link and fallback counts.
- `analyze.py`: records mean Cl and the method; only circle runs are graded
  against circle targets.
- `src/run_queue.sh` + `queues/v011.txt`: generic run queue.

Sanity tests (not graded):
1. Old method (halfway + free-slip) reproduces `re100_D20_a2` over the first
   20 t* to 4e-13 in Cd and Cl (round-off). v0.1 behaviour is preserved
   exactly.
2. Wall positions from bisection lie on the true shape to < 6e-7 cells
   (circle; square at 0° and 2°).
3. Re 200, D 20, interp + open, 80 t*: stable, shedding, 0 fallback links,
   ~200 MLUPS (no speed loss).

Small deviation from the plan text, logged here: the plan said a link with
q < ½ and no second fluid node would use the q ≥ ½ formula. For small q
that formula extrapolates with weight 1/(2q) and can be unstable, so the
code uses plain bounce-back for such links instead. The configs record that
there are **0** such links for every circle and square case run here, so the
deviation has no effect on any result.

## 2026-11-26 — Step 3 results: v0.1.1 circle validation (squares still running)

Queue `queues/v011.txt` started 2026-11-25 21:59. All circle runs finished
cleanly. From about 00:23 the machine was mostly suspended (sleep; runs
advanced in short bursts at ~9 MLUPS average instead of ~200). Nothing broke:
the runs simply resume. The square-angle runs (set C) are still in progress
at the time of writing.

**Old vs new (circle; St / mean Cd / Cl amplitude; verdict):**

| case | v0.1 (A2: staircase, free-slip) | v0.1.1 set B (interp, free-slip) | v0.1.1 set A (interp, open) = final |
|---|---|---|---|
| Re 100, D 20 | 0.1687 / 1.482 / 0.416 **FAIL** (Cd) | 0.1705 / 1.412 / 0.367 PASS | 0.1709 / 1.415 / 0.341 PASS |
| Re 100, D 40 | 0.1707 / 1.435 / 0.398 PASS (Cl sec. FAIL) | 0.1715 / 1.414 / 0.384 PASS | 0.1718 / 1.417 / 0.354 PASS |
| Re 200, D 20 | 0.1976 / 1.510 / 0.797 PASS | 0.2016 / 1.390 / 0.675 PASS | 0.2010 / 1.384 / 0.663 PASS |
| Re 200, D 40 | 0.2008 / 1.445 / 0.760 PASS | 0.2022 / 1.408 / 0.719 PASS | 0.2019 / 1.403 / 0.714 PASS |

All v0.1.1 runs: every primary target and the Re 100 secondary Cl check
PASS. All saturated (rule 5.2), 0 interpolation fallback links.
v0.1 results, including the FAILs, stay on record unchanged.

**Grid checks (|coarse − fine|/fine, St / Cd / Cl):**

| | v0.1 (A2) | set B | set A (final) |
|---|---|---|---|
| Re 100 | 1.21 / 3.23 / 4.32% | 0.54 / 0.15 / 4.40% | 0.51 / 0.11 / 3.74% |
| Re 200 | 1.60 / 4.46 / 4.96% | 0.30 / 1.32 / 6.18% | 0.42 / 1.37 / 7.03% |

All grid checks PASS (St < 3%, Cd < 5%).

**Pre-registered convergence criterion (set B vs v0.1): 4 of 6 gaps smaller;
≥ 5 required → NOT IMPROVED.** St and Cd gaps shrank strongly (Cd by 4–20×),
but the lift-amplitude gaps did not: Re 100 4.32 → 4.40%, Re 200
4.96 → 6.18%. Figure: `figures/v011_convergence.png`; numbers:
`figures/v011_report.json`.

Observations (not used for grading):
- The sign of the coarse-grid lift bias flipped. With the staircase, coarse
  Cl read 4–5% HIGH. With interpolation it reads 4–7% LOW. So interpolation
  removed one error (the staircase), and that exposed a different
  resolution error of the opposite sign that the staircase had partly
  cancelled. Likely candidates (untested): resolution of the thin shear
  layers that roll up into vortices, or the BGK collision at low τ (Re 200
  coarse has τ = 0.524). That is a hypothesis, not a finding.
- The drag reduction came from the interpolation (fine Re 100 Cd
  1.435 → 1.414 with walls unchanged). Opening the top/bottom barely changed
  Cd (1.414 → 1.417) but lowered Cl by 8% at Re 100 (0.384 → 0.354) and 0.7%
  at Re 200. This again shows that lift is the boundary-sensitive quantity.
- Fine-grid values moved towards the unconfined references (Re 100: Cd 1.417
  vs 1.33, Cl 0.354 vs 0.33).

**Stop rule triggered** (owner's instruction: stop before v0.2 if
convergence is NOT IMPROVED). No v0.2 work started. v0.1.1 NOT tagged
(needs owner OK in any case).

## 2026-11-26 — Owner decisions; caffeinate; v0.1.2 TRT code

- Owner decisions: keep v0.1.1 (verdict NOT IMPROVED recorded in
  VALIDATION_PLAN with the "cancelling errors" idea labelled untested); try
  TRT as the last method change; then a lift grid study; v0.2 benchmark =
  Menon & Mittal 2021.
- Overnight slowdown: the Mac idled/slept, so runs crawled at ~9–50 MLUPS.
  The project owner's separate exoplanet job was also running on the same
  CPU (not touched). From now on every background run is launched under
  macOS's built-in `caffeinate -i`. The remaining square runs were stopped
  and relaunched that way; `v011_sq2_re200_D40` resumed from its checkpoint
  at step 140 000 (nothing recomputed beyond the last 5 000 steps).
- TRT code: `lbm.step` takes `omega_m` (1/τ⁻). Collision splits each pair
  (i, opposite) into symmetric and antisymmetric parts. τ⁻ = ½ + Λ/(τ⁺ − ½),
  Λ = 3/16. With omega_m = omega it is BGK. `run_fixed.py --collision
  {bgk,trt}` (default stays bgk until TRT is judged).
- Tests: BGK path reproduces `v011_re100_D20` (20 t*) to 5e-13; TRT at
  Re 200, D 20 (τ⁻ = 8.31) is stable over 60 t*.

## 2026-11-26 — v0.2 plan and code (no v0.2 validation run yet)

- `V02_VALIDATION_PLAN.md` committed before any v0.2 run. Amendment 1 (also
  before any run): the integrator test tolerance (1e-4 vs exact over 10
  periods) was impossible, because the scheme's known period error alone is
  ~4e-4. It was replaced with amplitude conservation 1e-6, period error =
  theory ±10% and < 1e-3, and log decrement ±1%.
- `src/structure.py`: Newmark average acceleration; m, k, c from m*, U*, ζ
  (m* = 2m/ρD², Menon & Mittal Eq. 2.3).
  `src/test_structure.py` → **PASS** (amplitude error 4e-15; period error
  5.85e-6 vs theory 5.85e-6; log decrement within 1e-5 of exact).
  `figures/v02_structure_test.json`.
- `lbm.step`: new `gy` uniform body force (Guo forcing, TRT-consistent
  split). With gy = 0 the results reproduce v0.1.1 to 6e-13.
- `run_fixed.py`: `--Ustar/--mstar/--zeta` switches to the moving-frame
  spring mode (free stream (U, −v), fictitious force −a, Newmark update each
  step). y, v, a are saved and checkpointed.
- Smoke test (not graded; `_test_spring`, D 20, U* = 5, 60 t*): amplitude
  grows 0.01 → 0.47D and drag rises. Behaves as expected.

## 2026-11-26 — Step 2 (owner's list): square angle check — FAIL

Square of side D, Re 200, v0.1.1 method (interp + open, BGK). Mean Cl over the
analysis window (t* 150–350):

| run | 0° | 2° | 5° | slope ratio s₂/s₁ | S1 | S2 | S3 | verdict |
|---|---|---|---|---|---|---|---|---|
| interp D40 (graded) | +0.007 | +0.157 | +0.199 | 0.19 | ✓ | ✓ | ✗ | **FAIL** |
| interp D20 | −0.005 | +0.015 | +0.126 | 3.78 | ✓ | ✓ | ✗ | FAIL |
| staircase D20 (comparison) | +0.000 | +0.088 | +0.106 | 0.14 | ✓ | ✓ | ✗ | FAIL |

Figure `figures/v011_square_Cl_vs_angle.png`, numbers `figures/v011_report.json`.

Stability of the mean lift (50 t* blocks, t* 50–350):
- D40 2° and 5°: constant to ±0.001 → real, well-measured values.
- D40 0°: wanders ±0.025 between blocks (the S1 pass at 0.007 is within this
  wander).
- D20 5°: wanders 0.11–0.145 (slow modulation) → not steady.
- D20 2° (interp): constant 0.015 but 10× below D40. Staircase D20 2°: 0.083–0.092 (drifting).

What this means:
1. The pre-registered smoothness test fails on every grid and method. On the
   fine grid, lift rises steeply between 0° and 2° and then flattens. The
   test assumed roughly linear lift up to 5°; that assumption looks wrong
   for a square at Re 200 (near the galloping threshold Re ≈ 159), not
   necessarily the solver. **Hypothesis, untested:** a genuinely nonlinear
   (steep, then saturating) mean-lift curve near 0°.
2. Small-angle mean lift on a sharp-cornered body is **extremely grid
   sensitive**: 2° lift differs 10× between D20 and D40. The quasi-steady
   model must not use D20 for lift slopes.
3. Possible implication for the QS model (NOT adopted; owner decides):
   finer angle steps near 0°, the converged grid, longer averaging at 0°.
No criterion changed; verdict stays FAIL.

## 2026-11-26 — Step 3 result: v0.1.2 TRT → PASS, adopted

Queue `queues/v012.txt` (under caffeinate). All four runs PASS all targets
(Re 100 secondary Cl included), all saturated.

| | v0.1.1 (BGK) St / Cd / Cl | v0.1.2 (TRT) St / Cd / Cl |
|---|---|---|
| Re 100 D20 | 0.1709 / 1.415 / 0.341 | 0.1713 / 1.419 / 0.346 |
| Re 100 D40 | 0.1718 / 1.417 / 0.354 | 0.1718 / 1.418 / 0.356 |
| Re 200 D20 | 0.2010 / 1.384 / 0.663 | 0.2020 / 1.410 / 0.675 |
| Re 200 D40 | 0.2019 / 1.403 / 0.714 | 0.2017 / 1.412 / 0.722 |

Grid gaps (TRT vs BGK): Re 100 St 0.30/0.51, Cd 0.10/0.11, Cl 2.80/3.74 %;
Re 200 St 0.17/0.42, Cd 0.10/1.37, Cl 6.61/7.03 %. Pre-registered rule →
**PASS** (`src/report_v012.py`, `figures/v012_report.json`).

Interpretation: TRT made the coarse grid agree better with the fine one for
everything, mostly by raising the coarse-grid lift and drag (consistent with
the "effective wall position depends on τ" explanation, which predicts
exactly this kind of coarse-grid shift). This is consistent with, but does
not prove, that explanation. The Re 200 lift gap remains large (6.6%): TRT
helps but is not the whole story. The grid study quantifies what is left.

TRT is now the default (`--collision trt`). Last method change before v0.2.

Grid study launched (D30 at Re 100 and 200; D60 at Re 100), method v0.1.2,
reusing `v012_*_D20/D40` as pre-registered.

## 2026-11-26 — Square check follow-up: literature comparison at 0°; job-start bug

**Literature check (tested: direct comparison).** Sohankar, Norberg &
Davidson (1998), IJNMF 26, 39–56 (full text read with pypdf), square at 0°,
Re 200, finite-volume, blockage 2.5%: St 0.165, Cd 1.415, rms lift 0.229
(their Table III). Ours (v0.1.1, open boundaries, square at 0°, Re 200):

| run | St | Cd | rms Cl |
|---|---|---|---|
| Sohankar 1998 (2.5% blockage) | 0.165 | 1.415 | 0.229 |
| interp D40 | 0.153 (−7%) | 1.565 (+11%) | 0.513 (2.2×) |
| interp D20 | 0.148 | 1.687 | 0.657 |
| staircase D20 | 0.160 | 1.590 | 0.498 |

This is a large disagreement, especially in lift. Sohankar et al. themselves
report strong grid sensitivity of square-cylinder lift (rms lift changed 64%
with near-wall cell size at Re 200) and cite a study where rms lift changed 3×
between grids. So the literature range is wide, but a factor of 2 at our
finest grid is a red flag for **sharp-cornered bodies** in our solver.

Untested candidate causes:
(a) at 0° the square's front and back faces lie exactly on grid nodes, so
   the wall fractions are q ≈ 0. Linear Bouzidi interpolation is least
   accurate there (a fluid node sitting on the wall);
(b) under-resolved corner separation at D ≤ 40;
(c) BGK τ-dependence (v0.1.1 runs; TRT not yet tried on the square);
(d) blockage difference (they 2.5% walls, we open). This would push us the
   other way for Cd, so it is unlikely to explain it.
Galloping literature: Joly, Etienne & Pelletier (2012), JFS 28, 232–243
(abstract only): a quasi-steady model predicts the onset of galloping at low
Re. The Re ≈ 159 threshold was not confirmed from text. Note that our check
was at **Re 200** (above that threshold), not Re 100.

**Job bug (mine):** the v0.2 sweep was set to start when the log showed
"done gs_v012_re200_D30", but my pattern had one space and the log has two.
It waited idle from 10:25 to 10:30 and was then started by hand. Owner limit
now: max 2 background jobs (v0.2 sweep first priority, then grid study).
Currently running: grid study D60 + v0.2 coarse sweep.

## 2026-11-26 ~11:50 — Owner decisions; square follow-up and v0.2 Amendment 2 pre-registered

Owner chose Option B for the square (after the v0.2 sweep), asked for a
pre-registered Sohankar benchmark (Re 200 and Re 100), a frequency-based
lock-in rule for the coarse sweep, a D = 30 amplitude confirmation at 3 U*,
and a post-hoc (labelled) D30-D40-D60 report for the grid study.

**Correction to my earlier Sohankar comparison.** Reading their Table IV
fully: the values I compared against (St 0.165, Cd 1.415, rms lift 0.229)
are from their COARSEST grid (Δ = 0.5, Table III). Their own refinement to
Δ = 0.10 gives, at Re 200, St 0.150, Cd 1.462, rms lift 0.377 (they report
a 64% rms-lift change with grid). Against these, our v0.1.1 BGK D40 square
is St +1.7%, Cd +7.0%, rms lift +36% (not 2.2×). The sharp-corner concern
is smaller than I said but rms lift is still well off. Their top/bottom
boundaries are frictionless walls at H = 20d (5% blockage), not open.

**Tested fact (geometry, no flow):** at 0° with the centre on a whole cell,
116 of 230 boundary links of the D20 square have wall fraction q < 0.05
(front/back faces on nodes). With a +0.5-cell shift all links have q = 0.5.

Code: `run_fixed.py --xshift` (default 0, no effect on running sweep);
`analyze_spring.py` adds the Amendment 2 frequency rule, keeping the
original amplitude rule in the output. Queue: queues/square_followup.txt
(7 runs; D20 unshifted TRT control added, explained in VALIDATION_PLAN).

## 2026-11-26 12:56 — gs_v012_re100_D60 finished (150 min, 84 MLUPS shared); grid study graded

D60: St 0.1720, Cd 1.418, Cl 0.3565 (circle targets all PASS). Report:
`python src/report_gridstudy.py v012` → figures/gridstudy_v012.json/png.
Verdict written to VALIDATION_PLAN.md ("Lift grid study — verdict"):
Re 100 lift CONVERGED at D40 (0.24% from D60); Richardson unreliable at both
Re (Re 100: growing increments, no order p; Re 200: oscillatory); error bars
lift 0.31% / 6.7%, power first estimates 0.62% / 13.4%; Re 200 FLAGGED.
Post-hoc (labelled) D30 analysis also recorded; D30 not adopted.
Grid-study slot is now free; per owner, nothing else starts until the sweep
finishes (square and D30 confirmation runs wait for it).

## 2026-11-26 ~13:05 — D30 adoption test pre-registered; Re 200 D60 launched
Owner decision: run circle Re 200 D60 now in the free slot; add square D30 0°
to the square queue; pre-register the D30 adoption test (VALIDATION_PLAN.md).
Part (a) was already seen (0.31%) and is disclosed as such.

## 2026-11-26 15:38 — gs_v012_re200_D60 done (156 min, shared). Re 200 lift converged at D40 (0.01% from D60); D30 test part b passes (0.13%). Recorded in VALIDATION_PLAN; to be reported with the square follow-up per owner.

## 2026-11-26 16:43 — v0.2 coarse sweep finished (26 runs); graded at 500 t*
Stiff check PASS (St +0.02%, Cd 0.00%). Nine runs not settled → extended to
800 t* per V02 plan Section 4 (queues/v02_extend.txt, resumes from
checkpoint; 500 t* results committed first). Found that the Amendment 2 F1
test misfires at U* = 6.5 (lift 3rd harmonic dominates when f_y ≈ f_n with
ζ = 0; spectrum checked). Logged in V02_VALIDATION_PLAN; rule unchanged
pending owner. Square follow-up queue (8 runs) started in the second slot.
D30 lock-in confirmations wait for the extensions and the owner's call on F1.

## 2026-11-26 21:06 — Square follow-up finished (8 runs); graded
Square FAIL (benchmark fails at Re 100 and 200 on rms lift, Re 200 also St
by 0.8 points over; S3 fails again under TRT); shift effect significant
(D40: rms lift 15.6%); D30 adoption test FAIL (part c, square rms 4.5%) →
D40 stays power grid. Details in VALIDATION_PLAN.md.
Literature (tested by reading the text, Sohankar 1998 §4.5): at Re 150-200
the 0° flow separates at the FRONT corners; as α rises the lower separation
point moves downstream and reaches the rear corner at α ≈ 6°; and for
Re > 100 the mean lift has a local minimum near α ≈ 6°, crossing zero at
10-20°. So a strongly non-linear lift curve between 0° and 6° at Re 200 is
reported physics, not necessarily a numerical fault. NOT verified: their
sign convention for α and lift (Figure 6 not readable from extracted
text), and whether our runs show the same separation switch (we save only
an end-of-run snapshot, not a time-averaged field).

## 2026-11-26 22:17 — Owner decisions; overnight runs
v0.2 graded by the original amplitude rule (PASS); frequency rule FAIL kept;
Option A post hoc reported. Square D60 test and the HARD GATE on
sharp-cornered shapes pre-registered (VALIDATION_PLAN.md). Overnight, 2 jobs
under caffeinate: job 1 = D30 confirmations (3) then the two shifted D60
squares; job 2 = the two unshifted D60 squares.

Wrote RUNTIME_ESTIMATE.md (owner item 4; no runs). Settling times measured from the coarse sweep (m* 10 vs 20: 2.0–2.8× longer), extrapolated ∝ m* (untested). Free vibration at m* ~200 on D60 does not fit the break; options listed (forced-oscillation energy maps recommended for discussion).

## 2026-11-26 22:52 — Disk report, settling calibration pre-registered, prescribed-motion draft
Disk 96% full (9.1 GB free); runs/ 4.5 GB, 90% checkpoints. Cleanup policy proposed in RUNTIME_ESTIMATE.md §5 (nothing deleted). Settling calibration (6 runs, D20, m* 50/100) pre-registered in V02_VALIDATION_PLAN.md; starts when the unshifted D60 square job frees its slot (~03:30). PRESCRIBED_MOTION_DRAFT.md written (draft, not adopted).

## 2026-11-27 05:10 — Overnight status
D30 confirmations done (see V02_VALIDATION_PLAN). Unshifted D60 squares done:
- Re 200 unshifted D60: St 0.1583 (+5.5%), Cd 1.525 (+4.3%), rms Cl 0.460 (+21.9%)
- Re 100 unshifted D60: St 0.1514 (+3.7%), Cd 1.534 (+3.8%), rms Cl 0.195 (+27.7%)
Shifted D60 squares still running (Re 200 started 01:28; Re 100 next). Settling calibration started 05:03 in the freed slot. Literature search for a second square reference at Re 100 found nothing verified (one candidate page returned 403).

## 2026-11-27 07:40 — Square D60 test graded: FAIL → STOP
Last shifted D60 (Re 100) finished. Re 200: unshifted St +5.5% (fail), shift
effect on rms Cl 8.2% (fail). Re 100: unshifted rms Cl +27.7% (fail), shift
effect 2.3%. D60 does not fix it (VALIDATION_PLAN.md). Hard gate holds: no
cornered-shape runs; options to the owner. Free slot used for the
pre-registered D30 U* 7.75 extension to 800 t* (circle; resumed from the
checkpoint at 500 t*). Settling calibration still running.

## 2026-11-27 08:05 — D30 U* 7.75 extension done
800 t*: A* 0.181, energy PASS, synchronised, still not settled (blocks
0.188/0.184/0.181, slowly decaying). Reported as not settled per Section 4.

## 2026-11-27 09:20–09:45 — Owner decisions; push; cleanup; new code
- Pushed main (9521942..5240772). Before the push I checked tracked files and commit emails for personal info: only the allowed README author line and the GitHub noreply address.
- Checkpoint cleanup (owner-approved rule: finished + graded + committed + not marked for extension/restart): 74 checkpoint.npz deleted, list in cleanup_2026-11-27_deleted_checkpoints.txt. runs/ 5.6 → 1.4 GB; disk 7 → 19 GB free. Kept: all time series, fields, configs, logs; checkpoints of diagnostic/test runs (not graded) and of the running calibration.
- Solver: opt-in convective outlet (`--outlet convective`) and forced mode (`--forced-A`, `--forced-Ustar`, `--forced-ramp`). Default path: a 20 t* rerun of v012_re100_D20 matches the original to 1e-12.
- Mistake caught: I edited src/run_queue_v2.sh while two queues were running it (bash reads scripts as it goes, so this can break running jobs). Restored it from git within seconds; the change went into a new src/run_queue_v3.sh instead.
- Sohankar-domain test pre-registered (VALIDATION_PLAN.md) and started 09:27.
- Prescribed motion adopted; V03_VALIDATION_PLAN.md pre-registered; analyze_forced.py written; queue queues/v03_validation.txt (32 runs) waits for a free slot.

## 2026-11-27 10:15 — Shape decision; crescent geometry from the paper
Owner: shapes = circle, square, D-section, crescent (triangle dropped). Recorded in STUDY_PLAN.md with the reason (Terrington, Thompson & Hourigan 2025, JFM 1024 A48). Read the paper (open-access PDF; the text extraction garbled the equations, so I rendered pages 4, 7, 8, 17, 34 and 36 as images and read them). All parameters are in CRESCENT_SPEC.md with sources. Open points for the owner: which optimum (suggest OpUM_P); Eq. (2.13) as printed conflicts with Figs 4 and 9; orientation (hollow side upstream) is inferred, not stated; thickness 0.05 D ≈ 2 cells at D40. Tip-resolution check proposed in STUDY_PLAN.md. No crescent runs.

## 2026-11-27 10:40 — Sohankar-domain FAIL; reference spread; crescent geometry
- Sohankar-domain square test graded: FAIL (rms lift +27.7% at Re 200, +36.2% at Re 100; both runs clean). Gate stays closed. Recorded in VALIDATION_PLAN.md.
- Prescribed-motion validation queue (32 runs) started at 10:37 in the freed slot (run_queue_v3.sh).
- Reference spread (post hoc, informational): read 3 extra sources myself (ENCIT 2000, arXiv:2404.12123, INCAS 2022); Sen 2011, Sharma & Eswaran 2004 and Franke 1990 had no open copy, so none of their values are used. One source's quoted-literature table was rejected as unreliable (wrong citation numbering; its Sohankar values do not match Sohankar's tables). SQUARE_OPTIONS.md has the spread, options and a recommendation.
- Crescent: Eq. (2.13) range is printed as −0.5 ≤ y_c ≤ 0.5. The paper's own x_cam column (8 rows) matches only the centred symmetric reading, so the printed form is a bracketing typo; this also fixes the orientation (hollow side upstream, given inlet at x = −L_B, u = (1,0,0)). src/crescent.py builds OpUM_P (registered as shape "crescent"; no flow runs). Geometry-only leak count at D40/60/80: leaks at every grid near the tips (tip thickness → 0); the proposed "zero leaks" rule is unattainable (kept visible, flagged). Reduced D80 crescent map options with runtimes in STUDY_PLAN.md.

## 2026-11-27 11:10 — Settling calibration graded
Linear-scaling rule FAILS (U* 5: b = 2.1, because the body leaves lock-in at m* ≥ 50); b = 0.98 (U* 6), 1.27 (U* 7). Amplitude unchanged with m* where locked in. Energy check FAIL at U* 7 for m* ≥ 20 (flagged). RUNTIME_ESTIMATE §7 updated. Only the v0.3 validation queue is running (1 job).

## 2026-11-27 11:34–11:41 — V03 Amendment 1; v0.3 grader; rule audit
- V03 Amendment 1 committed 11:34:14 (refined frequency estimator for frequency-based tests; T1 FAIL as written kept).
- report_v03.py committed 11:35:42, before any T3 result was opened.
- Rule audit (RULE_AUDIT.md, src/rule_audit.py): 84/92 synthetic cases return the expected verdict. Can't-pass-by-design: T1 plain FFT (amended), forced-run settling at unlocked points. Other findings: unguarded s2/s1 crash in report_square_followup.py, inclusive/strict boundary inconsistency, energy-check window-phase error ~±0.005, coarse "throughout" check for unsettled spring runs. No past verdict changed; v0.2 PASS shown not to depend on finding 6. Two of my own synthetic cases were wrong at first and were corrected (logged in RULE_AUDIT.md).

## 2026-11-27 13:20 — v0.3 validation graded: FAIL (T3 at U* 5.0) → STOP
T1 PASS (Amendment 1), T2 all PASS, T3 PASS at U* 6/7/7.5, FAIL at U* 5.0 (two wake states; the rule follows the low-drag one). 7 pre-registered extensions done; no verdict changed. Diagnosis and an untested hypothesis are recorded, labelled post hoc. Options to the owner. No jobs running.

## 2026-11-27 16:33 — v0.3 decision: option (b) + two-state flag
- Owner: test the air-like-m* hypothesis (b); add the two-state flag (a) to
  STUDY_PLAN; the v0.3 FAIL stays.
- Pre-registered as V03 Amendment 2, before any run. Two facts from the
  records go against the owner's wording and are written into it:
  - at U* 5, m* 50 settled at a small amplitude (0.125), so the expected
    result is not "no oscillation";
  - the free frequency at U* 5 is 1.9–3.75% below 1/U*.
- Grader src/report_v03b.py (checked on synthetic cases); queue
  queues/v03b_airlike.txt (21 runs).
- Two-state flag added to STUDY_PLAN (thresholds ΔCd 0.25, ΔCl_y 0.75, set
  from the v0.3 maps; disclosed).

## 2026-11-27 18:40 — owner decisions after test (b) pre-registration
- Both Amendment 2 deviations accepted. The 5 rule-audit fixes are
  approved for future tests only, and graders are to be added for the
  hand-graded tests.
- Square: option (a), ±30% lift/power uncertainty, recorded in PAPER_NOTES
  with the ranking rule. The D80 check is pre-registered and can only
  raise U.
- Gate lifted for cornered-shape VALIDATION runs only.
- Crescent geometry adopted. The grid rule (5% vs next finer grid) is
  pre-registered.
- D-section: no citable fixed-body Re 100 value could be read.
  - Chen et al. 2023 (JFM 971 A5, OA): stationary St only as a line in
    figures.
  - Chen et al. 2022 (JFM 941 A52): paywalled.
  - Gupta et al. 2025: none.
  - Not queued; the owner is told.
- New: CORNERED_VALIDATION_PLAN.md, src/report_crescent_grid.py and
  src/report_square_d80.py (both checked on synthetic cases), and 3 queue
  files.

## 2026-11-27 19:10 — PAUSED (owner) until about late January
**Stopping.**
- Test (b) had about 40 min of runs left, plus the pre-registered
  extensions: more than the owner's ~30 min limit. So it was stopped, not
  finished.
- Order:
  1. stopped both queue loops and their caffeinate wrappers;
  2. waited until both running jobs (fa20_U7.0_A0.2, A0.3) had written a
     complete checkpoint (step 10 000);
  3. stopped them; they resume from it;
  4. stopped my background waiter loop.
- Test (b) is not graded and no result was opened.
- Checked afterwards:
  - no run_fixed / queue / analysis process;
  - no caffeinate process;
  - no crontab, no scheduled tasks, no session cron jobs.
  - Other processes on this Mac belong to a different project and were
    not touched.

**Pending, approved (not started):**
- crescent grid check;
- square D80 check;
- D-section benchmark (blocked);
- audit fixes 2/5/6, saved as patches/audit_fixes_2_5_6.patch, to be
  applied after test (b) is graded.

**Privacy fix:** figures/rule_audit.json recorded a temporary-folder path
containing the account's username. Redacted, and rule_audit.py no longer
writes it.

RESUME.md has the full state and the restart commands.

**Disk use (nothing deleted):** project 3.2 GB.
- `runs/`: 3.2 GB, NOT in git. It holds:
  - checkpoints 2.0 GB (73 files);
  - time series 0.72 GB (143);
  - field snapshots 0.67 GB (143);
  - configs and logs 2 MB.
- `figures/` 28 MB, `.git` 30 MB, code and plans < 1 MB.
- Recreating every run from scratch: about 64 job-hours (about 35–40 h
  elapsed at 2 jobs).

## 2026-11-27 19:25 — push and cleanup (owner-approved)
- The username in the redacted temp path (old commit) was the Mac account
  name `julienrequa`; the rest of the path was temporary-folder parts.
  Owner condition met, so all 28 commits were pushed (5240772..99d1d66).
- LICENSE kept as is (owner).
- **Cleanup:** deleted 50 checkpoints, 1405 MB. List:
  cleanup_2026-11-27_pause_deleted_checkpoints.txt.
  - Kept, as the owner listed: all time series, configs, logs and flow
    snapshots; test (b) checkpoints (18); v02cal_m100_us5.0;
    fm20_U5.0_A0.6 and A0.7.
  - Also kept: re200_D20 and _diag_U005 (46 MB). They are blown-up runs
    with no time series, so the checkpoint is their only saved state, and
    they never finished normally. A conservative exception; the owner can
    still delete them.
  - runs/ is now 1.9 GB. Free disk space: 18 → 19 GiB (df).
- 2026-11-27 19:35 (owner): the two crashed-run checkpoints (re200_D20,
  _diag_U005; 46 MB) were also deleted. Their crashes are documented
  above. They were added to the deletion list (52 files, 1451 MB in all).
  Remaining checkpoints: 21 (18 test (b), v02cal_m100_us5.0,
  fm20_U5.0_A0.6, A0.7). runs/ is 1.8 GB; about 20.3 GB free.
- **Project fully paused.**
