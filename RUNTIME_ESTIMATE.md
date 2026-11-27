# Runtime estimate for the main study (input to STUDY_PLAN)

Written 2026-11-26, before any main-study run. No runs were made for this
document. Every number is either **measured** (from runs already done) or
**extrapolated** (and labelled).

## 1. What one run costs

The domain is 40D × 20D and the inlet speed is U = 0.08 (lattice units), so
one convective time unit t* = D/U is D/0.08 time steps. Cell updates per t* are:

    (40D × 20D cells) × (D / 0.08 steps) = 10 000 · D³

**Measured speed** on this machine (Numba, all cores):
- one job alone: about 100–120 million cell updates per second (MLUPS);
- two jobs at once: about 120 MLUPS combined (each gets about half).

So the planning number is **120 MLUPS total**, whether one job or two.

| grid D | cells | updates per t* | wall time per t* (120 MLUPS) | 350 t* fixed run | 1000 t* | 3000 t* |
|---|---|---|---|---|---|---|
| 20 | 0.32 M | 8.0e7 | 0.67 s | 4 min | 11 min | 33 min |
| 30 | 0.72 M | 2.7e8 | 2.3 s | 13 min | 38 min | 1.9 h |
| 40 | 1.28 M | 6.4e8 | 5.3 s | 31 min | 1.5 h | 4.4 h |
| 60 | 2.88 M | 2.2e9 | 18 s | 1.75 h | 5.0 h | 15 h |

Check against real runs: gs_v012_re100_D60 (350 t*) took 150 min at 84
MLUPS while sharing, i.e. 105 min of the machine's combined capacity,
matching the table.

**D60 costs 3.4× D40 and 27× D20 per t*.** (Cost grows as D³: D² more cells,
and D more steps per t*.)

## 2. How long a spring-mounted run takes to settle

**Measured (coarse sweep, D20, ζ = 0):** time until the amplitude, averaged
over 5 oscillation periods, stays within 2% of its final value:

| U* | m* = 10 | m* = 20 | ratio |
|---|---|---|---|
| 5.0 (deep lock-in) | 52 t* | 102 t* | 2.0 |
| 7.0 (near the end) | 139 t* | 384 t* | 2.8 |
| 4.5 / 4.25 (near the start) | 750+ t* (beats, never fully settled) | 397 t* (4.5) | — |
| 8.0–8.5 (just past the end) | 430–680 t* | 480–600 t* | ~1 |

Deep inside lock-in at m* = 10 a run settles in 50–75 t*. Near the ends of
lock-in it takes 140–300 t*, and right at the edges it can take more than
700 t*, or never settle (beating between two frequencies).

**Why it should scale with m\*:** the fluid feeds energy into the body
at a rate set by the flow (∝ ρU³D). The energy stored in the oscillation is
½·m·ω²·y², which is ∝ m*. So the time to build up (or lose) the final
amplitude grows roughly ∝ m*. This is the standard result for galloping
growth rates (Den Hartog / quasi-steady theory: growth rate ∝ 1/m*). Our
two mass ratios fit it: doubling m* gave 2.0–2.8× longer.

**Extrapolated, NOT tested** (assuming time ∝ m*, from two points only):

| m* | settle, deep in lock-in or galloping | settle, near the range ends | plus the 200 t* analysis window |
|---|---|---|---|
| 10 (measured) | 50–75 t* | 140–300 t* | 250–500 t* total |
| 100 | 500–750 t* | 1 400–3 000 t* | 0.7–3.2 k t* |
| 200 | 1 000–1 500 t* | 2 800–6 000 t* | 1.2–6.2 k t* |
| 500 | 2 500–3 750 t* | 7 000–15 000 t* | 2.7–15 k t* |

Two things could change this:
- Damping (ζ > 0, needed to harvest power at all) removes energy every
  cycle, which speeds settling. This could shorten the times, perhaps a lot.
- At air-like m*, the VIV (lock-in) amplitude itself becomes very small
  and the lock-in range narrows. Galloping (cornered shapes) can still grow
  large, but slowly.

## 3. What the main study would cost (illustrative matrix)

There is no STUDY_PLAN yet, so the matrix is an example to show the scale:
**5 shapes (circle, square, D-section, triangle, crescent) × 2 Re (100,
200) × 8 flow speeds × 1 mass ratio × 2 damping values = 160 spring runs**,
plus the fixed-body runs for the quasi-steady model.

