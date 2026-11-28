# RESUME — project paused 2026-11-27 (owner), restart planned about late January

**Nothing is running or scheduled.** No new runs until the owner resumes
the project.

## 1. Method (current)
**v0.1.2**:
- D2Q9 lattice Boltzmann with **TRT** collision (Λ = 3/16);
- interpolated (Bouzidi) bounce-back; momentum-exchange forces;
- domain 40D × 20D, body 10D from the inlet, open top/bottom with
  absorbing layers; U = 0.08 (lattice units).
- Moving bodies use a moving reference frame with Guo forcing.
- Optional: convective outlet, and prescribed (forced) motion with a
  3-cycle ramp.

**Main-study method:** prescribed-motion energy maps (owner, 2026-11-27).
Cl is split into Cl_v (in phase with velocity, does work) and Cl_y (in
phase with displacement), giving E* = πA*Cl_v and C_P = πf*A*Cl_v. Free
vibration is used only as confirmation.
Equations: PRESCRIBED_MOTION_DRAFT.md.

Python environment: requirements.txt (numba, numpy, scipy, matplotlib;
pypdf was approved for reading papers).

## 2. Results so far and their status
| item | verdict | where |
|---|---|---|
| v0.1 / v0.1.1 / v0.1.2 circle benchmarks (St, Cd, lift) | v0.1.2 adopted | VALIDATION_PLAN.md |
| Lift grid study (circle) | lift converged at D40 (Re 100 and 200) | VALIDATION_PLAN.md |
| D30 adoption test | FAIL → D40 stays the power grid | VALIDATION_PLAN.md |
| v0.2 free vibration, m* 10, circle (lock-in onset/end) | PASS (see V02 plan for amendments) | V02_VALIDATION_PLAN.md |
| Settling calibration (m* 10–100) | "linear scaling" FAIL; measured b ≈ 1.0 (U* 6), 1.3 (U* 7) | V02_VALIDATION_PLAN.md, RUNTIME_ESTIMATE.md §7 |
| v0.3 prescribed-motion validation (circle, m* 10) | **FAIL** (T3 at U* 5.0: two wake states); T1 PASS under Amendment 1, T2 PASS, T3 PASS at U* 6, 7, 7.5 | V03_VALIDATION_PLAN.md |
| Square vs Sohankar 1998 (D40, D60, their domain) | **FAIL** (rms lift +25–36%). Accepted under option (a) with **±30% lift/power uncertainty** | VALIDATION_PLAN.md, SQUARE_OPTIONS.md, PAPER_NOTES.md |
| Rule audit | 84/92 as intended; 5 fixes approved for future tests | RULE_AUDIT.md |
| Crescent geometry (Terrington et al. 2025, OpUM_P) | adopted (camber typo reading; orientation inferred) | CRESCENT_SPEC.md |
| Crescent leak count (geometry only) | leaks at tips on every grid; leak rule replaced by a flow rule | CRESCENT_SPEC.md §6 |

Paper-worthy findings: PAPER_NOTES.md. Full log: DEVLOG.md.

## 3. Mid-way: test (b), V03 Amendment 2 (air-like-m* hypothesis)
- Pre-registered and committed (38bbe81) before the first run.
- Grader: `src/report_v03b.py`.
- **Not graded; no result opened.** At the pause, only each run's
  "settled" flag was read, to list the pre-registered extensions below.
- 16 of 21 runs done; 2 stopped at a checkpoint (resume automatically);
  3 not started.

| status | runs |
|---|---|
| done, settled | U5 A0.3, A0.6; U6 all 7; U7 A0.05 |
| done, NOT settled → extend once to 400 t* (pre-registered) | U5 A0.05, 0.1, 0.2, 0.4, 0.5; U7 A0.1 (in `queues/v03b_extend.txt`) |
| stopped at checkpoint step 10 000 of 62 500 (resumes) | U7 A0.2, A0.3 |
| not started | U7 A0.4, 0.5, 0.6 |

Remaining machine time: about 1.5 h with 2 jobs.

## 4. Approved but NOT started ("pending, approved")
All pre-registered in CORNERED_VALIDATION_PLAN.md, committed before any
run.
- **Crescent grid check** (§2): fixed crescent, 0°, Re 100, D40/D60/D80,
  350 t*; about 6.5 h. Grader `src/report_crescent_grid.py`. Queues
  `queues/cornered_crescent_a.txt`, `queues/cornered_crescent_b.txt`
  (the b queue also holds the square D80 unshifted run).
