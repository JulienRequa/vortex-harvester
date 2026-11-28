# Paper notes — ONE combined paper (simulation + box-fan experiment)

**Project decision (2026-11-25):** this project produces a single paper that
combines the simulations and the box-fan wind-tunnel experiment.
**Target: full draft by the end of winter break.**

Only paper-worthy findings go here, each with the run name and figure file it
comes from. The full record (including failures and dead ends) is in DEVLOG.md.
Sections below follow the planned paper outline. "TODO" marks what is
still missing.

---

## Working title
TODO, e.g. "Which cylinder shape harvests most energy from gentle airflow?
Low-Reynolds-number simulations and a box-fan experiment"

## 1. Introduction — points to make
- Small self-powered sensors in weak indoor airflows (vents, rooms) mean
  small bodies at low wind speed, i.e. laminar Re ≈ 100–250.
- Published shape rankings for flow-induced-vibration harvesters (square,
  D-section best) mostly come from higher-Re, turbulent flow.
- Low-Re studies use water-like mass ratios (m* ≈ 2–15). A 2025 study found
  an optimal crescent at Re = 100, also at water-like m*. **In air, m* is in
  the hundreds.** TODO: full citations.
- Low-Re galloping may switch off (e.g. square below Re ≈ 159), so the ranking
  could change. TODO: citation.
- Research questions: (1) shape ranking in harvested power at air-like m*;
  (2) accuracy of a cheap quasi-steady model vs full FSI; (3) does a box-fan
  experiment agree?

## 2. Methods — simulation

### 2.1 Solver
2D D2Q9 lattice Boltzmann, BGK collision, halfway bounce-back on a solid
mask, momentum-exchange forces. Domain 40D × 20D (blockage 5%), free-slip
top/bottom, Zou–He velocity inlet and zero-gradient outlet, each with a 3D
absorbing layer that relaxes towards free-stream equilibrium. U = 0.08
lattice units (Ma = 0.14). Pre-registered validation criteria and both
amendments: `VALIDATION_PLAN.md`.

### 2.2 Solver validation — fixed circular cylinder (final: Amendment 2 runs)

| Re | D (cells) | St | mean Cd | Cl amplitude | verdict | run |
|---|---|---|---|---|---|---|
| 100 | 40 | 0.171 (ref. 0.164) | 1.435 (ref. 1.33) | 0.398 (ref. 0.33) | PASS (Cl secondary just over band) | re100_D40_a2 |
| 200 | 40 | 0.201 (2D ref. 0.19–0.20) | 1.445 (ref. 1.3–1.4) | 0.760 | PASS | re200_D40_a2 |

Grid convergence D = 20 → 40: Re 100: St 1.2%, Cd 3.2%; Re 200: St 1.6%,
Cd 4.5% → both PASS (limits 3% / 5%).
Figure: `figures/validation_summary_a2.png`; per-run figures
`figures/re{100,200}_D40_a2_{forces,spectrum,vorticity}.png`.

Reporting rule (decided before the reruns): **all final numbers come from
D = 40.** D = 20 is for screening only. Its known bias relative to D = 40 is
St −1.2/−1.6%, Cd +3.2/+4.5%, Cl +4.3/+5.0% (Re 100/200).

Points worth stating:
- All fine-grid values lie above the unconfined references. This is the
  expected direction for 5% blockage, and for 2D at Re 200 (no 3D wake).
- **Absorbing layers were necessary** (methods sentence plus a caution for
  weakly compressible LBM studies of confined bluff bodies). Without the
  outlet layer, pressure waves excited transverse acoustic modes of the
  channel and swamped the lift (`figures/re100_D20_v1_forces.png`). Without
  the inlet layer, the coarse Re 200 run went unstable at the inlet.
- Lift amplitude is sensitive to the boundary treatment at the ~6% level at
  Re 100 (A1 → A2). St and Cd are sensitive at ~1%. This goes in limitations,
  and supports using identical boundaries for every shape.

### 2.2b v0.1.1 upgrade (interpolated bounce-back, open top/bottom), 2026-11-26 — candidate final method, NOT yet adopted (owner decision pending)

| Re | D | St | mean Cd | Cl amplitude | verdict | run |
|---|---|---|---|---|---|---|
| 100 | 40 | 0.172 (ref. 0.164) | 1.417 (ref. 1.33) | 0.354 (ref. 0.33) | PASS (all, incl. secondary) | v011_re100_D40 |
| 200 | 40 | 0.202 (2D ref. 0.19–0.20) | 1.403 (ref. 1.3–1.4) | 0.714 | PASS | v011_re200_D40 |

Grid check D 20 → 40: St 0.5 / 0.4%, Cd 0.1 / 1.4%, Cl 3.7 / 7.0% (Re 100 / 200).
Interpolation cut the St and Cd grid dependence by 2–20×, but not the
lift-amplitude dependence. The pre-registered "convergence improved"
criterion was therefore not met (4 of 6 gaps smaller, 5 needed). Paper
point: the coarse grid is fine for St/Cd screening, while lift (and hence
power) needs the fine grid. Figure: `figures/v011_convergence.png`.

