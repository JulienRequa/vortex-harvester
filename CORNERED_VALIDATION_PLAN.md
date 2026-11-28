# Cornered-shape validation plan (pre-registered 2026-11-27, BEFORE any run below)

> **STATUS 2026-11-27 (project paused by the owner until about late
> January): every run in this plan is "pending, approved". None started.**
> - Crescent grid check (§2): pending, approved.
> - Square D80 check (§3): pending, approved.
> - D-section benchmark (§1): pending, approved in principle; blocked
>   (no citable value, shape not coded, orientation undecided).
> Restart steps: RESUME.md.

## 0. Owner decisions this plan follows (2026-11-27)
- **Square: option (a).** The Sohankar FAIL stays on record (VALIDATION_PLAN.md).
  - The square is accepted with a **±30% uncertainty on lift and power**.
  - Reasoning (SQUARE_OPTIONS.md §1, post hoc reference spread):
    - published values disagree by 11–22% among themselves;
    - our mean Cd is inside the published range;
    - our St is 2–6% above every published value;
    - our rms lift is above the directly measured values.
- **Ranking rule for the paper:** no claim that one shape beats another
  unless their power difference exceeds the combined error bars.
  - Our reading of "combined": the two bars do not overlap,
    |P1 − P2| > e1 + e2.
  - e = that shape's stated uncertainty × its power:
    - ±30% for the square;
    - for other shapes, whatever their own validation gives.
- **Gate:** lifted for **validation runs** on cornered shapes only. Main-study
  runs on any cornered shape stay closed until the owner opens them.
- **Crescent:**
  - y_c ∈ [−0.5, 0.5] with the corrected symmetric camber
    β(1 − 4y_c²), labelled "typo per the printed range";
  - hollow side upstream, labelled "orientation inferred";
  - the leak rule is replaced by the flow rule in §2.
- Rule-audit fixes apply to the tests below (RULE_AUDIT.md). In particular
  **"within X%" is inclusive (≤)**.

## 1. D-section fixed-body benchmark: NOT pre-registered yet (no citable reference value)
The owner asked for a fixed-body Re 100 benchmark against a published value
**if one can be read and cited**, otherwise to be told. Searched 2026-11-27:
- **Chen, Alam, Li & Ji (2023)**, J. Fluid Mech. 971, A5 (open access).
  - Read in full (local text extraction).
  - Defines α = 0° as flat face downstream ("reversed D") and α = 180° as
    flat face upstream ("D-section").
  - Re is based on an effective diameter De = 0.5(1 + |cos α|)D.
  - The stationary-prism St is shown only as a dashed line in its figures.
    **No stationary St, Cd or Cl value is given in the text or tables.**
- **Chen, Ji, Alam et al. (2022)**, J. Fluid Mech. 941, A52
  (doi:10.1017/jfm.2022.314). Its validation is the source the 2023 paper
  cites, but it is **not open access**; only the abstract was readable.
- **Gupta, Lo, Zhao, Thompson & Hourigan (2025)**, J. Fluid Mech. 1007, A6
  (open access). Read in full; no stationary values. Its Re 100 results
  are all for vibrating bodies.
- **Sharma, Garg & Bhardwaj (2022)**, J. Fluids Struct. 109, 103501. Not open
  access; abstract only.
- **Zhao, Hourigan & Thompson (2018)**, J. Fluid Mech. 851. Experiments at
  Re ≈ 1000–9000; not a Re 100 fixed-body source.

**So no D-section run is queued.** The shape is also not yet coded, and its
orientation has not been decided (flat face upstream or downstream). Both
are for the owner.

## 2. Crescent grid rule (replaces the unattainable leak rule)
**Runs (3):** `crF_re100_D{40,60,80}_a0`.
- Fixed OpUM_P crescent at 0°, Re 100 (Re and all coefficients based on
  D = tip-to-tip height).
- Method v0.1.2 in our domain (40D × 20D, open top/bottom, absorbing
  layers, body 10D from the inlet), 350 t*, unshifted.
- Same start-up perturbation and same `analyze.py` window as the square
  and circle fixed runs.
- Measured: St (refined lift-frequency estimator), mean Cd, rms Cl.

**Rule (owner's wording):**
- **Crescent grid = the smallest grid whose St, mean Cd and rms Cl are all
  within 5% (inclusive) of the next finer grid.**
  - D40 qualifies if all three are within 5% of D60.
  - Otherwise D60 qualifies if all three are within 5% of D80.
  - Otherwise **no grid qualifies**: STOP and tell the owner.
- D80 cannot qualify, because it has no finer grid.
- Relative difference = |X_coarse / X_fine − 1|.

**Special cases, stated now:**
- **No shedding at some grid** (rms Cl below 1e-3): that grid fails the
  rule. No estimator is changed.
- **Not completed** (blow-up, NaN, or an unusable time series): reported.
  It counts as "does not qualify" for that grid and for the comparison
  that needs it. Nothing is changed and rerun without the owner's OK.
- **Unsettled run** (analyze.py's saturation rule): graded with what it
  has and flagged. It is not extended without the owner's OK.

**Reported, not graded:**
- mean Cl, which should be ≈ 0 because the shape is symmetric;
- the D40 → D60 → D80 trend;
- Terrington et al.'s own values, if the paper states a fixed-body
  value (only quoted if readable).

**Cost** (10 000·D³ cell updates per t*, 120 MLUPS):
- D40: 0.5 h;
- D60: 1.8 h;
- D80: 4.2 h.
About 6.5 h of machine time in all.

Grader: `src/report_crescent_grid.py`, committed before the first run.

## 3. Square D80 check: it can only UPDATE the uncertainty
**Runs (2):** `sqT_re200_D80_a0` and `sqT_re200_D80_a0_sh` (`--xshift 0.5`).
- Same setup as the D60 pair: Re 200, 0°, our domain, 350 t*.
- About 8.4 h in all.
- To run this weekend, after the crescent runs.

**What it can change (only this):** the square's lift and power
uncertainty U.
- r_0, r_sh = rms Cl of the two placements at D80; m = their mean.
- Placement spread: u_place = |r_sh − r_0| / m. For comparison: D20 34%,
  D40 16%, D60 8.6%.
- Reference gap: u_ref = |m / 0.377 − 1|, where 0.377 is the Sohankar
  finest-grid Re 200 value (VALIDATION_PLAN.md Section A).
- **U_new = max(30%, u_ref + u_place / 2), rounded UP to the next whole 5%.**
  - U can rise; it never falls below 30%.
  - Lowering it after seeing a result would be tuning.
- For comparison, the D60 pair gives 16.9% + 4.3% ≈ 21%, so 30% stands
  unless D80 moves away.

**What it cannot change:** the method, grid choice, tolerances, the
Sohankar FAIL, or the gate. Nothing is tuned to it.

**Reported, not graded:**
- whether the placement effect keeps roughly halving: u_place(D80) ≤
  0.6 × 8.6% is "consistent with ordinary grid convergence";
- the St and Cd changes from D60 to D80.

Grader: `src/report_square_d80.py`, committed before the first run.

## 4. Order and limits
At most 2 jobs at once, under caffeinate. Order, as two job streams after the v0.3
Amendment 2 runs finish:
- `queues/cornered_crescent_a.txt`: crescent D40, then crescent D80;
- `queues/cornered_crescent_b.txt`: crescent D60, then square D80
  unshifted;
- `queues/cornered_square_d80.txt` (square D80 shifted): started in
  whichever stream frees first.

Reports to the owner:
- after test (b);
- after the crescent check (with the D-section status above);
- the square D80 result when it is in.