- **Square D80 check** (§3): Re 200, unshifted + shifted half a cell; about
  8.4 h. It can only RAISE the ±30% uncertainty. Grader
  `src/report_square_d80.py`. Queues `queues/cornered_crescent_b.txt` (2nd
  line) and `queues/cornered_square_d80.txt`.
- **D-section fixed-body benchmark** (§1): approved in principle, **blocked**:
  - no readable, citable Re 100 reference value has been found;
  - the shape is not coded yet;
  - its orientation is not decided.
- **Rule-audit fixes 2, 5, 6:** written and tested (they only add new
  fields; old fields unchanged on 10 past runs). Saved as
  `patches/audit_fixes_2_5_6.patch`, **not applied**, because test (b) uses
  the files it changes. Apply only AFTER test (b) is graded.
  Fixes 3 and 4 are already in (`src/rules.py`).

## 5. Pending owner decisions / open questions
1. **D-section:**
   - a benchmark source: e.g. a library copy of Chen et al. 2022, JFM 941
     A52, doi:10.1017/jfm.2022.314, or another citable value;
   - orientation: flat face upstream ("D-section" in Chen et al.) or
     downstream ("reversed D").
2. **After test (b):**
   - if PASS: whether to go ahead with circle maps at air-like m*;
   - if FAIL: options.
3. **Main-study gate for cornered shapes:** opens only on the owner's word
   (validation runs only so far).
4. **STUDY_PLAN.md** draft review, after the D-section and crescent checks.
5. **v0.3 option (c)** (branch-following maps for two-state regions): only
   if the two-state flag fires in the study.
6. **Raw data backup:** `runs/` (3.2 GB) is NOT in git and exists only on
   this Mac (see the disk report in DEVLOG, 2026-11-27 "paused").

## 6. Exact restart steps (open a terminal in the project folder first)
Check that nothing is running and the record is current:
```bash
git status && tail -5 runs/queue.log
```
1. Finish test (b): two job streams, at most 2 jobs at once. Each command
   resumes or starts its runs and analyses them.
```bash
nohup caffeinate -i bash src/run_queue_v3.sh queues/resume_v03b_a.txt >/dev/null 2>&1 &
```
```bash
nohup caffeinate -i bash src/run_queue_v3.sh queues/resume_v03b_b.txt >/dev/null 2>&1 &
```
2. When both finish (`tail runs/queue.log`), find any of the 5 U* 7 runs
   that came out unsettled and add them to `queues/v03b_extend.txt`
   (same line with `--tstar 400`):
```bash
grep -l '"settled": false' figures/fa20_U7.0_A0.[2-6]_forced.json
```
   Then run the extensions (split into two files if you want 2 streams):
```bash
nohup caffeinate -i bash src/run_queue_v3.sh queues/v03b_extend.txt >/dev/null 2>&1 &
```
3. Grade test (b) with the committed grader. Record the result in
   V03_VALIDATION_PLAN.md (Amendment 2), PAPER_NOTES.md and DEVLOG.md,
   then commit and report to the owner:
```bash
python src/report_v03b.py
```
4. Apply the approved audit fixes 2/5/6 (future tests only), check that
   old fields don't change, and commit:
```bash
git apply patches/audit_fixes_2_5_6.patch
```
5. Crescent grid check + square D80 (only with the owner's go-ahead to
   resume runs):
```bash
nohup caffeinate -i bash src/run_queue_v3.sh queues/cornered_crescent_a.txt >/dev/null 2>&1 &
```
```bash
nohup caffeinate -i bash src/run_queue_v3.sh queues/cornered_crescent_b.txt >/dev/null 2>&1 &
```
   When the first of these finishes, start the last square run:
```bash
nohup caffeinate -i bash src/run_queue_v3.sh queues/cornered_square_d80.txt >/dev/null 2>&1 &
```
   Grade:
```bash
python src/report_crescent_grid.py && python src/report_square_d80.py
```

**Standing rules** (unchanged):
- pre-register before running; never change criteria after seeing results;
- commit after every step;
- ask before installing, deleting or pushing;
- at most 2 jobs, under caffeinate;
- no personal info in files;
- never edit a queue script while a queue is running it.
