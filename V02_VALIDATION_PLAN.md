# V02 validation plan — spring-mounted circular cylinder, moving reference frame

Written and committed **before any v0.2 run** (2026-11-26). Targets, analysis
rules and pass/fail criteria must not change after results are seen. If
something turns out wrong, it is logged in DEVLOG.md and amended in a dated
section at the bottom; the original text stays visible.

## 1. Method (summary; details in V02_PROPOSAL.md, Option A)

- Fluid solver: the method selected in VALIDATION_PLAN.md (v0.1.2 TRT if it
  passed, otherwise v0.1.1 BGK), with interpolated bounce-back and open
  top/bottom boundaries, absorbing layers on all four edges, domain
  40D × 20D, cylinder at 10D, U = 0.08 lattice units. Every later shape uses
  **identical boundaries and settings**.
- **Moving reference frame.** The grid moves with the cylinder, which can
  only move transversely (y). In the cylinder's frame:
  - the free stream is (U, −ẏ). It is imposed at the inlet (Zou–He), at the
    open top/bottom edges, and as the absorbing-layer target;
  - every fluid node feels a uniform fictitious body force per unit mass
    g = −ÿ (Guo forcing scheme, split into symmetric/antisymmetric parts
    for TRT).
- **Fluid force on the body:** momentum exchange, as validated for the fixed
  cylinder. Pressure and viscous stress are the same in the lab and the
  translating frame, so no correction is needed.
- **Structure:** m·ÿ + c·ẏ + k·y = F_y (per unit span), advanced once per LBM
  step with the Newmark average-acceleration scheme (β = ¼, γ = ½), using
  the fluid force from the current step (explicit, staggered coupling). The
  body acceleration used for the fictitious force is that of the previous
  step.
- **Initial condition:** body at rest at y = 0; flow initialised as in the
  fixed runs (uniform stream + small perturbation).

## 2. Definitions (stated explicitly)

Following **Menon & Mittal (2021), J. Fluid Mech. 907, A37, Eq. 2.3**:

    m*·d²y*/dt*² + k*·y* = C_L,   m* = 2m/(ρD²),   k* = 2k/(ρU²),
    y* = y/D, t* = tU/D, C_L = L/(½ρU²D).

This equation is dimensionally consistent only with m* = 2m/(ρD²), so that
is the definition used. (Their appendix writes m* = m/ρD² for a different
case. The inconsistency is noted, and Section 6 checks its effect.)

- **m* = 10** → m = 5ρD² per unit span (= 6.37 × the displaced fluid mass
  ρπD²/4).
- Reduced velocity U* = U/(f_n·D), with f_n = (1/2π)√(k/m), the natural
  frequency **in vacuum**. U* is varied through the stiffness k; Re = 100 is
  fixed.
- Structural damping ζ = c / (2√(km)) = **0** for the benchmark.

## 3. Benchmark targets (Re = 100, m* = 10 as above, ζ = 0)

| Quantity | Literature | Source | Accept |
|---|---|---|---|
| Lock-in onset (first U* on the large-amplitude branch) | ≈ 4.6 | Cheng, Lien & Dowell 2024 (arXiv:2406.04538, text; Re 100, m* = 10, ζ = 0) | **4.25 ≤ U* ≤ 5.0** |
| Lock-in end (last U* on the large-amplitude branch) | between 7.5 and 8.0 | Menon & Mittal 2021 (text: circle locked in at U* = 7.5, desynchronised at 8.0) | **7.0 ≤ U* ≤ 8.5** |
| Peak amplitude A*max | ≈ 0.6 (abstract of Prasanth & Mittal 2008, Re varying) | **UNCONFIRMED** for exactly this case | report only (not graded) |

The tolerance bands are wider than the literature values because the sweep
resolution is 0.25 in U* and the low-Re branch ends are known to be
hysteretic (Singh & Mittal 2005).

**Benchmark PASS = onset AND end both inside their bands**, on the coarse
sweep, and confirmed on the converged grid (Section 5).