### 2.2c FINAL fluid method: v0.1.2 (interpolated bounce-back + open boundaries + TRT), 2026-11-26

| Re | D | St | mean Cd | Cl amplitude | run |
|---|---|---|---|---|---|
| 100 | 40 | 0.172 (ref. 0.164) | 1.418 (ref. 1.33) | 0.356 (ref. 0.33) | v012_re100_D40 |
| 200 | 40 | 0.202 (2D ref. 0.19–0.20) | 1.412 (ref. 1.3–1.4) | 0.722 | v012_re200_D40 |

All targets PASS on both grids. Coarse-vs-fine: St ≤ 0.3%, Cd 0.1%, lift
2.8% (Re 100) / 6.6% (Re 200). Methods story for the paper (one paragraph):
staircase → interpolated walls fixed St/Cd convergence; BGK → TRT reduced
the lift grid dependence; lift remains the slowest-converging quantity, so
power is computed on the converged grid (grid study, Section 2.2d).

Square angle check (Re 200, D 40): mean lift vs small angle is strongly
nonlinear (0.007 / 0.157 / 0.199 at 0 / 2 / 5°) and very grid-sensitive
(D 20 gives 0.015 at 2°). Possible implication for the quasi-steady model
(NOT adopted; owner decides): finer angle steps near 0° on the converged grid.
**Caution:** at 0° our v0.1.1 square vs the finest-grid results of Sohankar et al. (1998, Table IV, Re 200): St +1.7%, Cd +7%, rms lift +36%, so lift on sharp-cornered bodies is suspect until the pre-registered TRT square benchmark is run. (An earlier note compared against their coarse grid and overstated the gap as 2.2×.)

### 2.3 Spring-mounted body (FSI)
TODO (V02). Proposed method: moving reference frame (`V02_PROPOSAL.md`).
Validation vs low-m* VIV benchmark at Re = 100.

### 2.4 Quasi-steady model
TODO. Built from fixed-body runs at small angles (shape functions support
rotation already).

## 3. Methods — box-fan experiment
TODO. 3D-printed shapes, spring mount, speed measurement, displacement /
power measurement, flow quality (turbulence of a box fan is a known concern).

## 4. Results
- 4.1 Shape ranking in harvested power vs flow speed: TODO
- 4.2 Quasi-steady model vs full FSI, per shape: TODO
- 4.3 Experiment vs simulation: TODO

## 5. Discussion / limitations (collected as we go)
- 2D simulations: real flow is 3D above Re ≈ 190. Expect 2D to overpredict
  St, Cd and Cl at Re 200–250.
- 5% blockage between free-slip walls raises force coefficients slightly
  compared with open air.
- Lift amplitude carries a boundary-treatment uncertainty of several % (see 2.2).
- Weakly compressible LBM (Ma = 0.14) needs absorbing layers. Residual
  acoustic content is < 0.02% of lift power in final runs.

## Figure list (planned)
1. Validation summary — `figures/validation_summary_a2.png` ✔
2. Example vorticity field — `figures/re100_D40_a2_vorticity.png` ✔
3. Shape geometries — TODO
4. Amplitude/power vs flow speed, all shapes — TODO
5. Quasi-steady vs FSI — TODO
6. Experiment set-up photo + experiment vs simulation — TODO

### 2.2d Lift grid study (v0.1.2, circle), 2026-11-26
Re 100: lift amplitude 0.3457 / 0.3554 / 0.3556 / 0.3565 at D = 20/30/40/60;
D40 within 0.24% of D60 → converged at D40 (pre-registered 2% rule). Error
bar (three finest grids, Richardson unreliable → range): lift 0.31%, power
≈ 0.6%. Re 200: 0.6746 / 0.7231 / 0.7223 at D = 20/30/40, oscillatory;
pre-registered error bar 6.7% (lift), ≈ 13% (power), driven by D = 20; flagged.
Post hoc (not pre-registered): D30 is within 0.31% of D60 at Re 100 and
0.12% of D40 at Re 200; whether D30 can be the power grid is undecided.

### 2.3 Square cylinder check (v0.1.2, TRT), 2026-11-26 — FAIL (pre-registered)
vs Sohankar et al. 1998 (finest grids, 0°): Re 200 St +5.8%, Cd +4.9%, rms lift
+25%; Re 100 St +3.6%, Cd +3.6%, rms lift +30%. Moving the square half a cell
(faces between grid nodes instead of on them) changes rms lift by 16% at
D40 and 34% at D20: lift on sharp-cornered bodies is grid-placement
sensitive at these resolutions. Small-angle mean lift at Re 200 rises
steeply 0→2° then flattens (fails the smoothness test); Sohankar report a
separation-point switch for α < 6° at Re 150-200, which may make this
physical (not yet verified). D30 not adopted; D40 is the power grid.

