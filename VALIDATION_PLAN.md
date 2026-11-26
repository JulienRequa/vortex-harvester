# Validation plan — fixed circular cylinder

Written and committed **before any simulation was run**. The targets, analysis
rules and pass/fail criteria below must not be changed after results are seen.
If a criterion later turns out to be wrong, the reason is logged in DEVLOG.md
and this original text stays visible (amendments go in a dated section at the
bottom, never by editing the text above it).

## 1. Why validate

Before trusting the solver on spring-mounted bodies and new shapes, it must
reproduce a well-known flow: a fixed circular cylinder in uniform flow, which
sheds a regular "von Kármán vortex street" at these Reynolds numbers.

## 2. Targets and acceptance bands

Symbols: St = f·D/U (shedding frequency f made dimensionless),
Cd = mean drag force / (½ρU²D), Cl amplitude = amplitude of the oscillating
lift coefficient Cl = lift / (½ρU²D). D = cylinder diameter, U = inlet speed.

| Re | Quantity | Target | Accept |
|---|---|---|---|
| 100 | St | 0.164 (Williamson 1996, experiment) | 0.155 – 0.175 |
| 100 | mean Cd | ≈ 1.33 | ±10% → 1.197 – 1.463 |
| 100 | Cl amplitude (secondary) | ≈ 0.33 | ±20% → 0.264 – 0.396 |
| 200 | St | 0.19 – 0.20 (2D simulations) | 0.180 – 0.205 |
| 200 | mean Cd | 1.3 – 1.4 | 10% below 1.3 to 10% above 1.4 → 1.170 – 1.540 |

- **Primary checks:** St and Cd. A run PASSES only if both primary checks pass.
- **Secondary check:** Cl amplitude at Re = 100 is reported PASS/FAIL but does
  not change the run's overall verdict. At Re = 200 Cl amplitude is reported
  only (no target given).