## 4. Measurements and analysis rules

- **Large-amplitude branch / lock-in (operational definition):** settled
  amplitude A* ≥ 0.1. Also reported: the dominant frequency of y (FFT), its
  ratio to f_n, and whether lift and displacement share the same dominant
  frequency (within 2%).
- **Amplitude A*:** ½ × (mean of y maxima − mean of y minima)/D over the
  analysis window (the same definition as for Cl). A*max = largest |y|/D in
  the window, also reported.
- **Frequency:** FFT of y over the analysis window (Hann window, 8×
  zero-padding, parabolic peak refinement), as for St.
- **Settling criterion:** split the run into consecutive blocks of 10
  oscillation periods. Settled when the block-mean amplitude changes by
  < 1% between the last two blocks. Analysis window = the last 200 t*
  (≥ 20 periods at all tested U*).
- **Run length:** 500 t*. If not settled, extend to 800 t*. If still not
  settled (e.g. quasi-periodic beating outside lock-in), report "not settled"
  and use the window's A*max; such a case counts as lock-in only if
  A* ≥ 0.1 throughout the last 200 t*.
- **Energy check (ζ = 0):** with no damper, no energy leaves the structure on
  average, so the mean fluid power ⟨F_y·ẏ⟩ over the window must be ≈ 0:
  |⟨F_y·ẏ⟩| / (rms F_y · rms ẏ) < 0.02. Failing this flags a numerical
  problem (graded as a health check for every run).
- **Harvested power (used from the shape study onwards; zero here because
  ζ = 0):** P(t) = c·ẏ², P̄ = time average over whole cycles in the window,
  C_P = P̄ / (½ρU³D). Check: ⟨F_y·ẏ⟩ = P̄ within 1%.

## 5. Runs

1. **Unit test of the structural integrator (no fluid):** free vibration
   from y₀ = 0.1D, ζ = 0 and ζ = 0.05. Must match the exact solution to
   relative error < 1e-4 over 10 periods (amplitude and phase).
2. **Zero-motion check:** a very stiff spring (U* = 0.5) must reproduce the
   fixed-cylinder St and Cd of the selected method within 0.5%.
3. **Coarse sweep (D = 20, screening):** U* = 3.0, 3.5, 4.0, 4.25, 4.5,
   4.75, 5.0, 5.5, 6.0, 6.5, 7.0, 7.25, 7.5, 7.75, 8.0, 8.25, 8.5, 9.0
   (18 runs).
4. **Converged-grid confirmation** (the grid chosen by the lift grid study):
   U* at the coarse onset, the coarse end, the U* of peak amplitude, and one
   just outside each end (5 runs; 3 if the converged grid is D = 60:
   onset, end, peak). The onset and end are graded on these too: each must
   be on the same side of A* = 0.1 as on the coarse grid.

## 6. Mass-ratio definition sensitivity (report only)

Coarse grid, the same run settings, at double the mass (m* = 20 in Eq. 2.3,
i.e. m/(ρD²) = 10, the appendix reading), at U* = 4.0, 4.5, 5.0, 7.0, 7.5,
8.0, 8.5. This shows how much the definition ambiguity moves the lock-in
ends.

## 7. Known limitations (stated in advance)

- Each run starts from rest. The hysteresis at the ends of lock-in (two
  possible responses depending on history) is not explored.
- 2D, Re = 100 (laminar, 2D is physical here).
- Explicit coupling is fine at m* = 10 (added mass ≈ 1.57 in these units,
  well below m*). Air-like m* in the hundreds is even safer.

---

## Amendments

### Amendment 1 — 2026-11-26, before ANY v0.2 run: integrator unit-test tolerance

