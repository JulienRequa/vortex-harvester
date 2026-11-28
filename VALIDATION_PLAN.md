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

### Amendment 2 — 2026-11-25: absorbing layer at the inlet as well (method change, criteria unchanged)

**Adopted after seeing a result.** Under Amendment 1, the coarse Re 200 run
(`re200_D20`, τ = 0.524) blew up before t* = 5. The blow-up started 5 cells
from the Zou–He velocity inlet: the inlet became unstable as start-up
pressure waves reflected off it. A diagnostic run with an extra inlet layer
stayed stable (DEVLOG, Step 5c). The project owner approved this amendment
after seeing that crash and the results of the other three runs.

**What the inlet layer does.** It is the same mechanism as the outlet layer.
Over the first 3D of the domain (x = 0 to 3D), every step, the populations
are nudged towards the free-stream equilibrium (ρ = 1, u = (U, 0)). The
strength is σ = 0.1·s², with s rising from 0 at x = 3D to 1 at the inlet. The
flow there is already almost exactly free stream, so the nudge does almost
nothing to it. It mainly soaks up pressure waves travelling upstream before
they can reflect off the inlet.

**Distance from the cylinder.** The layer ends at x = 3D. The cylinder centre
is at x = 10D, so the front of the cylinder is 6.5D downstream of the layer.
The layer's strength is zero at its inner edge and only 0.1·(1/3)² ≈ 0.011
one diameter inside it. In potential flow, the cylinder slows the incoming
flow by about (R/x)² ≈ (0.5/7)² ≈ 0.5% at 7D upstream, so the layer acts on
flow that is already within ~0.5% of free stream.
Pre-registered check: in the Re 100, D 40 final snapshot, the centreline
streamwise velocity at x = −3D (3D upstream of the cylinder centre) must
differ between Amendment 1 (`re100_D40`) and Amendment 2 (`re100_D40_a2`)
by less than 0.5% of U. If it does not, this is reported and the layer is
reconsidered before any further use.

**Reruns.** All four cases are rerun with identical settings except the
inlet layer, named `re100_D20_a2`, `re100_D40_a2`, `re200_D20_a2`,
`re200_D40_a2`. The Amendment 1 runs and their verdicts stay on record. In
particular, the original `re100_D20` result stays recorded as **FAIL (Cd
1.472 vs limit 1.463, 0.6% over)** even if its rerun passes.

**Unchanged:** all pass/fail limits, analysis rules, run length, domain, U,
τ, outlet layer.

### Decision — 2026-11-25: role of the coarse grid (decided before the Amendment 2 reruns)

- Coarse grid (D = 20) = **fast screening only** (e.g. finding where things
  happen in a parameter sweep). **All final reported numbers come from the
  fine grid (D = 40).**
- The coarse-vs-fine bias, (coarse − fine)/fine for St, mean Cd and Cl
  amplitude at Re 100 and Re 200 (from the `_a2` runs), is reported as a known
  correction to apply when reading coarse screening results.
- The coarse grid still gets graded against the same limits (for the record).
  A coarse FAIL does not invalidate the fine-grid validation, as long as the
  grid check (St < 3%, Cd < 5% change) passes.

---

## v0.1.1 accuracy upgrade — plan (written 2026-11-26, BEFORE any v0.1.1 code or run)

Everything above (original plan, Amendments 1–2, and all v0.1 results
including FAILs) stays as is. This section adds a new, separately graded
round of validation.

### Reason
1. Halfway bounce-back puts the wall halfway between nodes, so a curved body
   becomes a staircase. That limits accuracy: the v0.1 coarse grid
   overpredicts Cd by 3–5% relative to the fine grid.
2. The quasi-steady model needs forces on bodies rotated by small angles
   (a few degrees). With a staircase, a 2° rotation of a D = 20 square
   moves its corners by about half a cell, so the mask changes in jumps
   and the measured forces can jump instead of changing smoothly.

### Change
- **Interpolated bounce-back (Bouzidi, Firdaouss & Lallemand 2001, linear
  version).** For every link between a fluid node and a solid node, the true
  wall position along the link (fraction q, 0 < q ≤ 1, measured from the
  fluid node) is found once by bisection on the shape function (20 halvings,
  error < 1e-6 cells). This works for any shape and angle. The returning
  population is interpolated:
  q < ½: f_i(x) = 2q·f*_ō(x) + (1 − 2q)·f*_ō(x + c_i);
  q ≥ ½: f_i(x) = f*_ō(x)/(2q) + (2q − 1)/(2q)·f*_i(x).
  (ō = direction pointing into the wall; q = ½ gives back plain halfway
  bounce-back.) If x + c_i is not a usable fluid node, the q ≥ ½ formula is
  used for that link.
