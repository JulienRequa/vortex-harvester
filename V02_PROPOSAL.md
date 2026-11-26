# V02 proposal — spring-mounted circular cylinder (transverse motion only)

Status: **PROPOSAL, planning only. No code written yet.** Needs approval
before implementation. 2026-11-25.

## 0. The physics in one paragraph

The cylinder sits on a spring (stiffness k) and a damper (damping c), and can
only move up and down (y). Its motion obeys Newton's second law:

    m·ÿ + c·ẏ + k·y = F_y(t)        (F_y = lift force from the fluid, per unit span)

The fluid force comes from the LBM (momentum exchange, as now). Each time step
we: (1) compute F_y, (2) advance y and ẏ with this equation, (3) tell the LBM
the body's new position/velocity. The damper c stands in for the
**harvester**. In a real device, a magnet-coil or piezo element takes energy
out of the motion, which acts like damping. So the energy the damper removes
is the energy we could harvest.

Dimensionless groups (definitions to be fixed in the V02 validation plan):
- mass ratio m* = m / (ρ·πD²/4) (body mass ÷ mass of fluid it displaces; this
  is the convention used in most low-Re VIV papers, e.g. Brahmini Priya et al.
  2022 below)
- reduced velocity U* = U / (f_n·D), f_n = (1/2π)·√(k/m) (natural frequency
  in vacuum)
- damping ratio ζ = c / (2√(k·m))

## 1. How to make the body move in the LBM: three options

### Option A — Moving reference frame ("ride along with the cylinder")

**Plain language.** Instead of moving the cylinder through the grid, we
move the grid with the cylinder. In the cylinder's frame the body never moves.
The oncoming air instead arrives at an angle: (U, −ẏ) instead of (U, 0).
Because the frame is accelerating, every fluid node also gets a small
"fictitious" push, −ÿ (the same effect that pushes you back into your seat
when a car accelerates). It is applied as a uniform body force (standard
Guo forcing scheme in LBM).

**Pros**
- The solid mask never changes, so there are no nodes switching between solid
  and fluid, hence **no force spikes/noise**. That matters because harvested
  power depends on ẏ², and noise makes it worse.
