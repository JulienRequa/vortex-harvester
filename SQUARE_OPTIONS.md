# Square cylinder: reference spread and options (2026-11-27)

The square FAILS the pre-registered Sohankar benchmark (VALIDATION_PLAN.md:
D40, D60, and in Sohankar's own domain). The hard gate stays closed. Nothing
in this file changes that verdict.

## 1. Reference spread — POST HOC, INFORMATIONAL (no runs)
Collected after the FAIL, at the owner's request. Only values I could read
in the source itself are used. Fixed square, 0°, 2D.

**Sources**
- **[S98]** Sohankar, Norberg & Davidson 1998, Int. J. Numer. Meth. Fluids
  26, 39–56. Finest grids, Table IV (the benchmark). Blockage 5%,
  convective outlet.
- **[A00]** de Almeida, Mansur & Silveira Neto 2000, ENCIT 2000
  (abcm.org.br/anais/encit/2000/arquivos/s10/s10p07.pdf). FLUENT 5.0,
  QUICK. Re 100 only. Tables 3 and 4.
- **[J24]** Jia & Xu 2024, arXiv:2404.12123. OpenFOAM, 40D × 20D domain
  (5% blockage, my arithmetic). Re 100. Table 1, "Main" mesh. It gives
  peak lift C_L,max, not rms.
- **[D22]** Das, Ukamanal & Harichandan 2022, INCAS Bulletin 14(3), 11–20,
  doi 10.13111/2066-8201.2022.14.3.2. Unconfined square, Table 2 ("Present
  result"). No lift values; domain size not read.

**Re = 100**

| source | St | mean Cd | rms Cl |
|---|---|---|---|
| [S98] (5% blockage) | 0.146 | 1.478 | 0.153 |
| [A00] case 6 (7.69% blockage, Xd 20B) | 0.144 | 1.6448 | 0.1870 |
| [A00] case 14 (4.76% blockage) | 0.126 * | 1.5918 | 0.1871 |
| [J24] | 0.142 | 1.548 | (peak 0.321 → 0.227 if sinusoidal: my conversion, not theirs) |
| [D22] | 0.1305 | 1.558 | — |
| **literature range** | **0.126–0.146** | **1.478–1.645** | **0.153–0.187** (0.227 incl. the converted value) |
| ours, D40, our domain | 0.1513 | 1.531 | 0.1985 |
| ours, D60, our domain | 0.1514 | 1.534 | 0.1954 |
| ours, D40, Sohankar's domain | 0.1493 | 1.513 | 0.2083 |

\* [A00] themselves say this St is below experiment and may be caused by
numerical oscillations of QUICK at low blockage.

**Re = 200**

| source | St | mean Cd | rms Cl |
|---|---|---|---|
| [S98] | 0.150 | 1.462 | 0.377 |
| [D22] | 0.143 | 1.611 | — |
| **literature range** | **0.143–0.150** | **1.462–1.611** | **only [S98]** |
| ours, D40 / D60 / D40 Sohankar's domain | 0.1587 / 0.1583 / 0.1559 | 1.533 / 1.525 / 1.514 | 0.472 / 0.460 / 0.481 |

**Where ours falls**
- **Mean Cd:** inside the literature range at both Re.
- **St:** 2–4% ABOVE the highest published value at Re 100, and 4–6%
  above at Re 200. This is consistent on every grid and domain we tried.
- **rms lift at Re 100:** 4–11% above the highest directly measured
  published rms (0.187, [A00]). It is inside the range only if [J24]'s
  peak is converted to rms.
- **rms lift at Re 200:** there is no second reference.

The references themselves disagree by about 15% in St, 11% in Cd and 22% in
rms lift at Re 100.

**Two facts from [S98] itself that bear on the tolerance (p. 49, §4.3):**
- At Re = 200, between their two finest grids, "except for C_L′, which
  changes by 27%, the changes in the other quantities are negligible".
  Their rms lift rose with refinement (0.229 on the coarse grid → 0.377
  on the finest), towards our value. So the Re 200 reference rms itself is
  uncertain by about 27%.
- At Re = 100, "on decreasing Δ further below 0.3, the difference between
  results is negligible". The Re 100 reference is converged by their
  account, and that is where our gap is largest (+30–36%).

**Not used:** the comparison values that [D22] Table 2 quotes from other
papers. Its "Sohankar (1998)" entry (St 0.142/0.148, Cd 1.759/1.781) does
not match Sohankar's own tables, and its citation numbers are shifted by
one against its bibliography. Sen, Mittal & Biswas 2011, Sharma & Eswaran
2004 and Franke et al. 1990 could not be read (no open copy found), so
none of their values are used.

## 2. Options

**What the decision covers:** the hard gate applies to every cornered
shape. The decision covers the square, the D-section (two sharp corners)
and the crescent (sharp tips; see also the crescent tip check).

### (a) Accept the square with a stated lift uncertainty — 0 h compute
State the FAIL openly in the paper, and attach an uncertainty to every
square (and other cornered-shape) lift and power result.
- **Size of the uncertainty** (to be pre-registered): the larger of
  - the placement sensitivity on the power grid (rms lift changes
    15.6% at D40 and 8.2% at D60 when the body moves half a cell), and
  - the gap to the reference (+22% to +36%).
  That gives about ±30% on lift for the square at D40.
- **Propagation to power:** in the energy-map method, power at a given
  motion is C_P = π f* A* Cl_v. A scale error ε on the velocity-in-phase
  lift Cl_v scales C_P by (1 + ε), and the best power along a flow-speed
  column by the same factor; the location of the best point does not move.
  So power uncertainty ≈ lift uncertainty (±30%). This holds IF the
  moving-body lift error is the same as the fixed-body one. That is an
  assumption, and the pre-registered D60 spot checks on Cl_v would test
  it directly. For free-vibration amplitudes the earlier first estimate
  (power error = 2 × lift error) would apply instead, i.e. about ±60%.
- **Propagation to the ranking (rule to pre-register):** two shapes are
  "ranked" only if their power difference is larger than the sum of their
  uncertainties; otherwise they are reported as "not distinguishable".
  - Circle: ±0.6% (grid study).
  - A square at ±30% is distinguishable from the circle only if its power
    differs by more than about 30%.
  - The crescent (published 5× circle power at water-like m*) would
    likely still rank clearly, if its own grid check passes.
  - Square vs D-section would probably come out "not distinguishable".
- **Pros:** costs nothing and is honest. The paper's main question
  (crescent at air-like m*) probably survives.
- **Cons:** fine ranking of the cornered shapes is lost. The FAIL stays
  on the record, and a reviewer could object.

### (b) Corner-treatment fix (method change, own validation) — about 2–3 days, ~15 h compute
Change how the wall is handled where it cuts links at sharp corners. Two
candidates:
- a higher-order interpolated bounce-back;
- a corner-node correction for links with q near 0, which is exactly the
  "faces on nodes" case behind the shift sensitivity.

That would be a new method version (v0.4), with its own pre-registered
validation:
- circle repeat checks (about 3 h);
- square D40 at Re 100/200, unshifted and shifted (about 2 h);
- D60 pair (about 3.5 h);
- re-running the circle v0.2/v0.3 checks if the change touches circle
  links (about 5 h).

**Risk:** St is about 4–6% high on every grid and in both domains, which
points to something beyond corner resolution. A corner fix may cut the
placement sensitivity without closing the reference gap.

### (c) Other
1. **D80 check of the trend:** fixed square at Re 200, shifted and
   unshifted, about 8 h. The placement effect fell 34% → 16% → 8%
   (D20 → D40 → D60). D80 would show whether it keeps halving, i.e.
   ordinary convergence. It does not address St or the Re 100 gap.
2. **Circle-only paper:** keep the cornered shapes for a later step. This
   loses the paper's main question (the crescent).
3. **Use the experiment:** the box-fan experiment ranks the shapes
   physically; the simulation then ranks the circle and gives trends.
   This weakens the simulation half of the paper.

### Recommendation
**(a), plus the D80 check in (c1).**
- The square's mean drag is inside the published range. Its St and rms
  lift are slightly above every published value, but those values
  themselves spread by 15–22%, and the Re 200 reference rms is
  unconverged by its authors' own account.
- A ±30% lift and power uncertainty with an honest ranking rule keeps the
  paper's main question answerable.
- (b) costs days with no assurance of closing the St offset.
- The D80 pair (about 8 h) is cheap and tells us whether the placement
  sensitivity is ordinary grid convergence, which supports quoting a
  D40/D60 uncertainty.

Under (a) the original FAIL stays on record. Lifting the gate this way is
a decision only the owner can make.