- **Forces, computed consistently:** momentum exchange on each boundary link
  using the populations actually leaving and returning on that link:
  F += c_ō·(f*_ō(x) + f_i(x, t+1)). (For q = ½ this reduces to the v0.1
  formula.)
- **Open top/bottom boundaries (needed for v0.2):** free-slip walls are
  replaced by far-field boundaries. Populations entering through the top
  and bottom rows are set to the free-stream equilibrium (ρ = 1,
  u = (U_x∞, U_y∞)), plus absorbing layers 3D thick at top and bottom (same
  form as the inlet/outlet layers, σ = 0.1·s²). Inlet and outlet are
  unchanged from Amendment 2. Free-stream velocity is now a vector
  (U_x∞, U_y∞) everywhere it appears (inlet, layers, top/bottom), with
  U_y∞ = 0 for fixed bodies. v0.2 will set U_y∞ = −ẏ (moving frame).
  Consequence: there is no longer a 5%-blockage channel. The flow
  approximates an unbounded stream, so values should move towards the
  unconfined references.
- Everything else is unchanged: domain 40D × 20D, cylinder at 10D, U = 0.08,
  same τ values, run length 350 t*, analysis window, saturation rule, FFT
  and amplitude rules, initial perturbation.

### Runs
A. **Final configuration** (Bouzidi + open top/bottom), circle:
   `v011_re100_D20`, `v011_re100_D40`, `v011_re200_D20`, `v011_re200_D40`.
B. **Attribution set** (Bouzidi + v0.1 free-slip walls), circle, same four
   names with `v011fs_`. This separates the effect of the interpolation
   from the effect of the boundary change.
C. **Square angle check:** square of side D, Re = 200, angles 0°, 2°, 5°,
   final configuration, D = 20 and D = 40 (`v011_sq{0,2,5}_re200_D{20,40}`).
   Plus the same three angles at D = 20 with the v0.1 staircase method
   (halfway bounce-back, final top/bottom) for comparison
   (`v011stair_sq{0,2,5}_re200_D20`).

### Criteria (fixed now)
1. **Targets and limits: identical to v0.1** (Section 2 table) for every
   circle run in sets A and B. Primary = St and mean Cd, secondary = Cl
   amplitude at Re 100. Grid check (Section 3: St < 3%, Cd < 5%) for sets A
   and B at both Re. Final reported numbers come from D = 40 (coarse-grid
   decision above).
2. **Convergence improvement** (does interpolation help?), judged on set B
   vs the v0.1 Amendment 2 runs. Both use free-slip walls, so they are
   directly comparable. Six gaps |coarse − fine|/fine (St, Cd, Cl × Re 100,
   200). v0.1 values: St 1.21 / 1.60%, Cd 3.23 / 4.46%, Cl 4.32 / 4.96%.
   **IMPROVED** if at least 5 of the 6 gaps are smaller in set B than in
   v0.1 and none exceeds the grid-check limits; otherwise **NOT IMPROVED**.
   The set-A gaps are reported too.
3. **Square angle check** (Re 200, analysis rules as for the circle; mean Cl
   = time average over the window), graded on D = 40, D = 20 reported:
   - S1 symmetry: |mean Cl(0°)| < 0.02.
   - S2 monotonic: mean Cl(0°), Cl(2°), Cl(5°) change in one direction.
   - S3 smooth: slopes s₁ = [Cl(2°) − Cl(0°)]/2° and
     s₂ = [Cl(5°) − Cl(2°)]/3° have the same sign and 0.5 ≤ s₂/s₁ ≤ 2.
   PASS only if S1–S3 all pass. The staircase runs are graded with the same
   rules for comparison only.
4. If any run is NOT CONVERGED under rule 5.2, it is extended by 100 t*
   exactly as in v0.1.

### Stop rule (from the project owner)
If v0.1.1 fails any primary target (set A, D = 40) or the convergence result
is NOT IMPROVED, report and stop before v0.2.

### v0.1.1 verdict (recorded 2026-11-26)

- All circle targets PASS on both grids at Re 100 and 200 (set A, final
  configuration). All grid checks PASS.
