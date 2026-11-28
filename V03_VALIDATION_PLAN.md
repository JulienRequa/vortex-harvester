# v0.3 validation plan: prescribed-motion (energy-map) method, circle

Pre-registered 2026-11-27, before any forced run except a 10 t* smoke test
(`_test_forced_smoke`, D20, A* 0.3, U* 5) that only checked the code runs
and the motion starts smoothly. Its forces were not analysed.

The owner adopted prescribed motion as the main-study method on 2026-11-27
(PRESCRIBED_MOTION_DRAFT.md has the equations). **Circle only** until the
square passes the Sohankar benchmark (hard gate, VALIDATION_PLAN.md).

## 1. Setup
Method v0.1.2 (TRT, interpolated bounce-back, open top/bottom with absorbing
layers, 40D × 20D, body 10D from the inlet), Re 100, circle, **D = 20**
(the same grid as the m* = 10 free-vibration sweep it is compared with:
this tests the METHOD, not the grid). Forced mode in `run_fixed.py`:
y* = A* r(t) sin(2π f* t*), with r ramping 0 → 1 over 3 cycles. 250 t* per run.
Analysis: `analyze_forced.py`, over the last 20 whole cycles:
- Cl_v = lift part in step with velocity (it does work);
- Cl_y = lift part in step with displacement.

**Settled** = over the last two 5-cycle blocks, Cl_v and Cl_y each change
by less than max(1% of their value, 0.002). A run that has not settled at
250 t* is extended once to 400 t*. If it has still not settled, it is graded
with what it has and flagged "not settled".

The predicted free-vibration frequency comes from Cl_y. With the spring
equation of the draft (m* = 2m/(ρD²)) it is
f_pred = (1/U*) √(1 − Cl_y U*² / (4π² m* A*)), with m* = 10.

Free-vibration targets: the coarse sweep at m* = 10, ζ = 0, D20, all settled
with the energy check PASS (from figures/v02c_us*_spring.json):

| U* | free A* | free f* = (f_y/f_n)/U* |
|---|---|---|
| 5.0 | 0.5324 | 0.19306 |
| 6.0 | 0.4675 | 0.16510 |
| 7.0 | 0.3413 | 0.14376 |
| 7.5 | 0.2319 | 0.13469 |

## 2. Tests and pass criteria

**T1 zero-motion test** (1 run, `fm20_A0.01_U8`): A* = 0.01, forcing U* = 8
(f* = 0.125, away from the natural shedding frequency 0.171).
- PASS if the dominant lift frequency is within 0.5% of the fixed-body St
  (v012_re100_D20: 0.17131), AND mean Cd is within 0.5% of 1.4190.

**T2 replay test** (3 runs, `fm20_rep_U{5.0,6.0,7.0}`): force exactly the free
run's A* and f* (table above). With ζ = 0, the free body takes no energy
from the flow over a cycle, so Cl_v should be about 0.
- PASS (each U*) if |Cl_v| ≤ 0.10·√(Cl_v² + Cl_y²) (the lift at the forcing
  frequency is within about 6° of in step with the displacement), AND
  f_pred from Cl_y is within 2% of the forcing f*.

**T3 map self-consistency** (28 runs, `fm20_U{U}_A{A}`): at U* = 5, 6, 7, 7.5,
force at the free run's f* and A* = 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7.
- **Predicted amplitude A0** = the smallest amplitude where Cl_v changes
  from positive to negative (linear interpolation between neighbouring
  amplitudes). Reason: a body starting from rest grows while the flow puts
  energy in (Cl_v > 0) and stops growing where that first turns negative.
  If Cl_v < 0 already at A* = 0.1, the prediction is "no oscillation
  above 0.1".
- PASS (each U*) if |A0 − free A*| ≤ max(10% of free A*, 0.03), AND f_pred
  at A0 (Cl_y interpolated the same way) is within 2% of the forcing f*.
- Any further sign changes (other branches) are reported, not graded.

**Overall PASS** = T1, all three T2 runs and all four T3 flow speeds pass.
FAIL → STOP. I report what failed and give options. The method, criteria
and analysis are not changed without the owner's OK. If a criterion turns out
to be wrong, I log why and keep the original visible, as with every earlier
plan.

**Not part of this plan (later, separately pre-registered):** the
comparison with Menon & Mittal 2021 Fig. 6(a), D40 maps, Re 200, and the
free-vibration confirmation runs at m* = 50–100.

