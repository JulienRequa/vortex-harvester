# DEVLOG

Full lab record: what was done, why, results, dates. Newest entries at the bottom.

---

## 2026-11-25 — Step 1: environment

Python 3.12.4 (Anaconda), numpy 1.26.4, scipy 1.13.1, matplotlib 3.8.4,
numba 0.59.1 already installed. Nothing installed. Machine: Apple M3, 8 cores,
8 GB RAM. `requirements.txt` pins these versions. Numba is used for the solver
because a pure-NumPy LBM step creates many temporary arrays and is several
times slower; Numba compiles the inner loop to machine code and can use all
CPU cores.

## 2026-11-25 — Step 2: repository setup

- `git init` (branch `main`), remote `origin` = the project's GitHub repo
  (nothing pushed).
- Local git identity uses the GitHub ID+username no-reply address format
  (same format as the other project repo; confirmed with `gh api user`).
- Created `src/`, `runs/` (gitignored), `figures/`, README, LICENSE (MIT),
  DEVLOG, PAPER_NOTES, VALIDATION_PLAN, `.gitignore`, `requirements.txt`.

## 2026-11-25 — Step 3: validation plan (pre-registered)

Wrote `VALIDATION_PLAN.md` with targets, acceptance bands, grid check,
domain/boundary settings, and analysis rules, and committed it before writing
or running any solver code. Choices made here (not given in the brief):
- Lattice inlet speed U = 0.08 (Mach 0.14). U = 0.05 would make τ = 0.515
  at Re 200 / D 20, too close to the 0.51 stability limit; 0.1 would raise
  compressibility error. 0.08 keeps every τ ≥ 0.524.
- Run length 350 t*, analysis window = last 200 t* (≥ 33 periods).
- Saturation check (2% Cl amplitude / 1% Cd between halves of the window).
- Re = 200 Cd band interpreted as 1.17–1.54 (10% below 1.3 to 10% above 1.4).
- Cl amplitude graded only at Re 100 (no target given for Re 200).