- **Convergence criterion: NOT IMPROVED.** 4 of 6 coarse-vs-fine gaps were
  smaller than in v0.1, and 5 were required. St and Cd gaps shrank strongly;
  the lift-amplitude gap did not (Re 100: 4.32 → 4.40%, Re 200: 4.96 → 6.18%
  in the free-slip comparison set).
- Interpretation, **UNTESTED**: the coarse-grid lift bias changed sign
  (staircase: +4–5%; interpolated: −4 to −7%). The staircase error may have
  been partly cancelling a second, opposite resolution error that is now
  exposed ("cancelling errors" idea). Not tested.
- **Decision (project owner, 2026-11-26): keep v0.1.1** (interpolated
  bounce-back + open top/bottom) as the current method.

## v0.1.2 attempt — TRT collision (plan written 2026-11-26, BEFORE coding)

### Reason
With BGK (one relaxation time τ), where a bounce-back wall effectively sits
depends on τ. Coarse and fine grids run at different τ (e.g. Re 100: 0.548
vs 0.596), so the cylinder is effectively a slightly different size on each
grid. That could explain the lift gap. TRT (two relaxation times) relaxes the
symmetric and antisymmetric parts of the populations separately:
- τ⁺ sets the viscosity (ν = (τ⁺ − ½)/3, same as BGK);
- τ⁻ is chosen through the "magic" parameter Λ = (τ⁺ − ½)(τ⁻ − ½) = 3/16.

With Λ fixed, the wall position stops depending on τ, and TRT is usually
more stable than BGK at low τ.
Caveat stated in advance: the exact τ-independence is proven for plain
bounce-back. With the linear interpolation of v0.1.1 it is approximately
true, not exact.

### Change
Collision only: TRT with Λ = 3/16 replaces BGK. Everything else is identical
to v0.1.1 set A (interpolated bounce-back, open top/bottom, absorbing
layers, same domain, U, τ⁺ = old τ, run length, analysis).

### Runs
`v012_re100_D20`, `v012_re100_D40`, `v012_re200_D20`, `v012_re200_D40`.

### Criteria (fixed now)
- Same targets and limits as v0.1 (Section 2) on all four runs, plus the grid
  check (Section 3).
- Lift gap must shrink at both Re: |Cl_D20 − Cl_D40|/Cl_D40 smaller than
  v0.1.1 set A (Re 100: 3.74%, Re 200: 7.03%).
- St and Cd gaps must not get worse than v0.1.1 set A (St 0.51 / 0.42%,
  Cd 0.11 / 1.37%). Because some of these are already tiny, "not worse"
  means: new gap ≤ old gap, OR new gap < 0.5% (an order of magnitude
  below the 3% / 5% grid-check limits).
- **PASS = all targets pass AND both lift gaps shrink AND no St/Cd gap gets
  worse.** Otherwise FAIL.

### Stopping rule (project owner)
This is the **last method change before v0.2**. If TRT fails: revert to
v0.1.1, accept the lift gap, and use the converged grid (from the lift grid
study) for lift- and power-based results.

## Lift grid study (plan written 2026-11-26, BEFORE the TRT result is known and before any grid-study run)

### Purpose
Lift (and therefore harvested power) converges more slowly with grid size
than St or Cd. This study finds out how fine the grid must be for lift,
gives a grid-independent estimate, and gives the error bar to quote.

### Method
The **winner of the v0.1.2 decision**: TRT (v0.1.2) if it PASSES, otherwise
BGK (v0.1.1). All other settings exactly as that method's validation runs.
The existing D = 20 and D = 40 runs of the winning method are reused (same
settings, so no reruns). New runs:
- D = 30 at Re 100 and Re 200;
- D = 60 at Re 100 only.

Names: `gs_<method>_re<Re>_D<D>` (method = `v011` or `v012`). Analysis rules
are identical to Section 5.

### Quantities
Cl amplitude (main), plus St and mean Cd (reported).

### Convergence rule (Re 100)
Lift is "converged at D = 40" if |Cl(D40) − Cl(D60)| / Cl(D60) < 2%. If not,
report the smallest grid D whose difference from D = 60 is < 2% (only the
D = 60 run itself can then qualify, i.e. "none of the tested grids below 60").

### Re 200 (no D = 60 run)
No pass/fail. Report the Richardson-based error estimate of the D = 40 value
(below). If it is < 2% the D = 40 lift is called converged at Re 200 too;
otherwise it is flagged.

