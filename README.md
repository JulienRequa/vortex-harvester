# vortex-harvester

Simulations of small flow-induced-vibration energy harvesters in gentle airflow.

## Research question

At laminar Reynolds numbers (Re ≈ 100–250), how do **circle, square, D-section,
and triangle** cylinders mounted on springs, at **air-like mass ratios**
(hundreds, not the water-like ~2–15 used in most low-Re studies), rank in
harvested power across flow speeds? And how well does a cheap **quasi-steady
model** (built from fixed-body simulations at small angles) predict the full
fluid–structure simulation for each shape?

## Why it matters

- Published shape rankings (square or D-section best) mostly come from
  higher-Re, turbulent flow.
- Low-Re studies use water-like mass ratios; a 2025 study found an optimal
  crescent shape at Re = 100, also at water-like mass ratio.
- Low-Re galloping may switch off (e.g. square cylinders may not gallop below
  Re ≈ 159), so the ranking may change in air.
- Low Re means small harvesters in weak, gentle airflow (vents, indoor air),
  where small self-powered sensors would actually be used.

## Method (short)

2D lattice Boltzmann (D2Q9, BGK) solver written in Python + Numba. Bodies are
solid masks built from shape functions; forces come from momentum exchange.
The solver is first validated on a fixed circular cylinder
(see `VALIDATION_PLAN.md`).

## Repository layout

| Path | Contents |
|---|---|
| `src/` | Solver and analysis code |
| `runs/` | Raw simulation output, checkpoints, logs (not in git: large) |
| `figures/` | Plots and small result files used in notes/papers |
| `VALIDATION_PLAN.md` | Pass/fail criteria, written before any run |
| `DEVLOG.md` | Full lab record |
| `PAPER_NOTES.md` | Paper-worthy findings only |

## Running

```bash
pip install -r requirements.txt
python src/run_fixed.py --re 100 --D 20 --name re100_D20
```

License: MIT (see `LICENSE`).

Author: Julien Requa: Phillips Academy Andover '29