**Fixed-body runs for the quasi-steady model** (350 t* each; angles as in the
current plan, 0°, 2°, 5° and the mirror angles if needed → about 5 per
shape per Re):
- 5 shapes × 2 Re × 5 angles = 50 runs. At D40: 26 h. At D60 for the 4
  cornered shapes and D40 for the circle: 4×2×5×1.75 h + 2×5×0.5 h ≈ **75 h**.

**Spring runs at m\* = 200** (1.2–6.2 k t* each, from Section 2):

| grid choice | per run | 160 runs |
|---|---|---|
| all D40 | 1.8–9 h | 290–1 400 h |
| circle D40, cornered D60 | D60: 6–31 h | ≈ 830–4 300 h |
| all D20 (screening only) | 0.2–1.2 h | 35–180 h |

**Machine time available:** winter break ≈ 14 days × 24 h = 336 h, if the
computer runs non-stop. Free-vibration runs at air-like m* on D60, at this
scale, **do not fit** (they would take 2.5–13× the whole break, before any
reruns).

## 4. Ways to make it fit (options for STUDY_PLAN, none adopted)

1. **Forced-oscillation (prescribed-motion) runs instead of free vibration
   for most of the power data.** Move the body sinusoidally at a chosen
   amplitude and frequency and measure the power the fluid puts in. This
   does not depend on m*, settles in roughly 50–100 t* (the wake only has to
   adjust, not the body), and gives an "energy map". Free-vibration
   amplitude and power for ANY m* and ζ can then be read off where fluid
   power = damper power. This is the method Menon & Mittal 2021 use. Cost:
   about 350 t* per point, so D60 ≈ 1.75 h per (amplitude, frequency)
   point. It needs new code (prescribed motion: easy in the moving frame,
   since the frame motion is then known).
2. **A few free-vibration runs at air-like m\* as confirmation only**, e.g.
   2 per shape at the predicted peak. Start them from a small kick at the
   predicted amplitude to skip most of the build-up (note: this picks one
   branch if there is hysteresis).
3. **Use the quasi-steady prediction to choose U\* points**, so fewer
   points are wasted where nothing happens.
4. **Measure, do not extrapolate, the settling time:** one cheap
   calibration at D20 with m* = 50 and m* = 100 at one U* (each about 20–40
   min). This would replace the guesses in Section 2. (Needs owner OK; not
   run.)
5. **Smaller domain** (e.g. 30D × 15D) roughly halves the cost but changes
   the validated setup, so it would need revalidation. Not recommended
   before the shape study.

**Hard gate reminder:** no main-study runs on any sharp-cornered shape
until the square passes the Sohankar benchmark (VALIDATION_PLAN.md).

## 5. Disk usage (measured 2026-11-26 ~22:45) and a proposed cleanup policy

**Now:** `runs/` = 4.5 GB (85 runs). The whole disk is **96% full, 9.1 GB
free** (most of it used by other things on the computer, not this project).
- checkpoint.npz: 82 files, **4.06 GB** (90% of runs/). A checkpoint holds
  the full flow state in float64 (9 numbers per cell) plus the force
  history: D20 ≈ 28 MB, D40 ≈ 95 MB, D60 ≈ 212 MB.
- fields.npz (final snapshot, float32): 0.40 GB in total (D60 ≈ 22 MB).
- timeseries.npz: 0.33 GB in total (≈ 4–6 MB per run).
- Largest files: the three D60 checkpoints (212, 212, 208 MB), then the
  D40 checkpoints (95 MB each, 12 of them).
- figures/ 17 MB, .git 19 MB.

**Tonight adds** about 1.3 GB (4 D60 squares ≈ 0.95 GB, 3 D30 runs ≈ 0.2 GB,
calibration ≈ 0.2 GB), leaving about 7.5 GB free.

**Projected for the main study** (prescribed-motion scenario, Re 100: about
310 D40 runs, 64 D60 runs and 32 D20 runs, including the quasi-steady
fixed-body runs):
- keep everything: ≈ **50 GB**, which does not fit;
- keep everything except checkpoints: ≈ **7 GB**, which barely fits;
- plus float32 time series and fields saved only for chosen runs: ≈ **2–3 GB**.
Long free-vibration runs (thousands of t*) would also need their time
series thinned (e.g. 50 samples per t* instead of every step), because the
per-step history alone reaches ≈ 200 MB per run at D60.