### Grid-independent estimate: Richardson extrapolation
Idea in plain words: on a fine enough grid, the error shrinks in a regular
way, error ≈ C·h^p (h = grid spacing ∝ 1/D, p = the order of accuracy). With
results on three grids we can solve for p and C and extrapolate to h = 0,
i.e. an infinitely fine grid.
- Use the three finest grids available (Re 100: D = 30, 40, 60; Re 200:
  D = 20, 30, 40). Fit f(D) = f∞ + C·D^(−p) exactly through the three
  points (solve for f∞, C, p numerically).
- Error bar (Grid Convergence Index, Roache; Celik et al. 2008):
  GCI = 1.25 · |f_finest − f_second| / |f_finest| / (r^p − 1),
  with r = D_finest / D_second. Quote lift as
  f_finest ± GCI·f_finest, alongside f∞.
- Reliability check: if the three values do not change monotonically
  (oscillatory convergence), or the fitted p is outside 0.5–4, Richardson
  extrapolation is called unreliable. The error bar is then the full range
  of the three values divided by the finest value, and no f∞ is quoted.

### Error bar for power
Harvested power ∝ (amplitude)², and in the linear response regime amplitude
∝ lift, so the first estimate is: relative power error ≈ 2 × relative lift
error. This estimate is to be checked directly with v0.2 runs on two grids.

### Grid roles (decided now)
- **Coarse grid (D = 20):** screening of lock-in range and frequencies only.
- **Converged grid** (the one this study selects): all power and lift-based
  results.

### v0.1.2 verdict (recorded 2026-11-26): **PASS → TRT adopted**

| | St | mean Cd | Cl amp | verdict |
|---|---|---|---|---|
| Re 100, D 20 | 0.1713 | 1.419 | 0.346 | PASS |
| Re 100, D 40 | 0.1718 | 1.418 | 0.356 | PASS |
| Re 200, D 20 | 0.2020 | 1.410 | 0.675 | PASS |
| Re 200, D 40 | 0.2017 | 1.412 | 0.722 | PASS |

Coarse-vs-fine gaps (new vs v0.1.1 set A): Re 100: St 0.30 (0.51), Cd 0.10
(0.11), **Cl 2.80 (3.74)**; Re 200: St 0.17 (0.42), Cd 0.10 (1.37), **Cl 6.61
(7.03)** %. Both lift gaps shrank and no St/Cd gap got worse, so PASS.
The Re 200 lift improvement is small (7.0 → 6.6%); lift at Re 200 is
still clearly grid-dependent, which the lift grid study addresses.
Method from here on: **interpolated bounce-back + open top/bottom + TRT
(Λ = 3/16)** = v0.1.2. Per the stopping rule, no further method changes
before v0.2.

## Square follow-up (Option B) — pre-registered 2026-11-26, BEFORE any run below

Approved by the project owner: Option B, to run after the v0.2 coarse sweep.
Method for every run: v0.1.2 (TRT Λ = 3/16, interpolated bounce-back, open
top/bottom with absorbing layers), domain 40D × 20D, body centre 10D from
the inlet, 350 t*, analysis rules exactly as for the circle (last 200 t*).
D = side length of the square.

### Runs (7)
| name | Re | D | angle | note |
|---|---|---|---|---|
| sqT_re200_D40_a0 | 200 | 40 | 0° | benchmark + smoothness |
| sqT_re200_D40_a2 | 200 | 40 | 2° | smoothness |
| sqT_re200_D40_a5 | 200 | 40 | 5° | smoothness |
| sqT_re200_D40_a0_sh | 200 | 40 | 0° | half-cell shift |
| sqT_re200_D20_a0_sh | 200 | 20 | 0° | half-cell shift |
| sqT_re200_D20_a0 | 200 | 20 | 0° | unshifted control for the D20 shift run (added by Claude: the only earlier D20 0° run used BGK, so without this the shift and the collision change would be mixed up; cheap) |
| sqT_re100_D40_a0 | 100 | 40 | 0° | benchmark at Re 100 |

**Half-cell shift, in plain words:** with the body centre at 10D (a whole
number of cells), the square's front and back faces fall exactly on grid
nodes at 0°, where the wall position used by interpolated bounce-back is
q ≈ 0 or 1 (its least accurate case). The top and bottom faces already sit
halfway between nodes (the centre is at (ny − 1)/2). Moving the body
downstream by half a cell puts the front and back faces halfway between
nodes as well. Nothing physical changes, so any change in the results is a
numerical artifact.

