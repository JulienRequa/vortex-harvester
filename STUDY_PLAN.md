# STUDY_PLAN (in progress; decisions recorded as the owner makes them)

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
   Any leak at a grid rules that grid out.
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
