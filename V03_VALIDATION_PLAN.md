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