### A. Benchmark vs Sohankar, Norberg & Davidson (1998), 0°
Reference values = their **finest-grid** results (their Table IV; their
coarser grids under-predict rms lift by up to 64% at Re 200 by their own
account, so the finest grid is their best estimate):

| Re | their case | St | mean Cd | rms Cl |
|---|---|---|---|---|
| 200 | Table IV case 7 (Δ = 0.10) | 0.150 | 1.462 | 0.377 |
| 100 | Table IV case 3 (Δ = 0.15) | 0.146 | 1.478 | 0.153 |

**Pass (each Re, graded on the unshifted D40 run):** St within 5%, mean Cd
within 10%, rms Cl within 25% of the value above. Rms Cl = standard
deviation of Cl over the analysis window.

**Domain differences (stated, not corrected for):**
- Blockage: theirs 5% (frictionless walls at H = 20d); ours the same height,
  20D, but open top/bottom with absorbing layers instead of walls (our
  effective blockage is therefore at most 5%). Their own blockage test
  (5% → 2.5%) moved St, Cd and rms lift by < 3% at Re 100–200, well inside
  our tolerances.
- Inlet: theirs 10d upstream of the front face; ours 9.5D.
- Outlet: theirs 10d downstream, convective condition; ours 29.5D
  downstream, absorbing layer.
- Length scale: they use the projected width d = A(cos α + sin α); at 0°,
  d = A = our D, so the benchmark is unaffected. (Our 2° and 5° runs use the
  side D; these are not benchmarked.)
- Method: 2D incompressible finite volume (QUICK) vs our lattice Boltzmann.

**Disclosure:** this reference row was chosen after the v0.1.1 (BGK) square
results were known. Those runs used their coarse-grid row (rms 0.229) in the
earlier comparison; against the finest-grid row the v0.1.1 D40 run gives
St +1.7%, Cd +7.0%, rms Cl +36%. The finest-grid row is chosen because it is
the authors' own best-resolved value, not because of how our numbers compare;
the tolerances are the owner's.

### B. Smoothness (unchanged criteria from the v0.1.1 square check)
On sqT_re200_D40_a{0,2,5}: S1 |mean Cl(0°)| < 0.02; S2 monotonic;
S3 same-sign slopes with 0.5 ≤ s₂/s₁ ≤ 2. PASS only if S1–S3 all pass.

### C. Shift diagnostic (labels a cause; not itself a pass/fail of the square)
Compare shifted vs unshifted 0° on the same grid (D40, and D20). The
"faces on nodes" effect is called **significant** if any of: St differs by
> 1%, mean Cd by > 2%, rms Cl by > 5%, or |mean Cl| differs by > 0.02.
Otherwise **not significant** (cause ruled out at this grid).

### D. Overall square verdict and stop rule
Square method PASS = A passes at both Re AND B passes. If not: STOP after
reporting, give the owner options (e.g. a finer grid for sharp-cornered
shapes). The quasi-steady plan (angles, steps) is NOT changed either way
without the owner's OK.

## Lift grid study — verdict (recorded 2026-11-26 13:00, rules applied as written)

Method v0.1.2. Cl amplitude (St, mean Cd):

| Re | D = 20 | D = 30 | D = 40 | D = 60 |
|---|---|---|---|---|
| 100 | 0.3457 (0.1713, 1.419) | 0.3554 (0.1716, 1.420) | 0.3556 (0.1718, 1.418) | 0.3565 (0.1720, 1.418) |
| 200 | 0.6746 (0.2020, 1.410) | 0.7231 (0.2014, 1.422) | 0.7223 (0.2017, 1.412) | — |

- **Re 100 convergence rule:** |Cl(D40) − Cl(D60)|/Cl(D60) = 0.24% < 2% →
  **lift CONVERGED at D = 40.**
- **Re 100 Richardson (D = 30, 40, 60, the three finest, as written):** the
  values rise monotonically but the change grows as the grid gets finer
  (+0.07% then +0.24%), so no order p exists → **unreliable**, no f∞
  quoted. Error bar = range / finest = **0.31%** (lift); power first
  estimate 2 × 0.31 = **0.62%**. (St: p = 1.04, reliable, GCI 0.28%; Cd:
  p = 17.4, unreliable, range 0.18%.)
- **Re 200 Richardson (D = 20, 30, 40, as written):** oscillatory →
  **unreliable**. Error bar = range / finest = **6.7%** (lift); power
  first estimate **13.4%**. 6.7% > 2% → D = 40 lift at Re 200 **FLAGGED**.
  This error bar is set by the D = 20 value (see post-hoc note).
