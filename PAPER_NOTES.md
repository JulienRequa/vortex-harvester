# Paper notes

Only paper-worthy findings go here, each with the run name and figure file it
comes from. The full record (including failures and dead ends) is in DEVLOG.md.

## Paper A — shape ranking at low Re and air-like mass ratio

### Methods: solver validation (fixed circular cylinder), 2026-11-25

Solver: 2D D2Q9 lattice Boltzmann, BGK collision, halfway bounce-back body,
momentum-exchange forces; domain 40D × 20D (blockage 5%), free-slip top and
bottom, Zou–He velocity inlet, zero-gradient outlet with a 3D absorbing
layer; U = 0.08 lattice units (Ma = 0.14). Pre-registered criteria:
`VALIDATION_PLAN.md`.

| Re | D (cells) | St | mean Cd | Cl amplitude | verdict | run / figures |
|---|---|---|---|---|---|---|
| 100 | 40 | 0.169 (ref. 0.164) | 1.42 (ref. 1.33) | 0.375 (ref. 0.33) | PASS | re100_D40 |
| 100 | 20 | 0.168 | 1.47 | 0.40 | FAIL (Cd 0.6% over band) | re100_D20 |
| 200 | 40 | 0.199 (2D ref. 0.19–0.20) | 1.45 (ref. 1.3–1.4) | 0.765 | PASS | re200_D40 |

Grid convergence at Re 100 (D 20 → 40): St 1.0%, Cd 3.6% → PASS.
Figures: `figures/validation_summary.png`, `figures/re100_D40_*.png`,
`figures/re200_D40_*.png`.

Points worth stating in the paper:
- All fine-grid values lie above the unconfined references. This is the
  expected direction for 5% blockage, and also for 2D at Re 200 (no 3D
  wake instability).
- An absorbing outlet layer was **necessary**. Without it, pressure waves
  from vortices leaving the domain excited the channel's transverse acoustic
  modes and swamped the lift signal (run re100_D20_v1,
  `figures/re100_D20_v1_forces.png`). This is a methods note worth one
  sentence, and a caution for other weakly compressible LBM studies of
  confined bluff bodies.

Open issue (not yet resolved): with the pre-registered inlet, D = 20 at
Re = 200 (τ = 0.524) is numerically unstable, so Re 200 grid convergence is
not yet shown.