**Proposed policy (not applied; nothing is deleted without the owner's OK):**
1. A run's checkpoint is deleted once (a) the run is finished, (b) its
   analysis JSON and figures are committed, and (c) it is not marked as
   needed for an extension or as a restart seed. Keep: timeseries.npz,
   fields.npz, config.json, run_info.json, progress.log, *.out.
2. Restart seeds (e.g. a settled free-vibration state to start a
   neighbouring U* from) are listed explicitly in DEVLOG and kept.
3. Future code changes (not made yet): save time series in float32 and
   thinned for long runs; an option to skip fields.npz.
4. Current candidates for the first cleanup: checkpoints of all graded runs
   from v0.1, v0.1.1 (incl. free-slip set B), the v0.1.1 squares, the
   v0.1.2 circle validation and grid study, the v0.2 sweep and its
   extensions, and the Option B squares: about **3.8 GB** (everything
   except the runs running tonight). Their results are all in git.

## 6. Runtime for the owner's study scope (2026-11-27; for STUDY_PLAN, not final)
Scope (owner): prescribed-motion maps on **D40**, pre-registered **D60 spot
checks**, **Re 100 full maps + a reduced Re 200 map** (squares may not
gallop below Re ≈ 159). Planning speed 120 MLUPS total; 250 t* per map point.

| item | 4 shapes (circle, square, D-section, triangle) | 5 shapes (+ crescent) |
|---|---|---|
| Re 100 maps, 60 points per shape, D40 | 88 h | 110 h |
| Re 200 reduced maps, 30 points per shape, D40 | 44 h | 55 h |
| D60 spot checks: 6 per cornered shape at Re 100, 3 at Re 200; 2 + 2 for the circle | 39 h | 50 h |
| Fixed-body runs for the quasi-steady model, 5 angles × 2 Re, D40, 350 t* | 21 h | 26 h |
| Free-vibration confirmations, m* = 50, D40, 2 per shape at Re 100 (500–1650 t* each, from the measured m* = 50 settling times) | 6–19 h | 7–24 h |
| Validation: v0.3 D20 (32 runs), Menon & Mittal U* 7.5 comparison (8 D40 points), Sohankar-domain test | 5 h | 5 h |
| **Total** | **203–217 h** | **254–271 h** |
| **+15% (today two jobs gave ≈ 105 MLUPS, not 120)** | **234–249 h** | **292–312 h** |

Winter break ≈ 336 h of machine time if it runs non-stop. **4 shapes fit,
with about 90 h left for reruns and extensions. 5 shapes leave only 25–45 h,
which is not enough for one serious problem.** The circle work (validation,
then the circle Re 100 map, 22 h) can start before the break, which moves
about 30 h out of it.

Assumptions and risks:
- 60 points per shape assumes the draft's Mach limit (2πA*/U* ≤ 0.6) trims
  the grid. **But the m* = 10 free response at U* = 5 has A* = 0.53, i.e.
  2πA*/U* = 0.67, above that limit.** The limit would cut off part of the
  real response, so it must be revisited after the v0.3 validation (which
  includes A* up to 0.7 at U* = 5). Dropping the limit adds about 10 points
  per shape (≈ 15 h for 4 shapes at Re 100).
- Map points that need longer than 250 t* to settle (extended once to 400 t*)
  add cost; the margin is meant for this.
- Cornered shapes run only after the square passes (hard gate). If the
  Sohankar-domain test fails, this table does not apply to them.
- Disk: about 300 D40 runs without checkpoints ≈ 6 GB (fields + time
  series), so the approved cleanup rule must be applied as the study goes.

## 7. Settling calibration: measured (2026-11-27; replaces the §2 extrapolation)
Measured settling times at D20, ζ = 0 (V02_VALIDATION_PLAN.md):
- m* 50: 300 t* (U* 6) to about 1450 t* (U* 5, which has dropped out of
  lock-in) and 1190 t* (U* 7);
- m* 100: 570 t* (U* 6), 2660 t* (U* 7), and not settled after 3000 t*
  at U* 5.

Scaling: b ≈ 1.0 deep in lock-in, ≈ 1.3 near the end of lock-in. The §2
"∝ m*" guess was right deep in lock-in and optimistic near the edges.
Extrapolated to m* 200 with the measured b: about 1 100 t* deep in lock-in,
and about 6 400 t* near the end. Free vibration at air-like m* therefore
stays unaffordable for maps. This supports the prescribed-motion choice.

Free-vibration confirmations at m* = 50 (RUNTIME_ESTIMATE §6) used
500–1650 t*. The measurement (300–1450 t* settling + 200 t* window) gives
500–1650 t*, unchanged. With damping ζ > 0 (needed to harvest) they may
settle faster; not measured.
