# Rule audit (2026-11-27, owner request; before STUDY_PLAN is locked)

**What was done:** for every pass/fail test in VALIDATION_PLAN.md,
V02_VALIDATION_PLAN.md and V03_VALIDATION_PLAN.md, the analysis code **as
written** was fed synthetic signals with known answers:
- clear pass and clear fail;
- just inside and just outside the limit;
- exactly at the limit, where meaningful.
Script: `src/rule_audit.py`. It copies src/ unchanged into a scratch tree,
so no real run, figure or past verdict is touched. Output:
`figures/rule_audit.json`. **No past verdict was changed.**

**Result: 84 of 92 cases return the verdict the plan's wording implies.** The
8 that don't are findings 1–6 below. Two earlier mismatches were mistakes
in my synthetic cases, not in the code, and were corrected:
- the saturation rule compares window *halves*, so a 4% growth over the
  window is only a 2% halves difference;
- an energy case is now also tested at 0.030.

## Tests that CANNOT pass by design
1. **v0.3 T1 frequency as originally coded (plain FFT).** The bin spacing
   (1/160 t*⁻¹ = 3.6% of St) is wider than the 0.5% tolerance, so an exact
   signal (St 0.17131) reads 0.16875 and fails. Already found; fixed going
   forward by V03 Amendment 1 (refined estimator). The audit confirms the
   refined estimator passes at +0.45% and fails at +0.55%.
2. **Settling test for forced runs (analyze_forced.py) whenever the wake is
   NOT locked to the forcing.**
   - A perfectly stationary signal with an unlocked shedding component
     (0.1713 vs forcing 0.125 or 0.135) is reported "not settled".
   - The 5-cycle blocks are too short to separate the two frequencies, so
     Cl_v and Cl_y jump between blocks (e.g. 0.016 vs 0.086 for a true
     0.05).
   - Affected: T1 (A* 0.01, flagged "not settled" for this reason) and any
     T3/map point outside lock-in.
   - The plan's fallback (extend once to 400 t*, then grade with a flag)
     means no verdict is blocked. But the "not settled" flag is meaningless
     at such points, and each extension costs 150 t*.
   - Related accuracy limit: over the 20-cycle analysis window, Cl_v at
     such a point is still off by about 0.004 (true 0.05 → 0.0544), i.e.
     about ±0.005 on Cl_v.
   - Earlier can't-pass rules, for completeness: the V02 integrator test's
     original 1e-4 tolerance (fixed by V02 Amendment 1), and the proposed
     zero-leak rule for the crescent (CRESCENT_SPEC.md §6; never adopted).

## Other findings (the tests can pass; behaviour differs from the wording or is fragile)
3. **report_square_followup.py crashes** (ZeroDivisionError) if mean Cl(2°)
   = mean Cl(0°) exactly: `slope_ratio = s2 / s1` is unguarded, so no
   verdict is produced. report_v011.py handles the same case correctly.
   No real run triggered it.
4. **Exactly-at-the-limit cases are inconsistent between scripts.**
   - analyze.py's target bands are inclusive (≤).
   - The square benchmark, shift diagnostic, D30 test, grid checks and the
     2% grid-study rule use strict "<".
   - The plans say "within X%" without saying which.
   - At an exact limit the verdict is decided by round-off: an exact
     St = 0.155 is estimated as 0.1549999 and FAILS an inclusive band.
   - No recorded verdict lies near enough to its limit for this to matter.
     The closest is square rms +25.2% vs 25% (0.2 percentage points away).
5. **Energy check (ζ = 0) precision about ±0.005 near its 0.02 limit.**
   - The 200 t* window is not a whole number of cycles. That alone shifts
     the measured ratio (true 0.019 → 0.0154; 0.021 → 0.0174; 0.030 →
     0.0264).
   - Clear cases are right. Within about ±0.005 of 0.02 the verdict
     depends on window phase.
   - Real runs in that band: v02d30_us7.75 (0.0192, PASS: not robust) and
     v02c_us4.5 (0.0137, PASS). Both are report-only for the v0.2 verdict.
6. **"A* ≥ 0.1 throughout the last 200 t*" (unsettled runs, V02 Section 4)
   is coded with 10-period block amplitudes.** A dip below 0.1 shorter
   than a block is not seen (synthetic dip to 0.05 for 10 t* → still
   "locked").
   - Real unsettled runs counted as locked: v02c_us4.5 (beating),
     v02c_us7.75, v02m20_us7.5, v02d30_us7.75.
   - Effect on the recorded v0.2 verdict (original amplitude rule,
     onset 4.25 / end 7.75): if 4.5 and 7.75 did NOT count, the contiguous
     block around the peak would run from 4.75 to 7.5. Both still lie in
     their bands (4.25–5.0, 7.0–8.5), so the PASS does not depend on this.
     Reported, not regraded.

## Tests graded by hand (no committed script)
- D60 square test, Sohankar-domain test, zero-motion (stiff) check,
  D30-adoption parts a/b (the script reports the number; the 2% comparison
  is in the plan), D30 amplitude confirmation.
- The audit re-derived the D60 and Sohankar-domain verdicts from the
  recorded numbers with the committed tolerance logic: both FAIL, matching
  the records.
- **Recommendation:** commit a small grader for each before STUDY_PLAN
  rules are written, so that every future verdict comes from code the audit
  can test.

## Everything else checked and correct
- v0.1 St/Cd bands, secondary Cl, saturation rule, grid check.
- v0.1.1 S1–S3 (incl. ratios 0.49/0.51/1.99/2.01).
- v0.1.2 decision logic.
- Square benchmark ±limits, shift diagnostic, D30 part c.
- Lift grid-study 2% rule (1.9% / 2.1%) and Richardson reliability
  (p in or out of 0.5–4, oscillatory).
- v0.2 settling (0.9% / 1.1% per block), lock-in amplitude (0.0995 /
  0.1005), F1 (1.9% / 2.1%), F2, near-resonance waiver, Option A
  (3rd harmonic).
- Sweep onset/end for all three rules, including bands hit exactly at
  4.25 and 8.5.
- Settling-calibration b rule (b = 1 → supported; b = 2 → not).
- Forced-run Cl_v / Cl_y recovery; v0.3 T1 (refined), T2 (phase
  0.099 / 0.101, frequency ±1.9 / 2.1%), T3 (A0 at 0 / ±0.9 / ±1.1
  tolerance; no crossing).
- The integrator self-test.

## Suggested fixes — APPROVED by the owner 2026-11-27, for future tests only
Past verdicts are unchanged. Every test graded before the fixes were
committed keeps the code it was pre-registered with: v0.3 and its
Amendment 2 (test (b)) included. Graders for the hand-graded tests are to
be added (see below). Implementation is recorded at the end of this file.
Original list:
- (2) Forced runs: judge settling on longer blocks (e.g. 10 cycles) or on
  a quantity insensitive to unlocked shedding, and report the spectral
  content at the shedding frequency so unlocked points are labelled as
  such.
- (3) Guard s1 = 0 (verdict FAIL, as in report_v011.py).
- (4) Pick one convention ("within" = inclusive) and state it in the plans.
- (5) Trim analysis windows to whole cycles for phase-sensitive measures.
- (6) Check "throughout" with per-cycle amplitudes rather than 10-period
  blocks.