- Note: at Re 100 the pre-registered "three finest" grids are 30/40/60, so
  the Re 100 fallback error bar does not involve D = 20; at Re 200 it does.

### Post hoc, NOT pre-registered (owner request; nothing adopted)
Spread over D = 30, 40, 60 (Re 100) and D = 30, 40 (Re 200), relative to
the finest grid:

| | Cl | St | Cd |
|---|---|---|---|
| Re 100, D30–D40–D60 spread | 0.31% | 0.23% | 0.18% |
| Re 100, D30 vs D60 | 0.31% | 0.23% | 0.18% |
| Re 200, D30 vs D40 | 0.12% | 0.14% | 0.70% |

Could D = 30 be the power grid? At Re 100 it would pass the same 2% test
that D = 40 passed (0.31% from D = 60). At Re 200 it agrees with D = 40 to
0.12% in lift, but there is no finer grid there, so that is agreement, not
proven convergence. Caveats: this is shown for the circle only; sharp-
cornered shapes (the square check) may need finer grids. Cost of D = 30 is
about (30/40)³ ≈ 0.42× a D = 40 run. **D = 30 not adopted; owner decides.**

## D30 adoption test — pre-registered 2026-11-26 (owner decision), BEFORE the runs below

New runs (v0.1.2, same settings as the grid study / square follow-up):
- `gs_v012_re200_D60`: circle, Re 200, D = 60.
- `sqT_re200_D30_a0`: square, 0°, Re 200, D = 30, unshifted (added to the
  square follow-up queue).

**Re 200 D60, as an addition to the grid study:** graded with the same
convergence rule as Re 100: lift converged at D = 40 if
|Cl(D40) − Cl(D60)|/Cl(D60) < 2%. Richardson on the three finest grids
(D = 30, 40, 60) and its error bar are also reported, with the same
reliability rules. The earlier Re 200 verdict (FLAGGED, 6.7% from
D = 20/30/40) stays recorded as written.

**D30 becomes the grid for power and lift-based results ONLY if all hold:**
- a. Circle, Re 100: |Cl(D30) − Cl(D60)|/Cl(D60) < 2%.
  *Disclosure: this part was already measured and seen (0.31%) before this
  rule was written.*
- b. Circle, Re 200: |Cl(D30) − Cl(D60)|/Cl(D60) < 2% (new D60 run; not yet run).
- c. Square, 0°, Re 200, TRT: rms Cl and mean Cd of D = 30 each within 2%
  of D = 40 (sqT_re200_D30_a0 vs sqT_re200_D40_a0; neither run yet).
  Cl = lift amplitude as defined for the circle analysis; rms Cl = standard
  deviation over the analysis window.

If any part fails, D = 40 stays the power grid. D = 20 stays screening-only
either way. Even if all pass, D = 30 is adopted only after the owner confirms.

### Re 200 D60 addition — result (recorded 2026-11-26 15:45)
gs_v012_re200_D60: St 0.2019, Cd 1.408, Cl 0.7222. Lift D20/30/40/60 =
0.6746 / 0.7231 / 0.7223 / 0.7222.
- Convergence rule: |Cl(D40) − Cl(D60)|/Cl(D60) = 0.01% < 2% → **lift
  CONVERGED at D = 40 at Re 200.**
- Richardson (D = 30, 40, 60): p = 8.5, outside 0.5–4 → unreliable; error
  bar = range = 0.13% (lift), power first estimate 0.25%.
- The earlier Re 200 verdict (FLAGGED, 6.7%, from D = 20/30/40) stays
  recorded above; it was driven by the D = 20 value.
- D30 adoption test part b: |Cl(D30) − Cl(D60)|/Cl(D60) = 0.13% < 2% → b PASSES.
  (Part c waits for the square runs; no adoption without the owner.)
Output: figures/gridstudy_v012_with_re200_D60.json/png (original report unchanged).

## Square follow-up (Option B) — verdict (recorded 2026-11-26 21:10): **FAIL → STOP for owner**
`python src/report_square_followup.py` → figures/square_followup_report.json.

**A. Benchmark vs Sohankar et al. 1998 (finest grids), TRT D40, 0°:**
| | St | mean Cd | rms Cl | verdict |
|---|---|---|---|---|
| Re 200 ours | 0.1587 (+5.8%, FAIL) | 1.533 (+4.9%, pass) | 0.472 (+25.2%, FAIL) | FAIL |
| Re 100 ours | 0.1513 (+3.6%, pass) | 1.531 (+3.6%, pass) | 0.198 (+29.7%, FAIL) | FAIL |