## 3. Cost and order
32 runs × 250 t* at D20 ≈ 3 min each with the whole machine. That is about
1.5–2 h of machine time, run as `queues/v03_validation.txt` (T1, T2, then T3)
with at most 2 jobs at once under caffeinate.

## Interim results (2026-11-27 11:20; full grading when all 32 runs are in)
**T1 zero-motion test (fm20_A0.01_U8): FAIL as written; flaw logged.**
- Mean Cd 1.4192 vs 1.4190 (+0.01%, pass).
- Dominant lift frequency as coded in analyze_forced.py: 0.16875 vs St
  0.17131 (−1.5%, fail).
- **Flaw (found after seeing the result):** analyze_forced.py takes the
  plain FFT peak over the 160 t* analysis window, so frequencies come in
  steps of 1/160 = 0.00625 (3.6% of St). The two bins nearest 0.1713 are
  0.16875 and 0.175, so the 0.5% test could not pass as coded unless St
  happened to fall on a bin. The tolerance was written assuming the
  project's usual refined estimator.
- **Post hoc (not pre-registered), reported next to the result as written:**
  with that refined estimator (analyze_spring.fft_peak: Hann window, 8×
  zero padding, parabolic peak), the same signal gives 0.17130 (−0.005%).
- The original FAIL stays on record; whether to accept the post hoc value
  is the owner's call. The estimator in analyze_forced.py is NOT changed.
- T1 is also "not settled" (Cl_v and Cl_y at the forcing frequency vary
  between 5-cycle blocks). At A* = 0.01 the lift at the forcing frequency is
  tiny, and the much larger shedding at 0.171 leaks into it. Per Section 1
  it is extended once to 400 t* when a slot frees.

**T2 replay (so far, U* 5.0 and 6.0): both pass.**
- U* 5.0: |Cl_v|/|Cl_1| = 0.008 (limit 0.10); f_pred/f* − 1 = −0.01%
  (limit 2%).
- U* 6.0: |Cl_v|/|Cl_1| = 0.009; f_pred/f* − 1 = 0.00%.

## Amendment 1 — refined frequency estimator (owner decision; written 2026-11-27 11:34, before any further result)
**Decision (owner):**
- T1 FAIL as written stays on record.
- The refined-estimator result (0.17130, −0.005% vs St) is reported next
  to it, labelled "post hoc".
- **Effective now, every frequency-based test uses the refined estimator**
  (analyze_spring.fft_peak: Hann window, 8× zero padding, parabolic peak
  refinement). That is the estimator the rest of the project already uses.

**Code:** analyze_forced.py now writes:
- f_lift_dominant = refined estimate, used for grading;
- f_lift_dominant_plainFFT = the old value, kept for the record.
No other analysis quantity changes.

**Which tests this affects in this plan:** only T1 (its dominant lift
frequency). T2 and T3 predict frequency from Cl_y, not from an FFT, so
they are unaffected.

**What had been seen when this was written** (stated for the record):
- the T1 result;
- T2 at U* 5.0 and 6.0.
The T2 U* 7.0 run and 7 T3 runs had also finished (8 graded output files in
all), but I had not opened their results. None of them uses the frequency
estimator.

**T1 regrading under this amendment** happens on its pre-registered
extension to 400 t*, reported alongside the original FAIL.

**T1 after the pre-registered extension to 400 t* (graded 2026-11-27 12:10, under Amendment 1):**
- Refined dominant lift frequency 0.17130 (−0.005% vs St0).
- Mean Cd 1.4192 (+0.01%).
- → **PASS under Amendment 1.** Reported next to the original **FAIL as
  written** (plain FFT 0.16875, −1.5%), which stays on record.
- Still "not settled". This is expected: per RULE_AUDIT.md finding 2, the
  forced-run settling test cannot pass when the wake is not locked to the
  forcing, as at A* = 0.01.

## RESULT (graded 2026-11-27 13:20 with src/report_v03.py, committed before T3 was opened; rules unchanged): **FAIL → STOP**
All 32 runs completed. Seven unsettled T3 points were extended once to 400
t*, as Section 1 requires: U* 5.0 A* 0.1–0.4, U* 7.0 A* 0.1, U* 7.5 A* 0.1
and 0.2. Figures: figures/v03_report.json, figures/v03_maps.png.