**Problem found while coding, before running anything.** The Section 5.1
test ("exact solution to relative error < 1e-4 over 10 periods") cannot be
met by any correct implementation. The Newmark average-acceleration scheme
has a known period error of (ω·Δt)²/12. With Δt = one LBM step, at U* = 3 on
D = 20 (ω·Δt = 0.0084) that alone gives a phase error of about 4e-4 rad over
10 periods. At the stiff U* = 0.5 check it is about 1e-2. The tolerance was
set without accounting for this known, expected time-step error.

**Replacement test (same purpose, achievable, still strict):**
- ζ = 0: amplitude must be conserved to relative 1e-6 over 10 periods (this
  scheme conserves energy exactly for an undamped spring).
- ζ = 0: the measured period error must agree with the theoretical value
  (ω·Δt)²/12 to within 10%, and must be < 1e-3 relative for every U* ≥ 3 at
  D = 20.
- ζ = 0.05: the measured logarithmic decrement must match the exact value
  2πζ/√(1−ζ²) within 1%.
Checked at U* = 3 and 9, D = 20.

### Amendment 2 — 2026-11-26 11:38, owner instruction, written BEFORE any sweep result was looked at
Runs v02c_stiff_us0.5, v02c_us3.0 and v02c_us3.5 had finished and been
auto-analysed by the queue, and us4.0 was running, but no result had been
read by me or the owner when this was written.

**Reason (owner):** the lift grid study shows the coarse grid (D = 20) is
the outlier for lift amplitude, so amplitude from the coarse sweep is not
trusted for grading. Frequencies are much less grid-sensitive (St coarse vs
fine gap 0.3%).

**Change 1: lock-in START and END are judged by frequency on the coarse
sweep.** A run is **synchronised (locked in)** when both hold:
- F1: lift and displacement share one dominant frequency: |f_lift − f_y| / f_y < 2%.
- F2: that frequency has left the fixed-body shedding frequency and moved
  towards the natural frequency: |f_y − f_n| < |f_y − f_St0|, where
  f_St0 = St0·U/D with St0 = 0.1713 (fixed circle, same method and grid,
  v012_re100_D20) and f_n = U/(U*·D).
- Near resonance (|f_n − f_St0| / f_St0 < 10%, i.e. about 5.3 < U* < 6.5),
  F2 cannot tell the two apart, so F1 alone is used.
Onset = lowest U* and end = highest U* of the largest contiguous block of
synchronised runs. Graded against the unchanged bands (onset 4.25–5.0, end
7.0–8.5). A synchronised run outside that block is reported as isolated.