**B. Smoothness (Re 200, D40, TRT):** mean Cl 0.0035 / 0.1244 / 0.1548 at
0/2/5°. S1 pass, S2 pass, S3 FAIL (s₂/s₁ = 0.17). FAIL.

**C. Shift diagnostic:** SIGNIFICANT on both grids.
| | St | Cd | rms Cl |
|---|---|---|---|
| D40 unshifted → shifted | 0.1587 → 0.1662 (4.7%) | 1.533 → 1.482 (3.4%) | 0.472 → 0.399 (15.6%) |
| D20 unshifted → shifted | 0.1589 → 0.1765 (11.0%) | 1.603 → 1.435 (10.5%) | 0.543 → 0.361 (33.6%) |
Tested: where the square's faces sit relative to the grid changes the
answer by several %, shrinking roughly by half from D20 to D40.
Post hoc only (not graded): shifted D40 vs Sohankar Re 200: St +10.8%,
Cd +1.3%, rms +5.7%.

**Overall: square FAIL** (A fails at both Re, B fails). Per the stop rule:
stop and give options. Quasi-steady plan unchanged.

## D30 adoption test — verdict (recorded 2026-11-26 21:10): **FAIL → D = 40 stays the power grid**
- a. Circle Re 100: 0.31% < 2% → pass (seen before the rule, as disclosed).
- b. Circle Re 200: 0.13% < 2% → pass.
- c. Square 0° Re 200 TRT, D30 vs D40: mean Cd 1.1% (pass), rms Cl 4.5% (FAIL).
D = 20 stays screening-only.

## Square D60 test — pre-registered 2026-11-26 22:17 (commit 8b22e76, runs started 22:17:44), BEFORE any run below
Owner decision after the Option B FAIL. Method v0.1.2 (TRT, interpolated
bounce-back, open top/bottom), same domain and analysis rules as the square
follow-up, 350 t*. Runs (4):
`sqT_re200_D60_a0`, `sqT_re200_D60_a0_sh`, `sqT_re100_D60_a0`,
`sqT_re100_D60_a0_sh` (sh = body moved +0.5 cell downstream).

**Benchmark:** the same Sohankar et al. (1998) finest-grid values and the
same tolerances (St 5%, mean Cd 10%, rms Cl 25%), graded on the UNSHIFTED
D60 run at each Re.

**D60 "fixes it" only if, at BOTH Re 200 and Re 100:**
- the unshifted D60 run passes the benchmark, AND
- shifted vs unshifted D60 rms Cl differ by < 5%.
If yes: D = 60 becomes the grid for sharp-cornered shapes (power and
lift-based results). If not: STOP and give the owner options.

### Square D60 test — RESULT (graded 2026-11-27 07:40, rule unchanged): FAIL → STOP
| run | St | mean Cd | rms Cl | vs Sohankar (St / Cd / rms) |
|---|---|---|---|---|
| Re 200 unshifted | 0.1583 | 1.525 | 0.4595 | +5.5% FAIL / +4.3% / +21.9% |
| Re 200 shifted | 0.1617 | 1.503 | 0.4218 | (not graded; +7.8% / +2.8% / +11.9%) |
| Re 100 unshifted | 0.1514 | 1.534 | 0.1954 | +3.7% / +3.8% / +27.7% FAIL |
| Re 100 shifted | 0.1517 | 1.532 | 0.1909 | (not graded; +3.9% / +3.7% / +24.8%) |

Shift effect on rms Cl: Re 200 8.20% (FAIL, limit 5%); Re 100 2.33% (pass).
Neither Re has an unshifted pass. **D60 does not fix it.** Per the rule and
the hard gate: STOP; no cornered-shape runs; options go to the owner.
Observation (not part of the rule): at Re 200 the shift effect on rms Cl
fell 33.6% → 15.6% → 8.2% (D20 → D40 → D60), while St stayed about +5.5%
above the reference at D40 and D60.

## Sohankar-domain test — pre-registered 2026-11-27, BEFORE any run below
Owner decision after the D60 FAIL. Question: is the square's mismatch with
Sohankar et al. (1998) caused by our DOMAIN (open top/bottom, long outlet
with an absorbing layer) or by our CORNER TREATMENT (interpolated
bounce-back on sharp corners)? Rerun the square in their domain.