| test | result | details |
|---|---|---|
| T1 zero motion | PASS (Amendment 1) / FAIL as written | f −0.005%, Cd +0.01%; still "not settled" (RULE_AUDIT finding 2) |
| T2 replay U* 5.0 | PASS | \|Cl_v\|/\|Cl_1\| 0.008, f_pred −0.01% |
| T2 replay U* 6.0 | PASS | 0.009, 0.00% |
| T2 replay U* 7.0 | PASS | 0.003, +0.004% |
| T3 U* 6.0 | PASS | A0 0.465 vs free 0.468 (−0.002); f_pred +0.02% |
| T3 U* 7.0 | PASS | A0 0.333 vs 0.341 (−0.008); f_pred +0.05% |
| T3 U* 7.5 | PASS | A0 0.219 vs 0.232 (−0.013, limit 0.03); f_pred +0.02% |
| T3 U* 5.0 | **FAIL** | Cl_v < 0 at every amplitude (−0.013 … −0.60) → prediction "no oscillation above 0.1"; free A* 0.532 |

**Overall: FAIL** (T3 at U* 5.0). Per Section 2: STOP and give the owner
options. The method, criteria and analysis are unchanged.

Extensions moved the unlocked low-amplitude points, as RULE_AUDIT finding
2 predicts: U* 7.0 A* 0.1 Cl_v went 0.085 → 0.050. No verdict changed.

### Diagnosis — POST HOC, not part of the grading
At U* 5.0 (f* = 0.193, above the fixed-body shedding frequency 0.171) the
forced flow shows **two different wake states**:

| state | where | Cl_y | mean Cd | Cl_v |
|---|---|---|---|---|
| low-drag | A* 0.1–0.5 | 0.6 → 2.26 (rising) | 1.64–1.78 | all negative |
| high-drag | A* 0.6, 0.7, and the T2 replay at A* 0.532 | 0.50–0.58 | 2.24–2.44 | +0.005 at 0.532, then negative |

The free m* = 10 run has Cd 2.236, the same as the replay (2.236). So
the free body sits on the high-drag state, where Cl_v crosses zero at
about A* 0.53–0.54 (between the replay and A* 0.6). The pre-registered
rule ("first + to − crossing starting from small amplitude", at the final
frequency) only follows the low-drag state, which never gives energy to
the body at this frequency.

**Hypothesis (untested):** the m* = 10 body reaches the high-drag state
because its frequency changes during the build-up. A body at air-like m*
cannot shift its frequency (f* ≈ 1/U*), and the settling calibration
found that at U* 5 the body does NOT lock in at m* 50 (A* 0.125) or 100
(A* 0.06). That is the map's prediction for a body starting from rest.
If this holds, the method is right in the regime the study needs and
fails only where frequency shift matters (low m*). Testing it needs a
new, pre-registered check.

## Amendment 2 — test of the air-like-m* hypothesis (owner decision; pre-registered 2026-11-27, committed 16:33:37 (38bbe81) before the first run started at 16:33:41; the hand-written "16:35" first put here was wrong)
**Owner decision:** option (b), plus the two-state flag from (a), added to
STUDY_PLAN.md. **The v0.3 FAIL above stays on record.** The hypothesis
in the diagnosis stays **untested** until this test is graded.

**Hypothesis being tested:** a body at air-like m* stays close to
f* = 1/U*, so a map forced at f* = 1/U* and read with the same rule as T3
(the first + to − crossing of Cl_v, starting from small amplitude)
predicts its free response from rest.

### What the free targets actually are (read before writing this; no map run seen)
The owner's instruction said: "At U* 5 the map should predict no
sustained oscillation (as the m* 50/100 free runs showed)." The recorded
calibration runs (figures/v02cal_*_spring.json) say something slightly
different, and the criteria below follow the records:
- **m* 50, U* 5** settled at a SMALL sustained amplitude (A* 0.125),
  energy check PASS.
- **m* 100, U* 5** was still growing at 3000 t* (block amplitudes 0.066 →
  0.069 → 0.073), not settled, energy check FAIL.

So the expected result at U* 5 is a **small-amplitude response
(A0 ≈ 0.1)**, not zero, with no lock-in near A* 0.5 the way m* 10 locked
in. The owner's wording is kept here so the change is visible.

Second fact, also from the records: at U* 5 the free bodies' frequency is
**not** exactly 1/U*. f_y/f_n is 0.9625 at m* 50 (−3.75%) and 0.981 at
m* 100 (−1.9%). At U* 6 and 7 it is 0.998–1.001. The hypothesis's "cannot
shift frequency" is therefore already only approximately true at U* 5; the
frequency criterion below tests whether the map's Cl_y explains that
shift.

