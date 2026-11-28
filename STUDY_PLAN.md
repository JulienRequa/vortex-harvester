# STUDY_PLAN (in progress; decisions recorded as the owner makes them)

**PAUSED 2026-11-27** (owner) until about late January. See RESUME.md. The
crescent grid check, square D80 check and D-section benchmark are "pending,
approved" (CORNERED_VALIDATION_PLAN.md).

Nothing here authorises a main-study run by itself. The hard gate
(VALIDATION_PLAN.md) still applies to every sharp-cornered shape.

## Decided so far
- **Method (2026-11-27):** prescribed-motion energy maps
  (PRESCRIBED_MOTION_DRAFT.md); free vibration only as confirmation.
  Validation: V03_VALIDATION_PLAN.md. Circle only until the square passes.
- **Grids and Re (2026-11-27, not final):** D40 maps with pre-registered
  D60 spot checks; Re 100 full maps plus a reduced Re 200 map. Runtime:
  RUNTIME_ESTIMATE.md §6.
- **Shapes (owner, 2026-11-27): circle, square, D-section, crescent.**
  The triangle is dropped from the main study (possible later step).
  **Reason:** Terrington, Thompson & Hourigan (2025, J. Fluid Mech. 1024,
  A48) found a crescent to be the optimal shape at Re = 100 with a
  water-like mass ratio. Our question is whether it still performs best
  at air-like m*.
  - The crescent has thin, sharp tips, so **the hard gate applies to it**.
  - No crescent runs yet.
  - Geometry from the paper, with what could not be confirmed:
    CRESCENT_SPEC.md (2026-11-27). Awaiting the owner on: which optimum,
    the Eq. (2.13) reading, and the orientation inference.

- **Square (owner, 2026-11-27): accepted with ±30% lift/power
  uncertainty** (PAPER_NOTES.md; the Sohankar FAIL stays on record). A D80
  check may raise this, never lower it (CORNERED_VALIDATION_PLAN.md §3).
- **Ranking rule (owner, 2026-11-27):** no ranking claim between two
  shapes unless |P1 − P2| exceeds the combined error bars (e1 + e2).
- **Gate (owner, 2026-11-27):** lifted for VALIDATION runs on cornered
  shapes only; main-study runs on cornered shapes stay closed.
- **Crescent geometry (owner, 2026-11-27): adopted.**
  - OpUM_P;
  - y_c ∈ [−0.5, 0.5] with camber β(1 − 4y_c²) (labelled "typo per the
    printed range");
  - hollow side upstream (labelled "orientation inferred").
- **Crescent grid rule (owner, 2026-11-27)** replaces the leak rule:
  fixed-body runs at 0°, Re 100, on D40, D60 and D80. The crescent's grid
  is the smallest grid whose St, Cd and rms lift are within 5% of the
  next finer grid. Pre-registered in CORNERED_VALIDATION_PLAN.md §2.
- **D-section:** a fixed-body Re 100 benchmark is wanted, but no readable,
  citable reference value has been found yet (CORNERED_VALIDATION_PLAN.md
  §1). Orientation not yet decided.
- **Two-state flag (owner, 2026-11-27; draft rule, part of the method):**
  on every map slice (one f*, amplitudes in order), a pair of neighbouring
  points is **flagged** if mean Cd differs by more than **0.25** or Cl_y
  by more than **0.75** between them.
  - The amplitude interval between a flagged pair is a possible two-state
    (hysteresis) region, like v0.3 U* 5.0 between A* 0.5 and 0.6.
  - **No power from a flagged region is reported until a free-vibration
    run confirms it**: a run at that U* with the study's m*, starting from
    rest, whose amplitude and frequency must agree with the map's
    prediction (criteria pre-registered with the study maps).
  - Where the thresholds come from (disclosed): set from the v0.3 maps.
    The largest ordinary step between neighbours (A* spacing 0.1) was
    0.14 in Cd and 0.47 in Cl_y. The known jump was 0.54 and 1.72.
    The thresholds sit between the two. They apply as written to maps
    with A* spacing ≤ 0.1; for coarser spacing they need re-deriving
    before the maps are run.
  - Coded as `two_state_flags` in src/report_v03b.py (reused by the study
    grader).

## Proposed (not adopted): crescent tip-resolution check
The optimal crescents are about 0.05 D thick (AR ≈ 20), i.e. about 2 cells
at D40. A tip-resolution check would be pre-registered before any crescent
run, and only after the hard gate is lifted:
1. **Geometry check, no flow (cheap):** at D40, D60 and D80 count
   - links that cross the body between two fluid nodes ("leaks"), which
     must be 0;
   - wall links whose interpolation partner is missing (fallback to plain
     bounce-back);
   - the minimum number of solid cells across the thickness.
   Any leak at a grid rules that grid out. **[Replaced by the owner's flow
   rule, 2026-11-27; see "Decided so far".]**
   **[2026-11-27, after the geometry check: this rule is unattainable.]**
   The tips taper to zero thickness, so leaks exist at D40, D60 and D80
   (CRESCENT_SPEC.md §6). The rule as written stays visible; a replacement
   is for the owner to decide.
2. **Fixed body, 0°, Re 100 (and Re 200), 350 t*:** St, mean Cd, rms Cl
   on D40, D60, D80, plus the half-cell shift test on the finest grid.
   The tolerance and the "converged grid" rule would be the same 2% lift
   rule used for the circle grid study.
3. **One forced (prescribed-motion) point** at a large-amplitude, power-
   relevant (A*, f*) on the same grids. Its Cl_v sets the grid for the
   crescent's map, because power is what we report.
Expected outcome, stated now: D40 probably fails for this shape; the
crescent may need D80 or more, which would change the runtime
(RUNTIME_ESTIMATE.md §6) and is a decision for the owner.

## Proposed (not adopted): reduced crescent map IF the flow check says D80
Cost at D80: 10 000·D³ = 5.1e9 cell updates per t*, i.e. 43 s per t* at 120
MLUPS. One 250 t* map point ≈ 3.0 h (3.4 h with the 15% speed margin); one
350 t* fixed run ≈ 4.2 h. Memory ≈ 1 GB per job (fine for 2 jobs).

| option | contents | machine time |
|---|---|---|
| R1: reduced D80 map, Re 100 | U* = 6, 8, 10, 12 × A* = 0.25, 0.5, 0.75, 1.0 (16 points), plus 2 fixed D80 runs (0°, Re 100) | 47 + 8 = **55 h** (63 h with margin) |
| R2: D40 map + D80 correction | full D40 crescent map, Re 100 (60 points, 22 h), plus 8 D80 points at the D40 map's best-power region to measure the D40 → D80 change (24 h) | **46 h** (53 h with margin) |
| (current plan, for comparison) | D40 map + 6 D60 spot checks at Re 100 | 30 h |

- U* = 6, 8, 10 are the paper's design speeds for OpUM_P (Table 6). 12
  extends towards galloping. A* up to 1.0, because the paper reports
  combined VIV and galloping for these shapes.
- **Either option adds 16–25 h to the 4-shape total** (RUNTIME_ESTIMATE.md
  §6: 234–249 h → about 255–275 h with margin, still inside the ~336 h
  break).
- I would choose R2: it keeps the full map, and the D80 points measure the
  grid error exactly where the power is.
- Re 200 for the crescent is not included in either.