- **Known limitation (Re = 200):** real flow becomes three-dimensional above
  Re ≈ 190 (Williamson's "mode A" instability). A 2D simulation cannot capture
  this, so 2D St is expected to sit slightly above Williamson's experimental
  value (≈ 0.19) and 2D Cd/Cl slightly higher than experiment. This is a
  limitation of 2D modelling, not of this solver specifically.
- **Known bias (blockage):** the cylinder blocks 1/20 = 5% of the channel
  height. Confining walls speed up the flow past the cylinder, which typically
  raises Cd and St by a few percent compared with an unbounded flow.

## 3. Grid-convergence check

Each Reynolds number is run on two grids:

- coarse: D = 20 lattice cells
- fine: D = 40 lattice cells

PASS if, for that Re, |St_fine − St_coarse| / St_fine < 3% **and**
|Cd_fine − Cd_coarse| / Cd_fine < 5%. Graded separately at Re = 100 and Re = 200.
The headline (paper) values are those from the fine grid.

Run order: `re100_D20` → (if sensible) `re100_D40` → `re200_D20` → `re200_D40`.
"Sensible" = no NaN/blow-up and a regular periodic lift signal.

## 4. Numerical method and settings (fixed in advance)

| Setting | Value | Reason |
|---|---|---|
| Model | 2D D2Q9 lattice Boltzmann, BGK (single relaxation time) | standard, simple |
| Domain | 40D long × 20D tall | outlet far from cylinder; blockage 5% |
| Grid | coarse 800 × 400 nodes, fine 1600 × 800 nodes | D = 20 / 40 |
| Cylinder centre | 10D from inlet, vertically centred | room for wake to develop |
| Inlet speed (lattice units) | U = 0.08 | Mach = U/c_s = 0.08/0.577 ≈ 0.14 (low-Mach) |
| Viscosity | ν = U·D/Re; τ = 3ν + 0.5 | must have τ > 0.51 |
| τ values | Re100: 0.548 (D20), 0.596 (D40); Re200: 0.524 (D20), 0.548 (D40) | all > 0.51 |
| Body | solid mask from a shape function; halfway bounce-back (no-slip) | |
| Inlet (left) | Zou–He velocity boundary, uniform u = (U, 0) | |
| Outlet (right) | zero-gradient outflow (unknown populations copied from the neighbour column) | |
| Top / bottom | free-slip (specular reflection) | see note below |
| Initial condition | uniform u = (U, 0), ρ = 1 everywhere in the fluid | |
| Perturbation | a small upward velocity (0.1U) in a 2D × 1D box just behind the cylinder, at t = 0 only | breaks top/bottom symmetry so shedding starts quickly |
| Forces | momentum-exchange method on every fluid–solid link | |
| Run length | 350 convective times (t* = t·U/D) | |

Note on top/bottom boundaries: free-slip walls act like frictionless walls,
so no boundary layer has to be resolved on them; the flow just cannot cross
them. Periodic boundaries would instead model an infinite vertical row of
cylinders 20D apart. Free-slip was chosen because it matches a "channel with
known blockage" picture that we can later compare with the wind-tunnel box.

Note on grid refinement: U (lattice) is kept fixed at 0.08 on both grids, so
the Mach number is the same and the grid check isolates spatial resolution.

## 5. Analysis rules (fixed in advance)

1. **Transient:** discard the first 150 t*. The analysis window is the last
   200 t* of the run (t* = 150 → 350). At St ≈ 0.16 this is ≈ 33 shedding
   periods; at St ≈ 0.19, ≈ 39 periods (rule: at least 20 periods required).
2. **Saturation check:** the Cl amplitude in the first half and second half of
   the analysis window must agree within 2%, and mean Cd within 1%. If not,
   the run is labelled NOT CONVERGED (neither PASS nor FAIL), extended by
   100 t*, and the analysis repeated on the new last 200 t*.
3. **Strouhal number:** FFT of Cl over the analysis window (mean removed,
   Hann window, zero-padded to 8× length). Shedding frequency f = frequency
   of the highest peak, refined by fitting a parabola through the peak bin and
   its two neighbours. St = f·D/U with D = nominal diameter in lattice cells and
   U = inlet speed. Cross-check: St from the average time between successive
   Cl maxima (reported, not graded).
4. **Mean Cd:** time average of Cd over the analysis window.
5. **Cl amplitude:** ½ × (mean of Cl maxima − mean of Cl minima) over the
   analysis window (maxima/minima found with a minimum spacing of half a
   shedding period).
6. **Reference values:** ρ₀ = 1 (lattice), D = nominal diameter, U = inlet
   speed.
7. **Health checks (reported, not graded):** no NaN; maximum local Mach number
   in the domain < 0.3; total mass drift.

## 6. Outputs per run

`runs/<name>/`: time series (Cd, Cl), checkpoints, progress log, final
velocity field. `figures/<name>_*.png`: Cd/Cl time series, FFT spectrum,
vorticity snapshot. `figures/<name>_results.json`: all numbers + PASS/FAIL +
runtime + speed (million lattice updates per second, MLUPS).

---

## Amendments

### Amendment 1 — 2026-11-25: absorbing layer at the outlet (method change, criteria unchanged)

**What happened.** The first run, `re100_D20` (now renamed `re100_D20_v1`),
shed vortices normally from t* ≈ 30 to 100 (St ≈ 0.17). After that, pressure
(sound) waves grew until they dominated the forces: lift peaks at
St = 0.536, 0.889, 1.255, 1.608 match the channel's transverse acoustic modes
(n · c_s/2H · √(1−Ma²), n = 3, 5, 7, 9) to within 0.5%. Under rule 5.2 the run
was NOT CONVERGED. Figures are kept as `figures/re100_D20_v1_*`.

**Diagnosis** (four 200 t* runs at Re 100, D 20, each changing one thing;
fraction of lift power above St = 0.4 in t* 100–200):

| variant | acoustic power fraction |
|---|---|
| original (free-slip, plain outflow) | 0.89 |
| periodic top/bottom | 0.002 |
| free-slip + sponge at outlet only | 0.000 |
| free-slip + sponge on all four edges | 0.000 |
| U = 0.05 (lower Mach) | blew up (NaN) |

The plain zero-gradient outflow is the cause. Vortices crossing it create
pressure pulses that reflect back into the domain. A sponge at the outlet
alone removes the problem and keeps the planned free-slip walls (and
therefore the planned 5% blockage).

**Change.** Section 4, "Outlet (right)" now reads: zero-gradient outflow
**plus an absorbing layer over the last 3D of the domain (x = 37D–40D).** In
that layer, populations are relaxed each step towards the free-stream
equilibrium (ρ = 1, u = (U, 0)) with strength σ = 0.1·s², where s rises
from 0 to 1 across the layer. The layer starts 27D behind the cylinder.

**Unchanged:** all targets, acceptance bands, grid-check tolerances, analysis
rules, run length, domain size, U, τ, and run order.

**Disclosure.** The diagnostic runs gave a preview of coarse-grid (D = 20)
values with the fix: St ≈ 0.167–0.169, mean Cd ≈ 1.47–1.49 (over 100–200 t*,
not the official window). This preview was seen before the official runs.
No criterion was changed because of it.