**Setup ("their domain", method otherwise v0.1.2: TRT, interpolated
bounce-back, D = 40, 350 t*, same start-up perturbation, same analysis code
and window as the square follow-up):**
- top/bottom: frictionless (free-slip) walls, channel height H = 20d
  (`--topbottom freeslip`; blockage 5%, as theirs);
- inlet 10d upstream of the front face (body centre 10.5d from the inlet,
  `--xc 10.5`);
- outlet 10d downstream of the rear face (`--lx 21`), with a CONVECTIVE
  outflow condition (new option `--outlet convective`, convection speed =
  free-stream U) and NO outlet absorbing layer (`--sponge inlet`).
Runs (2, unshifted, 0°): `sqS_re200_D40_a0`, `sqS_re100_D40_a0`.

**Differences that remain (stated, not corrected for):**
- We keep the 3D inlet absorbing layer, which v0.1.1 Amendment 2 found
  necessary for inlet stability; Sohankar have none.
- Lattice Boltzmann is weakly compressible (Mach 0.14); their solver is
  incompressible.
- Our convective condition acts on the LBM populations; theirs acts on the
  velocity. Same equation, different variables.
- I read their outlet distance as measured from the rear face (as the inlet
  distance is from the front face). If it is measured from the centre, our
  outlet is 0.5d longer.

**Code check before the runs (done 2026-11-27 09:27):** the solver change
leaves the default path unchanged: a 20 t* rerun of v012_re100_D20 matches
the original time series to 1e-12 (rounding level).

**Grading (same tolerances: St within 5%, mean Cd within 10%, rms Cl
within 25% of the Sohankar finest-grid values in Section A):**
- **PASS** = BOTH Re 200 and Re 100 pass all three. Then the corner
  treatment is validated, the gap in our own domain is attributed to the
  domain differences and documented, and cornered shapes may proceed in OUR
  domain (the same for every shape). Hard gate lifted.
- **FAIL** = either Re fails any of the three. Then the corner treatment is
  treated as the problem: STOP and give the owner options. Hard gate stays.
- **Not completed** (run blows up, or its time series is unusable, e.g.
  pressure waves reflected from the new outlet visibly contaminate the
  lift): counts as neither; report it and give options. The setup is NOT
  changed and rerun without the owner's OK.
Also reported, not graded: the change in St, Cd and rms Cl from our domain
(sqT_re200/100_D40_a0) to theirs.

### Sohankar-domain test — RESULT (graded 2026-11-27 10:40, rule unchanged): FAIL → STOP, gate stays closed
Both runs completed cleanly: periodic lift, no visible outlet contamination
(figures/sqS_re*_D40_a0_forces.png).

| run | St | mean Cd | rms Cl | vs Sohankar (St / Cd / rms) |
|---|---|---|---|---|
| Re 200, their domain (sqS) | 0.1559 | 1.514 | 0.4814 | +3.9% / +3.5% / **+27.7% FAIL** |
| Re 200, our domain (sqT, for comparison) | 0.1587 | 1.533 | 0.4721 | +5.8% / +4.9% / +25.2% |
| Re 100, their domain (sqS) | 0.1493 | 1.513 | 0.2083 | +2.3% / +2.4% / **+36.2% FAIL** |
| Re 100, our domain (sqT, for comparison) | 0.1513 | 1.531 | 0.1985 | +3.6% / +3.6% / +29.7% |

**Verdict: FAIL** (rms lift outside 25% at both Re). By the pre-registered
rule, the corner treatment is treated as the problem. The hard gate stays
closed, and options go to the owner (SQUARE_OPTIONS.md).

Not graded: their domain moved St and Cd TOWARDS the reference (St within
5% at both Re now), but moved rms lift further AWAY (+2.5 and +6.5
percentage points).

## HARD GATE (owner, 2026-11-26)
**No main-study runs on any sharp-cornered shape (square, triangle,
D-section, crescent) until the square passes the Sohankar benchmark.** If
D60 does not fix it, the owner and I decide together before anything else
runs.

### Gate update (owner, 2026-11-27)
- The square is accepted under option (a), with ±30% lift/power
  uncertainty. **The Sohankar FAIL above stays on record.**
- **The gate is lifted for VALIDATION runs on cornered shapes only.**
  Main-study runs on cornered shapes stay closed until the owner opens them.
- Pre-registration for those runs: CORNERED_VALIDATION_PLAN.md.