**Change 2: amplitude is graded only after a D = 30 confirmation.** Three
D = 30 runs (otherwise identical, 500 t*) at the U* of the coarse-sweep
start, peak amplitude, and end of lock-in. Amplitude statements (peak A*,
the A* ≥ 0.1 branch) are reported from D = 30, with the coarse values
alongside. Peak amplitude stays "unconfirmed / report only" (Section 3).
D = 30 here is the owner's choice for these 3 runs; it does not make D = 30
the power grid (that needs the owner's OK).

**What stays visible:** the original amplitude rule (A* ≥ 0.1, Section 4)
is still computed and reported for every run and for the sweep, labelled
"original rule (Section 4)", next to the frequency rule. Section 5 item 4
(converged-grid confirmation, 5 runs) is replaced by Change 2 for now.

#### Statement on what was seen before Amendment 2 (recorded at the owner's request)
Amendment 2 was committed in da71880 at 2026-11-26 11:38:20 (PST). At that moment **3** sweep runs had finished (queue log: v02c_stiff_us0.5 done 10:49, v02c_us3.0 done 11:08, v02c_us3.5 done 11:27) and v02c_us4.0 was half-way (t* ≈ 240 of 500).
Checked against the full session transcript, what I had seen of the sweep by then:
- **Finished runs (stiff, 3.0, 3.5):** only file names (directory listings, `git status`) and the queue log's start/done lines. No lock-in, frequency or amplitude value from their analysis files (`*_spring.json`, `*_analysis.out`) had been printed or read.
- **Running run v02c_us4.0:** two progress-log lines (t* = 230 and 240), each showing the instantaneous displacement (y/D = −0.039 and +0.005) and Cl. That is a glimpse of the transient at one U*, not an amplitude or frequency result. It is disclosed because it hints at a small motion at U* = 4.0 at that time.
- The only spring-run frequency seen before the amendment came from the ungraded smoke test (`_test_spring`, U* = 5, 60 t*, 07:44, before the sweep).
The rule was requested by the owner (frequency-based), and the thresholds (2% shared frequency, closer-to-f_n test, 10% near-resonance waiver) reuse the 2% value already in Section 4, plus choices made without sweep data.

## Coarse sweep results at 500 t* (recorded 2026-11-26 16:43) — PRELIMINARY
Figures/JSON at 500 t* committed as they stand (they will be overwritten by
the extended runs; git keeps this version).

**Zero-motion check (5.2):** U* = 0.5: St 0.1713 (+0.02% vs fixed), Cd 1.4191
(0.00%), A* = 2e-4 → **PASS** (limit 0.5%).

**Not settled at 500 t*** (Section 4 rule → extend to 800 t*, now running):
m* = 10: U* 4.25, 4.5, 7.75, 8.0, 8.25, 8.5; m* = 20: U* 7.5, 8.0, 8.5.
Energy check FAILs (all in growing/transient runs): m*10 U* 7.75 (0.061),
m*20 U* 7.0 (0.137, marked settled by the 1% block rule but its amplitude
is still creeping up: 0.323 → 0.333 → 0.336), m*20 U* 7.5 (0.113).

**Problem found in the Amendment 2 rule (logged, rule NOT changed):** at
U* = 6.5 (settled, A* = 0.414, f_y/f_n = 0.999) F1 fails: the dominant lift
frequency is 3·f_y (spectral peak at 3f_y is 3.6× the peak at f_y; tested).
Reason (standard): with ζ = 0 the structure obeys m·ÿ + k·y = F, so the
lift's component at the motion frequency equals m(ω_n² − ω²)·y, which
vanishes when f_y ≈ f_n. The fundamental of lift then becomes small and its
3rd harmonic dominates, although the run is fully synchronised. So F1
("same dominant frequency") wrongly rejects synchronised runs where
f_y ≈ f_n. Effect: under the rule as written, the contiguous block is
4.75–6.0 and the end grade is FAIL (6.0, band 7.0–8.5), with 7.0–7.5 left as
"isolated". The original rule stays in force and visible; any fix needs
the owner's OK.

Preliminary grades (500 t*; final after extensions):
| rule | onset | end | grade |
|---|---|---|---|
| Amendment 2 frequency rule, as written | 4.75 (PASS) | 6.0 (FAIL) | FAIL |
| Original amplitude rule (Section 4) | 4.25 (PASS) | 7.75 (PASS) | PASS |
| m* = 20 sensitivity, frequency rule | 5.0 | 7.0 | (report only) |
| m* = 20 sensitivity, amplitude rule | 5.0 | 7.5 | (report only) |
Coarse peak A* = 0.542 at U* = 4.75 (m* = 10), unconfirmed / report only.

## Coarse sweep — after the 800 t* extensions (recorded 2026-11-26 18:20)
Extended runs (m* = 10): U* 4.25 A* 0.108 (now settled, not synchronised by
frequency: f_y/f_n 0.86); 4.5 A* 0.30 (still NOT settled, block amplitudes
0.34/0.27/0.37, beating); 7.75 A* 0.17 (NOT settled, decaying
0.197→0.181→0.174; energy check still FAIL 0.073; now synchronised);
8.0 A* 0.046 (not settled, small); 8.25, 8.5 settled, small.
m* = 20: 7.5 A* 0.21 (not settled, growing slowly, energy FAIL 0.057; now
synchronised); 8.0, 8.5 settled, small. Still unsettled after 800 t*:
reported as "not settled" per Section 4.

Grades (final for the coarse sweep):
| rule | m* = 10 onset | m* = 10 end | grade | m* = 20 (report only) |
|---|---|---|---|---|
| Amendment 2 frequency rule, as written | 4.75 PASS | 6.0 FAIL | **FAIL** | 5.0–7.5 |
| Original amplitude rule (Section 4) | 4.25 PASS | 7.75 PASS | PASS | 5.0–7.5 |
Under the rule as written, 7.0–7.75 are "isolated" synchronised runs,
separated from the main block only by the U* = 6.5 F1 misfire (lift
dominant at exactly 3.000·f_y). Owner decision on the F1 fix pending; no
re-grading under a changed rule has been adopted.

## v0.2 coarse-sweep verdict (owner decision, recorded 2026-11-26 22:17)
Three results, all kept on record:
1. **Amendment 2 frequency rule, as written (pre-registered):** lock-in
   4.75–6.0 → **FAIL** (end below 7.0). Stays on record.
2. **Option A — post hoc, written after seeing results:** F1 relaxed to
   "lift's dominant frequency is a whole-number multiple of f_y within 2%"
   (reason: with ζ = 0 the lift component at f_y vanishes when f_y ≈ f_n,
   so its 3rd harmonic dominates; seen at U* = 6.5). Result: m* = 10
   lock-in **4.75–7.75** (both ends inside the bands); m* = 20: 5.0–7.5.
   Reported for information; it does NOT grade the benchmark.
3. **Original pre-registered amplitude rule (Section 4) — this grades the
   v0.2 validation:** onset 4.25, end 7.75 → **v0.2 coarse benchmark PASS.**
Amplitude statements (peak A*) still wait for the D = 30 confirmation runs
at U* = 4.75, 6.0, 7.75 (Amendment 2, Change 2).

## Settling-time calibration — pre-registered 2026-11-26 (owner-approved), BEFORE any run
**Purpose:** replace the extrapolated settling times in RUNTIME_ESTIMATE.md
with measured ones at higher mass ratio. Not a pass/fail test of the solver.

**Runs (6), circle, v0.1.2, Re 100, D = 20, ζ = 0, start from rest (as the sweep):**
`v02cal_m50_us{5.0,6.0,7.0}` with m* = 50, 1 500 t*;
`v02cal_m100_us{5.0,6.0,7.0}` with m* = 100, 3 000 t*.
(U* chosen to match points already measured at m* = 10 (all three) and
m* = 20 (5.0 and 7.0); run lengths = 1.5× the linear-scaling prediction for
U* = 7.0 plus the 200 t* window.)

**What is measured (defined now):**
1. **Settling time t_s:** split the run into blocks of 5 oscillation periods
   (period from the last-200-t* FFT). A_final = amplitude of the last block.
   t_s = start time of the first block after which every block is within
   2% of A_final. If the Section 4 settling rule (last two 10-period blocks
   within 1%) fails at the end of the run, t_s is reported as "> run length".
2. **Growth rate σ:** fit ln(block amplitude) vs t over the blocks where the
   amplitude is between 10% and 50% of A_final (exponential-growth phase);
   σ in 1/t*. Reported if at least 3 blocks qualify.
3. Also reported with the Section 4 rules: A*, f_y/f_n, lock-in by the
   original amplitude rule, energy check.
4. **Scaling:** for each U*, fit t_s = C·m*^b using m* = 10, 20 (where
   available), 50, 100. **Prediction (stated now):** b ≈ 1 (linear in m*).
   "Linear scaling supported" if 0.7 ≤ b ≤ 1.3 at every U* where t_s is
   measured at ≥ 3 mass ratios; otherwise report the measured b and use it
   instead in RUNTIME_ESTIMATE.md. Also σ·m* should be roughly constant
   (reported, not graded).
**Known risk (stated now):** at high m* the lock-in range narrows towards
U* ≈ 1/St ≈ 5.8, so U* = 5.0 and 7.0 may fall outside lock-in at m* = 100
(small amplitude, possibly beating). That is a result, not a failure; t_s
is then measured for whatever state is reached, or reported as not settled.
**When:** after the overnight jobs (or in a free slot), 2 jobs max.

## D = 30 amplitude confirmation (Amendment 2, Change 2) — results 2026-11-27 05:10
| U* | D20 A* | D30 A* | diff | D30 f_y/f_n | D30 settled | energy |
|---|---|---|---|---|---|---|
| 4.75 (coarse start + peak) | 0.542 | **0.545** | +0.6% | 0.955 | yes | PASS |
| 6.0 (middle) | 0.468 | **0.474** | +1.3% | 0.990 | yes | PASS |
| 7.75 (end) | 0.172 | 0.182 | +6% | 1.006 | **no** (blocks 0.168/0.231/0.222) | FAIL (0.052) |
Peak amplitude A* ≈ 0.54–0.55 at U* = 4.75 is confirmed on D30 (still
"unconfirmed" against the literature, as Section 3 says). U* = 7.75 is not
settled at 500 t*; per Section 4 it is extended to 800 t* when a slot frees.

**U* = 7.75 after the 800 t* extension (2026-11-27 08:03):** A* 0.181
(D20 at 800 t*: 0.172, +5%), f_y/f_n 1.009, synchronised (F1, F2), energy
check PASS (0.019). Still **NOT settled**: last block amplitudes
0.188 / 0.184 / 0.181, slowly decaying (spread 3.7%, rule 2%). Reported as
"not settled" per Section 4; no further extension. The lock-in end is at
U* ≈ 7.75 on both grids, with a small, slowly decaying amplitude there.

### Settling-time calibration — RESULT (graded 2026-11-27 11:10, rules unchanged)
Script: src/report_settling_cal.py → figures/settling_calibration.{json,png}.
t_s = settling time (t*), defined as pre-registered.

| U* | m* 10 | m* 20 | m* 50 | m* 100 | fitted b (t_s ∝ m*^b) |
|---|---|---|---|---|---|
| 5.0 | 52 (A* 0.532) | 102 (0.536) | 1454 (**A* 0.125**) | > 3000, not settled (A* 0.062) | 2.12 (3 points) |
| 6.0 | 61 (0.468) | — | 301 (0.472) | 571 (0.473) | **0.98** |
| 7.0 | 139 (0.341) | 384 (0.328) | 1188 (0.332) | 2658 (0.328) | **1.27** |

**Verdict under the pre-registered rule: "linear scaling supported" FAILS.**
The rule needs 0.7 ≤ b ≤ 1.3 at EVERY U* with ≥ 3 measured points; U* 5.0
gives b = 2.12. As the rule says, the measured b is reported and used:
- b ≈ 1.0 at U* 6.0;
- b ≈ 1.3 at U* 7.0;
- U* 5.0 is not a clean scaling: at m* ≥ 50 the body falls OUT of
  lock-in (A* drops from 0.53 to 0.12 and 0.06). This is the "known risk"
  stated in the pre-registration, so the U* 5 fit compares different
  states.

σ·m* (growth rate × mass ratio) at U* 7.0: 0.13, 0.14, 0.18 for m* 20, 50,
100. Roughly constant, rising slowly (reported, not graded).

**Energy check:** FAIL at U* 7.0 for m* 20, 50, 100 (and m* 100 at U* 5.0),
although amplitude passes the settling rule. Some energy imbalance remains
at the end of these runs, so their amplitudes are flagged as possibly
still drifting slowly.

**Observation for the method (not graded):** where the body stays locked in
(U* 6.0 and 7.0), the amplitude is the SAME from m* 10 to m* 100 (U* 6:
0.468 / 0.472 / 0.473; U* 7: 0.341 / 0.328 / 0.332 / 0.328, within 4%).
This is what the energy-map argument predicts for ζ = 0 at f* ≈ 1/U*: the
response depends on the flow, not on the mass ratio. The lock-in range,
however, narrows at high m* (U* 5.0 drops out).