**D60 test (pre-registered 2026-11-26 22:17) — FAIL, D60 does not fix it.**
Unshifted D60 vs Sohankar: Re 200 St 0.1583 (+5.5%, fail), Cd 1.525 (+4.3%),
rms lift 0.460 (+21.9%); Re 100 St 0.1514 (+3.7%), Cd 1.534 (+3.8%), rms
lift 0.195 (+27.7%, fail). Half-cell shift changes rms lift by 8.2% (Re 200,
fail vs 5%) and 2.3% (Re 100). The shift sensitivity shrinks with grid
(Re 200: 34% → 16% → 8% for D20 → D40 → D60) but St hardly changes with grid
(+5.8% D40, +5.5% D60), which points to a systematic difference from the
reference (domain/boundaries, or the reference itself) rather than
resolution alone. Not yet tested.

**Sohankar-domain test (pre-registered 2026-11-27) — FAIL.** In their domain
(frictionless walls at H = 20d, convective outlet 10d downstream), D40:
- Re 200: St +3.9%, Cd +3.5%, rms lift +27.7%.
- Re 100: St +2.3%, Cd +2.4%, rms lift +36.2%.
Their domain moved St and Cd towards the reference but rms lift further
away, so the domain does not explain the gap. The hard gate stays closed.
Post hoc reference spread (SQUARE_OPTIONS.md): our mean Cd is inside the
published range. Our St is 2–6% above all published values, and our rms
lift is above all directly measured published rms values. The published
values themselves spread by 11–22%. Sohankar's own Re 200 rms lift changed
27% between their two finest grids.

### Settling calibration (circle, Re 100, D20, ζ = 0), 2026-11-27
Where lock-in persists (U* 6, 7), free-vibration amplitude is independent
of m* from 10 to 100 (within 4%), as the energy-map argument predicts. But
settling time grows as m*^1.0 (U* 6) to m*^1.3 (U* 7): 570–2660 t* at
m* 100. At U* 5 the lock-in is lost for m* ≥ 50. The pre-registered "linear
scaling" test failed, because U* 5 changes state. This is evidence for using
prescribed-motion maps at air-like m*.

### v0.3 prescribed-motion validation (circle, Re 100, D20), 2026-11-27 — FAIL (pre-registered)
- Replays of free-vibration motion reproduce zero energy transfer and the
  free frequency (within 0.05%) at U* 5, 6 and 7.
- Energy maps predict the free amplitude at U* 6 (0.465 vs 0.468),
  7 (0.333 vs 0.341) and 7.5 (0.219 vs 0.232).
- At U* 5 the map has two wake states (low-drag, Cd ≈ 1.7; high-drag,
  Cd ≈ 2.3). The pre-registered rule follows the low-drag one, which
  predicts no oscillation, while the m* = 10 body sits on the high-drag
  one (Cd 2.236, matched exactly by the replay).
- Post hoc: consistent with the m* 50/100 runs losing lock-in at U* 5.
  Not yet tested.

### 2.4 v0.2 VIV validation (circle, Re 100, m* = 2m/(ρD²) = 10, ζ = 0, coarse D20)
Benchmark Menon & Mittal 2021 (lock-in ends between U* 7.5 and 8.0) and
Cheng et al. 2024 (onset ≈ 4.6). Zero-motion check PASS (St, Cd within 0.02%).
- Pre-registered amplitude rule (graded): lock-in 4.25–7.75 → PASS.
- Pre-registered frequency rule (Amendment 2): 4.75–6.0 → FAIL, because at
  U* = 6.5 (f_y ≈ f_n) the lift's 3rd harmonic dominates (lift fundamental
  ∝ m(ω_n² − ω²)y → 0 with ζ = 0), breaking the "same dominant frequency" test.
- Post hoc, written after seeing results: harmonic-tolerant frequency rule
  → 4.75–7.75.
Coarse peak A* = 0.54 at U* = 4.75 (D30 confirmation pending). m* = 20
sensitivity: lock-in 5.0–7.5 (amplitude rule).

## Square accepted with ±30% lift/power uncertainty (owner decision, 2026-11-27)
- The square FAILED the pre-registered Sohankar et al. (1998) benchmark:
  rms lift +25 to +36% at D40, D60 and in Sohankar's own domain. That
  FAIL stays on record.
- The owner accepted the square for the study with a **±30% uncertainty on
  lift and power**. Reasoning (post hoc reference spread, SQUARE_OPTIONS.md):
  - published 2D square results disagree with each other by 11–22% (St
    about 15%, Cd 11%, rms lift 22% at Re 100);
  - our mean Cd is inside the published range;
  - our St is 2–6% above every published value;
  - our rms lift is above the directly measured published values;
  - Sohankar's own Re 200 rms lift changed 27% between their two finest
    grids (p. 49).
- A D80 check is pre-registered (CORNERED_VALIDATION_PLAN.md §3). It can
  only raise this uncertainty, never lower it or tune anything.
- **Ranking rule for the paper:** no claim that one shape outperforms
  another unless their power difference exceeds the combined error bars
  (the bars do not overlap).
- Paper wording: say plainly that the square did not pass its benchmark and
  is reported with a wide error bar.
