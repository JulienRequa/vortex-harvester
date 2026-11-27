# Prescribed-motion energy maps for the main study (ADOPTED 2026-11-27; originally a draft)

Status: ADOPTED by the owner 2026-11-27 as the main-study method (circle only
until the square passes). Validation: V03_VALIDATION_PLAN.md. Originally a draft, 2026-11-26. Nothing here had been
coded or run. It feeds STUDY_PLAN.

## 1. Idea in plain words

Instead of letting each body find its own motion on a spring (which at
air-like mass ratios takes thousands of t* to settle; see RUNTIME_ESTIMATE.md),
we **move the body ourselves**, up and down as a sine wave with a chosen
amplitude and frequency, and measure the lift force. From one such run we learn:
- how much energy the flow puts into the motion per cycle (if positive,
  a spring-mounted body at that amplitude and frequency would grow; if
  negative, it would shrink; the zero line is where it settles), and
- how much the flow acts like extra mass or extra stiffness, which sets
  the frequency the body would actually oscillate at.

The flow only "sees" the body's motion, not its mass or spring. So one
table of runs (an **energy map** over amplitude × frequency) predicts the
response at **any** mass ratio and damping by solving two short equations.
This is the method of Menon & Mittal 2021 (§2.3) and the papers they cite
(Morse & Williamson 2009; Kumar, Navrose & Mittal 2016; Menon & Mittal 2019).

## 2. The equations (derived here, to be checked in code tests)

Dimensionless displacement y* = y/D, time t* = tU/D, prescribed motion
y* = A*·sin(2π f* t*). Split the measured lift over whole cycles:

    Cl(t*) ≈ Cl_v·cos(2π f* t*) + Cl_y·sin(2π f* t*)   (+ higher harmonics)

Cl_v is the part in step with the **velocity** (it does work). Cl_y is the
part in step with the **displacement** (it shifts the frequency).

- Energy per cycle (Menon & Mittal Eq. 2.4): E* = ∮ Cl·ẏ* dt* = π·A*·Cl_v
- Mean fluid power coefficient: C_P = P̄ / (½ρU³D) = π·f*·A*·Cl_v

The spring-mounted body, in the same units (m* = 2m/(ρD²), U* = U/(f_n D)):

    m*·ÿ* + (4π ζ m*/U*)·ẏ* + m*(2π/U*)²·y* = Cl

Putting in the sine motion gives two conditions for a steady oscillation:

1. **Energy balance** (the damper removes what the flow puts in):
   Cl_v(A*, f*) = 8π²·ζ·m*·f*·A* / U*
2. **Frequency:** Cl_y(A*, f*) = m*·A*·[(2π/U*)² − (2π f*)²], i.e.
   f* = (1/U*)·√(1 − Cl_y·U*² / (4π² m* A*))

Harvested power = damper power = C_P = π f* A* Cl_v (from the map).
A solution is **stable** if the energy surplus falls as amplitude rises
(d/dA* of [Cl_v − 8π²ζm*f*A*/U*] < 0).

**Why this suits air-like m\*:** for m* in the hundreds the correction in
(2) is tiny, so f* ≈ 1/U*. The map's frequency axis then *is* the flow-speed
axis. At each flow speed the best harvestable power is the largest
π f* A* Cl_v along that column of the map. m* only sets the damping ζ
needed to sit there (ζ = Cl_v U* / (8π² m* f* A*), small for large m*).
In the sine-motion approximation, **the power ranking of shapes does not
depend on m\***, only on the map. m* still matters for how long it takes to
get there and for which branch is reached from rest (hysteresis), which is
why free-vibration confirmation runs remain (Section 5).

**Link to research question 2 (quasi-steady model):** at low frequency
(large U*, slow motion) the flow should behave quasi-steadily. The map's
low-f* columns can be compared directly with the quasi-steady prediction
built from the fixed-body small-angle runs, which shows *where in flow
speed* the quasi-steady model stops working.

**Limitations (stated up front):** real motion is not a perfect sine,
especially at small amplitude near the lock-in edges, where beating with
the natural shedding occurs (Menon & Mittal §3.2, Fig. 6). One frequency
only (no galloping + VIV mixing). Multiple zero-energy solutions mean
hysteresis; the map shows them but not which one a body reaches.

## 3. The maps

**Amplitude** A*: 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.7 (circle);
add 1.0 and 1.5 for cornered shapes (galloping amplitudes can exceed 1D).
**Flow speed** U* (sets f* = 1/U*): circle 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5,
8, 9 (VIV range); cornered shapes 4, 5, 6, 7, 8, 10, 12, 15, 20 (VIV plus
galloping range).

**Mach limit:** the body's peak speed relative to U is 2π f* A* = 2πA*/U*.
Our runs already reach local Mach ≈ 0.27 at A* ≈ 0.5. To keep the lattice
Mach number acceptable, points with 2πA*/U* > 0.6 are skipped (they are
also physically irrelevant: large amplitude at low flow speed). This trims
the grid to about **55–60 points per shape per Re**.

