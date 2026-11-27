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