- **Exactly the same discretisation as the fixed-body runs** that will feed
  the quasi-steady model. The comparison "quasi-steady model vs full FSI"
  (the paper's second question) then tests the physics, not two different
  numerical methods. The inflow angle (U, −ẏ) is also exactly the geometry
  that the quasi-steady model assumes.
- Cheapest: about +5–10% cost per step (forcing term, boundary update).
- Straightforward to validate: forces stay on the momentum-exchange code
  that already passed validation.

**Cons**
- Works for **one rigid body, translation only**. (Rotation would add
  centrifugal and Coriolis terms. Two bodies moving differently are
  impossible.) That fits the current project scope (transverse only), but
  not, e.g., two harvesters in tandem.
- The top/bottom free-slip walls would move with the body, which is not
  physical. They must be replaced by **far-field boundaries** (inflow
  (U, −ẏ) plus absorbing layers top and bottom). So the fixed-body set-up
  changes slightly, and one fixed-cylinder check per Re must be repeated with
  the new boundaries (≈ 30 min fine grid each). Confinement then mimics open
  air rather than a 5%-blockage channel. That is arguably better for the
  paper, but the box-fan tunnel comparison then needs a separate blockage note.
- The boundary conditions change every step (they depend on ẏ). Easy to
  code, but one more thing to get right.

### Option B — Moving mask with interpolated bounce-back ("move the cylinder through a fixed grid")

**Plain language.** Keep the grid and walls fixed and re-draw the solid mask
at the body's new position every step. Bounce-back is upgraded to account for
(a) the wall moving (Ladd's moving-wall correction) and (b) the true wall
position between nodes (Bouzidi interpolation), so the circle is not
just a staircase. When a solid node becomes fluid as the body moves away,
it must be "refilled" with sensible values (e.g. extrapolated from
neighbours).

**Pros**
- Physically the most direct: the walls stay fixed, so the channel/tunnel
  geometry is exactly modelled. Works for any motion (rotation, several
  bodies) later.
- Sharp interface; this is the standard choice in many LBM-FSI papers.

**Cons**
- **Force noise.** Each time a node switches between solid and fluid, the
  force jumps. Mitigations exist (Galilean-invariant momentum exchange,
  smoothing), but at an air-like mass ratio the body moves very little per
  step, so mask changes are rare and lumpy. The noise lands directly in
  F_y, and hence in the power.
- Fixed-body runs (staircase or Bouzidi) and moving runs would use different
  wall treatments. That muddies the quasi-steady comparison unless the fixed
  runs are redone with the same interpolated walls.
- Most code: interpolated bounce-back, refilling, a moving-wall term,
  re-validation. Roughly 2–3× the work of Option A.

### Option C — Immersed boundary method (IB-LBM)

**Plain language.** No solid mask at all. The body's surface is a ring of
marker points. At each step we work out what force the markers must apply
to the nearby fluid so that the fluid at the surface moves with the body.
That force is spread to grid nodes over ~2 cells with a smooth
"delta function".

**Pros**
- Smooth forces (no switching nodes). Any shape (crescent!) and any motion
  are easy to set up by placing markers.
- Common in FSI literature (many published VIV benchmarks use IB).

**Cons**
- The wall is **smeared over ~2 cells**. With D = 40 cells that is a
  noticeable fraction of the body. Sharp corners (square, triangle,
  D-section edges, crescent tips) are rounded, and corners are exactly
  where galloping shapes separate the flow. This is the biggest risk for this
  project's shape comparison.
- Some flow leaks through the surface unless iterated (multi-direct forcing).
  A rigid body also needs the "internal fluid mass" correction.
- A new force method, so the fixed-body validation must be redone.

### Recommendation: **Option A (moving reference frame)**

Reasons: (1) no force noise, which is important when power ∝ ẏ²; (2) the
FSI and quasi-steady runs use the same body discretisation, which makes
the paper's second research question a clean comparison; (3) least new code,
on top of an already-validated force method; (4) transverse-only, single-body
motion is exactly the current scope. The main cost is switching top/bottom
to far-field boundaries and re-checking the fixed cylinder with them. If the
project later needs rotation, several bodies, or fixed tunnel walls,
Option B is the upgrade path.

Coupling scheme: explicit (use the force from the current step to advance
the body). It is stable for heavy bodies (air-like m* in the hundreds). For
the low-m* benchmark (m* = 10) it is also normally stable in LBM, because
the LBM time step is tiny, but this is checked (rerun with half the
time-step-equivalent, i.e. finer grid, and compare).

## 2. Validation target (checked BEFORE any air-like mass-ratio runs)

**Case:** Re = 100 fixed, m* = 10, ζ = 0 (no damping), transverse only.
Sweep U* from 3 to 10 by changing the spring stiffness k, which keeps Re
fixed. This is a standard 2D low-Re benchmark.

**What the literature says (sources I could verify text from):**

| Source | What it gives |
|---|---|
| Cheng, Lien & Dowell (2024), arXiv:2406.04538, Sec. 2.3 & Fig. 2 (Re = 100, m* = 10, ζ = 0; compares CFD data of Singh & Mittal 2005 and Zhang et al.) | text: "Ymax/D exhibits a rapid increase around Ur ≈ 4.6 and then decreases slowly as Ur increases" (**lock-in onset U* ≈ 4.6**) |
| Prasanth & Mittal (2008), JFM 594, 463–491, doi:10.1017/S0022112007009202 | m* = 10, 60 < Re < 200 (Re varies with U*, so not exactly our case); only "initial" and "lower" branches at low Re |
| Prasanth & Mittal (2008), companion paper on blockage, Int. J. Numer. Meth. Fluids | abstract: peak transverse amplitude "same for all blockage (~0.6D)" at m* = 10 |
| Shiels, Leonard & Roshko (2001), J. Fluids Struct. 15, 3–21 | Re = 100, limiting case m = c = k = 0: A/D = 0.47, f·D/U = 0.156 |
| Singh & Mittal (2005), J. Fluids Struct. 20(8), 1085–1104 | the primary Re = 100 data used by Cheng et al. **Not yet read**: values to be taken from it |

**Proposed provisional acceptance criteria** (to be confirmed against the
full text of Singh & Mittal 2005 and Prasanth & Mittal 2008 before the V02
validation plan is frozen):
1. Lock-in onset (jump in amplitude) at U* between **4.3 and 5.0**.
2. Peak amplitude A_max/D between **0.50 and 0.65** (literature value ≈ 0.6D).
   Here A_max = mean of the positive peaks in the steady state, which matches
   the "mean half peak-to-peak" definition used by e.g. Brahmini Priya et al.
   2022 (arXiv:2212.01631).
3. Within lock-in, the body's oscillation frequency stays close to f_n
   (|f/f_n − 1| < 0.1) instead of following the fixed-cylinder Strouhal
   frequency.
4. Outside lock-in at high U*, amplitude drops below 0.1D.

**Limitation I want to flag honestly:** I could not read the full PDFs in
this session, because no PDF text tool is installed and I did not install
one. The bands above therefore come from secondary statements (an abstract
and other papers' summaries of the benchmark). The exact lock-in end U*
(other papers summarise it as ≈ 8, unverified) and the exact peak value need
checking against the original tables/figures. Two ways forward: you get the
PDFs (school library or Google Scholar) and we read the figures together,
or you approve installing a PDF-text tool (e.g. `poppler`).

A useful bonus check at **air-like** m* is the published observation that
higher m* narrows the lock-in range. That one is qualitative only.

### 2b. Benchmark confirmation attempt — 2026-11-26 (after installing pypdf)

**Could not confirm from the two requested primary sources.** Singh & Mittal
(2005, JFS 20, 1085–1104, doi:10.1016/j.jfluidstructs.2005.05.011) and
Prasanth & Mittal (2008, JFM 594, 463–491, doi:10.1017/S0022112007009202) are
paywalled. The author's homepage links only to the DOIs, and the Indian
Academy of Sciences repository lists the 2005 paper with "full text not
available". **Someone with library access needs to get these two PDFs.**

What I could confirm from full text read with pypdf (PDF text treated as data):

| Source (full text read) | Setup | Confirmed |
|---|---|---|
| Menon & Mittal (2021), JFM 907, A37, doi:10.1017/jfm.2020.854 (arXiv:2006.11649) | Re = 100 fixed, ζ = 0 ("zero structural damping"), m* = 10, U* varied by stiffness; f_n in vacuum | Circle still in the lower branch (locked in) at U* = 7.5; "U* = 8.0 ... lies beyond the lower branch (the so-called desynchronization regime)" → **lock-in ends between U* = 7.5 and 8.0**. Lock-in start and peak amplitude only appear in a figure (Fig. 5a) I could not render. |
| Cheng, Lien & Dowell (2024), arXiv:2406.04538 (HTML text) | Re = 100, m* = 10, ζ = 0, compared with Singh & Mittal 2005 | "rapid increase around Ur ≈ 4.6" → **lock-in starts at U* ≈ 4.6** |
| Pigazzini et al. (2019), J. Mar. Sci. Tech. 24, 1078–1091 | Re ~10⁴ (not our case) | Quotes Bahmani & Akbari: at Re ~10² and m* ~10², amplitude "always upwardly bounded by the conventional value of 0.6". Useful context for air-like m*. |

Still from abstracts only (not full text): peak ≈ 0.6D at m* = 10 (Prasanth
& Mittal 2008 blockage paper); a citing paper summarises Singh & Mittal 2005
as lock-in over "U* ≈ 5–8" (secondhand).

**Mass-ratio definition warning.** Menon & Mittal define m* = 2m/(ρD²) in
their Eq. 2.3 but write m* = m/ρD² in their appendix. Cheng et al. use
μ = m/(ρD²) (with added mass inside m). Brahmini Priya et al. use 4m/(πρD²).
These conventions differ by up to a factor of ~2.5 in actual mass, and at
low m* the lock-in range depends on mass. **The exact convention of Singh &
Mittal 2005 must be checked before the V02 validation plan is frozen**, or
the benchmark could be run at the wrong mass.

Provisional bands (if the PDFs cannot be obtained): onset 4.3–5.0, end
7.5–8.5, peak A/D 0.50–0.65, with m* = 10 in the definition of whichever
source the bands are taken from.

## 3. How harvested power is measured

The damper force is c·ẏ, so the instantaneous power it absorbs is
P(t) = c·ẏ². Mean harvested power (per unit span) over N full steady-state
oscillation cycles:

    P̄ = (1/T) ∫ c·ẏ(t)² dt

Reported dimensionlessly as a **power coefficient**:

    C_P = P̄ / (½ ρ U³ D)

(harvested power ÷ kinetic energy flux of the wind through the body's
frontal area, so C_P is an efficiency). Sanity check: energy
balance. Over whole cycles, the mean of F_y·ẏ (power the fluid puts into the
body) must equal P̄ (power the damper takes out), within ~1%. Any mismatch
flags a numerical problem.

Analysis rules (to be pre-registered): discard the start-up transient until
the amplitude envelope changes < 1% per 10 cycles; average over ≥ 20 cycles.
The damping ζ is swept (e.g. 0.001–0.1) because the best harvester damping
is different for each shape and wind speed. For each shape and speed we
report the maximum C_P over ζ.

## 4. Runtime estimates (from measured speeds on this machine)

Measured: coarse ≈ 0.4 s per t*, fine ≈ 5.1 s per t*. Assumed +15%
for Option A (forcing and boundary updates).

| Task | Runs | Length | Coarse (D=20) | Fine (D=40) |
|---|---|---|---|---|
| Re-check fixed cylinder with far-field top/bottom | 2 (Re 100, 200) | 350 t* | 6 min | ≈ 1.2 h |
| Low-m* benchmark sweep (m* = 10, U* = 3–10, step 0.5) | 15 | ~500 t* (low m* settles fast) | ≈ 1 h | ≈ 12 h |
| One air-like run (m* ~ 200), one U*, one ζ | 1 | ~1500–4000 t* (growth time ∝ m*) | 12–30 min | 2.5–6.5 h |

Plan: run the benchmark sweep on the coarse grid first (1 h) to locate the
lock-in range, then fine-grid runs at ~6 key U* values (≈ 5 h overnight).

Air-like runs: the ζ sweep multiplies the count. To keep it affordable, I
propose using the **quasi-steady model to pick promising (U*, ζ) points**, then
spot-checking with full FSI. This also directly tests the model, which is
research question 2.

## 5. Proposed V02 steps (each committed separately)

1. V02_VALIDATION_PLAN.md (pre-registered, after you confirm benchmark numbers).
2. Implement Option A + structural solver; unit-test the spring-damper
   integrator on its own (free decay in vacuum must match the exact solution).
3. Fixed-cylinder re-check with far-field boundaries.
4. Low-m* benchmark sweep → PASS/FAIL.
5. Only then: first air-like mass-ratio runs.