| U* | m* | free A* (mean of peaks) | free f_y/f_n | status |
|---|---|---|---|---|
| 5.0 | 50 | 0.1248 | 0.9625 | settled, energy PASS |
| 5.0 | 100 | 0.0618 (last block 0.0726, rising) | 0.9807 | NOT settled, energy FAIL |
| 6.0 | 50 | 0.4721 | 0.9979 | settled, energy PASS |
| 6.0 | 100 | 0.4727 | 0.9989 | settled, energy PASS |
| 7.0 | 50 | 0.3323 | 1.0014 | settled (amplitude rule), energy FAIL |
| 7.0 | 100 | 0.3282 | 1.0007 | settled (amplitude rule), energy FAIL |

### Runs (21): `fa20_U{5.0,6.0,7.0}_A{0.05,0.1,0.2,0.3,0.4,0.5,0.6}`
Same setup as Section 1 (circle, Re 100, D20, 250 t*, 3-cycle ramp, analysis
and settling as coded in analyze_forced.py with Amendment 1). The forcing
frequency is **f* = 1/U* exactly** (`--forced-Ustar` = U*). Unsettled runs
are extended once to 400 t*, then graded with a flag. As RULE_AUDIT.md
finding 2 says, "not settled" is expected at unlocked low-amplitude points
and Cl_v there is accurate to about ±0.005. That is stated now, not used
later to excuse a result.

### Grading (one map per U*; a map does not depend on m*)
A0 = the smallest amplitude where Cl_v goes from + to − (linear
interpolation), exactly as in T3. If Cl_v ≤ 0 already at A* 0.05, the
prediction is "no oscillation above 0.05". Cl_y at A0 is interpolated the
same way. f_pred(A0) uses the formula in Section 1 with the target's own
m* (50 or 100). Tolerance tol(A) = max(0.10 A, 0.03), as in T3.

How each kind of free target is handled:
- **Settled, energy PASS** (U* 5 m* 50; U* 6 m* 50 and 100):
  - amplitude: |A0 − free A*| ≤ tol(free A*);
  - frequency: f_pred(A0) within 2% of the free run's measured f_y.
- **Energy FAIL but settled by the amplitude rule** (U* 7 m* 50 and 100):
  - graded exactly like settled targets, with the flag "target still
    drifting";
  - reason: the last 10-period blocks change by < 0.5% each (0.331 →
    0.332 → 0.333; 0.326 → 0.328 → 0.329), far below the 0.033
    tolerance;
  - the comparison with A_star_max is reported, not graded.
- **Not settled, still growing** (U* 5 m* 100):
  - amplitude: graded as a lower bound only. PASS if A0 ≥ last-block
    amplitude − tol, i.e. A0 ≥ 0.0726 − 0.03 = 0.0426. Reason: the body is
    still growing, so the map must at least predict growth to where it
    already is. Its end point is unknown;
  - frequency: reported, not graded (the amplitude it would settle at
    is unknown).

**PASS at a U*** = every graded criterion for both m* passes.
**Overall PASS** = U* 5, 6 and 7 all pass. This is what "the map predicts
the m* 50/100 free responses at all three U*" means here.

**FAIL → STOP**, report, give options; nothing is changed without the
owner's OK. If PASS, the hypothesis is called "supported at D20, Re 100,
U* 5–7, m* 50–100", nothing wider.

**Reported, not graded:**
- mean Cd and Cl_y at every point;
- any further sign changes of Cl_v;
- any pair of neighbours that the STUDY_PLAN two-state flag would mark;
- f_pred against the forcing f* = 1/U*.

**Owner, 2026-11-27 (while the runs were going, before any result was
seen):** both deviations from the owner's wording are accepted: the
small-amplitude expectation at U* 5, and the frequency check against the
free run's own f_y. Reason given: they rest on recorded data and were
written before running.

Grader: `src/report_v03b.py`, committed before the first run.
Queue: `queues/v03b_airlike.txt`. Cost: 21 × 250 t* at D20, about 1 h with
2 jobs.

### Amendment 2 status at pause (2026-11-27 18:55, owner paused the project)
- Not finished, so **not graded**. No result was opened, apart from each
  finished run's "settled" flag, which decides the pre-registered
  extensions.
- 16/21 runs done. fa20_U7.0_A0.2 and A0.3 were stopped at their step-10 000
  checkpoint and resume automatically. U7 A0.4–0.6 not started.
- To extend (pre-registered): U5 A0.05, 0.1, 0.2, 0.4, 0.5 and U7 A0.1.
- Rules and grader unchanged. Restart: RESUME.md §6.