**Run length per point:** a smooth start (amplitude ramped in over 3
cycles), then run until the cycle-averaged Cl_v changes by < 1% between
the last two 5-cycle blocks; analysed over at least 10 whole cycles.
Typical: 200 t* (f* = 0.2) to 350 t* (f* = 0.05). Planning value: **250 t***.

## 4. Validation (to be pre-registered before any map run)

1. **Code tests:**
   - At tiny amplitude (A* = 0.01) a forced run reproduces the fixed-body
     St and Cd (within 0.5%, as the zero-motion check).
   - **Replay test:** force the circle with the exact amplitude and frequency
     that the free-vibration run at m* = 10, U* = 6.0 reached (A* = 0.468,
     D20). With ζ = 0 the prediction is Cl_v ≈ 0, and Cl_y must give back
     the observed frequency. Repeat at U* 5.0 and 7.0.
2. **Self-consistency, circle, D20 (cheap):** a small map at U* = 5, 6,
   7, 7.5 × 8 amplitudes (32 points, ≈ 1.5 h). The zero-energy amplitudes
   must match our own coarse free-vibration sweep at m* = 10 (amplitude
   within 10% or 0.03 absolute; frequency within 2%). This tests the
   method itself, on the same grid.
3. **Against the literature:** Menon & Mittal 2021 Fig. 6(a) is an energy
   map at U* = 7.5 (A* from 0 to 0.5, cylinders of aspect ratio 1.0–1.25;
   AR = 1.0 is our circle). Their zero-energy amplitude for AR = 1 should
   match their free-vibration amplitude at U* = 7.5, and ours should match
   theirs. **Caveat:** the numbers are only in a figure, which the
   extracted text cannot read. The full forced-oscillation maps of Kumar,
   Navrose & Mittal (2016, Re 100) would be a better target, but I have
   not obtained or checked that paper.
4. **Free-vibration confirmation at m\* = 50–100** (Section 5).

## 5. Free-vibration confirmation runs

Two per shape: at the map's predicted best-power point and at one point
near the end of the predicted response range, using the ζ the map says is
needed. **Pass (to be pre-registered):** amplitude within 10%, frequency
within 2%, harvested C_P within 20% of the map's prediction.
To keep run time down: same grid as the map (the test is of the method,
not the grid), start from a small kick at the predicted amplitude (stated
as such, since it selects a branch), and m* = 50 rather than 100 unless
the settling calibration shows 100 is affordable.

## 6. Code needed (estimate: about 1 day including tests)

1. `run_fixed.py`: a prescribed-motion mode (`--forced-A`, `--forced-Ustar`).
   The moving frame already takes y, ẏ, ÿ each step; here they come from
   the sine formula (with the 3-cycle ramp) instead of the spring solver.
   ~40 lines.
2. `analyze_forced.py`: Cl_v, Cl_y, E*, C_P over whole cycles; block
   settling check; harmonic content reported. ~100 lines.
3. `energy_map.py`: build the map per shape and Re, interpolate, solve the
   two conditions for (A*, f*) at any (m*, ζ, U*), flag stability and
   multiple solutions, predict power and the optimal ζ. ~150 lines.
4. Tests in Section 4.1.

## 7. Runtime (planning speed 120 MLUPS total; 250 t* per point)

Per point: D20 3 min, D30 9 min, **D40 22 min, D60 75 min**.

| scenario | points | grid | machine time |
|---|---|---|---|
| Method validation (Section 4.2), circle | 32 | D20 | 1.5 h |
| Circle map, Re 100 | 60 | D40 | 22 h |
| 4 cornered shapes, Re 100, full maps | 240 | D60 | 300 h |
| 4 cornered shapes, Re 100: maps on D40 + 6 D60 spot checks per shape | 240 + 24 | D40 + D60 | 88 + 30 = 118 h |
| Same, 2 cornered shapes only | 120 + 12 | D40 + D60 | 59 h |
| Each extra Re (e.g. 200) | ×2 of the above | | |
| Free-vibration confirmations, 2 per shape, m* = 50, D40 | 10 | D40 | ≈ 7–25 h (extrapolated; the settling calibration will replace this) |

Fixed-body runs for the quasi-steady model come on top (RUNTIME_ESTIMATE.md
§3: about 75 h with cornered shapes on D60).

**Reading:** with all five shapes on full D60 maps, one Re alone takes
roughly the whole winter break. The "maps on D40, D60 spot checks" scenario
(about 120 h + 22 h circle + 7–25 h confirmations ≈ 150–170 h for Re 100)
fits with room for one problem. That only works if the spot checks show a
small, consistent D40 to D60 difference, a rule that would need to be
pre-registered. Whether cornered shapes need D60 at all depends on tonight's
square D60 test, and the **hard gate** applies: no cornered-shape study
runs until the square passes the Sohankar benchmark.

## 8. Decisions for the owner

1. Adopt energy maps as the main power method (free vibration as
   confirmation only)?
2. How many shapes and Re values for the break (this sets the runtime)?
3. If cornered shapes need D60: full D60 maps, or D40 maps with
   pre-registered D60 spot checks?
4. Approve the method-validation step (Section 4.1–4.2) as the first runs
   after the code is written?
