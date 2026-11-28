# Crescent: geometry from the source paper

**ADOPTED by the owner 2026-11-27:**
- OpUM_P;
- y_c ∈ [−0.5, 0.5] with the corrected symmetric camber β(1 − 4y_c²),
  labelled "typo per the printed range";
- hollow side upstream, labelled "orientation inferred".
The leak rule (§6) is replaced by a flow-based grid rule
(CORNERED_VALIDATION_PLAN.md §2). Earlier draft text below is kept
unchanged.

Source: S.J. Terrington, M.C. Thompson & K. Hourigan (2025), "Shape
optimisation to enhance flow-induced vibration of a cylinder using Bayesian
optimisation", J. Fluid Mech. 1024, A48, doi:10.1017/jfm.2025.10901 (open
access). Read from the published PDF on 2026-11-27. Page numbers are the
journal's "A48-n" numbers. **No crescent runs have been made or queued**
(hard gate, VALIDATION_PLAN.md).

## 1. How the paper defines the shape (§2.2, p. A48-6 to A48-8)
- Superellipse, Eq. (2.10)/(2.11): |x/a|^(2/m) + |y/b|^(2/n) = 1, with
  b = 0.5 (unit height) and a = 1/(2AR); AR = "the ratio between cylinder
  height and maximum cylinder width" (§4.1).
- Separate forebody (x < 0: a_f, m_f, n_f) and afterbody (a_a, m_a, n_a),
  with a_f + a_a = 1/AR and (1 − α) a_f = (1 + α) a_a, Eq. (2.12).
- Camber, Eq. (2.13), **as printed**: x_c = β(1 − 2y_c)², −0.5 ≤ y_c ≤ 0.5.
  The uncambered shape is laid along the camber line using the unit normal
  (AR > 3), Eq. (2.14): x = x_c(s) + n_x(s) x_1(s), y = y_c(s) + n_y(s) x_1(s),
  with s a normalised arc length, −0.5 ≤ s ≤ 0.5.
- Design vector q = (AR, α, β, m_f, n_f, m_a, n_a). Bounds: 1 ≤ AR ≤ 20,
  −1 ≤ α, β ≤ 1, 0.1 ≤ m, n ≤ 2 (§4).
- Camber measure x_cam = β − α/(2AR), "the maximum x-coordinate of the mean
  camber line" (§4, p. A48-15).

## 2. The published optimal crescents (exact values)
**Amplitude-optimised** (Table 5, p. A48-17; Re = 100, m* = 4.7124, ζ = 0):
OpU5 … OpU10, plus _MR and Re 60/80 variants. Example:
OpU9: AR 19.65, α 0.09477, β 0.1015, m_f 1.949, n_f 1.725, m_a 0.7916,
n_a 1.085.

**Power-optimised** (Table 6, p. A48-34; Re = 100, m* = 4.7124, damping
optimised too):

| label | U*_opt | AR | α | β | m_f | n_f | m_a | n_a | x_cam | ξ | C̄_P |
|---|---|---|---|---|---|---|---|---|---|---|---|
| OpU6_P | 6 | 19.36 | −0.14 | 0.2782 | 1.356 | 0.6099 | 1.03 | 1.973 | 0.2818 | 0.0681 | 0.402 |
| OpU8_P | 8 | 18.56 | −0.3822 | 0.2828 | 1.982 | 0.6445 | 1.486 | 1.742 | 0.2931 | 0.0802 | 0.4329 |
| OpU10_P | 10 | 19.67 | 0.3212 | 0.196 | 1.789 | 1.206 | 0.948 | 1.083 | 0.1879 | 0.0495 | 0.5130 |
| OpUM_P | 6, 8, 10 | 19.64 | −0.6262 | 0.2915 | 1.538 | 1.099 | 1.871 | 1.079 | 0.3074 | 0.0715 | 0.4055 |

OpUM_P was "optimised to maximise the average power coefficient across three
different conditions (U* = 6, 8 and 10)" (Table 6 caption). It gave
"C̄_p = 0.404 over the range 6 ≤ U* ≤ 11" (§7, p. A48-40). The headline
"523 %" is OpU10_P at U* = 10 (C̄_p 0.513) vs a circular cylinder
(C̄_p 0.0824); the "152 %" is OpUM_P's efficiency 12.2% at U* = 6 vs the
circle's 4.84% (§7, p. A48-40).

No coordinate file is published. The only supplementary material is movies
(p. A48-41, "Supplementary movies").

## 3. Reference length and definitions: same as ours
The paper uses D = **cylinder height**, i.e. the extent perpendicular to
the flow (Fig. 1; "Non-dimensionalising by D, U and ρ", §2.1).
- Re = UD/ν.
- U* = U/(f_n D).
- m* = m/(½ρD²W) (Eq. 2.5): per unit span, the same as our m* = 2m/(ρD²).
- C_y = F_y/(½ρU²DW) (Eq. 2.3).
- C̄_P = P̄/(½ρU³DW) (Eq. 2.8).
**Our convention: D = the body's extent perpendicular to the flow** (circle:
diameter; square at 0°: side; D-section: diameter; crescent: tip-to-tip
height). All of the paper's definitions then match ours, with no
conversion. Their m* = 4.7124 (= 1.5π) is the water-like value; ours is to
be air-like.

## 4. Open points, and what was settled on 2026-11-27
1. **Which optimum: OpUM_P** (owner decision, 2026-11-27).
2. **Eq. (2.13): there is a typo. The range is stated in the equation
   itself.**
   - The equation reads, verbatim (p. A48-7): "x_c = β(1 − 2y_c)²,
     −0.5 ⩽ y_c ⩽ 0.5". The arc length is "−0.5 ⩽ s ⩽ 0.5". The
     uncambered body is centred on y = 0, with b = 0.5 (Eq. 2.11; axes
     −b to b in Figs 2–4).
   - With that printed range, the printed formula is lopsided: 0 at
     y_c = +0.5 and 4β at y_c = −0.5.
   - The owner's alternative reading (y_c from 0 to 1) would make it
     symmetric but bent the other way: middle at x = 0, tips at x = β.
     Three things decide between the readings:
     a. **The paper's own x_cam column.** x_cam is "the maximum
        x-coordinate of the mean camber line" (p. A48-15), and Tables 5 and
        6 list it. The centred reading x_c = β(1 − (2y_c)²) puts the camber
        maximum β at mid-height, where the thickness offset −α/(2AR) also
        is, so x_cam = β − α/(2AR). That is the paper's own formula, and it
        matches all 8 rows tested to rounding (e.g. OpUM_P 0.3074 vs table
        0.3074; OpU5 0.0887 vs 0.089). The 0-to-1 reading puts β at the
        tips, where the thickness is 0, so x_cam would be β. That misses
        (OpUM_P 0.2915 vs 0.3074; OpU5 0.0659 vs 0.089; OpU7 0.1021 vs 0.093).
     b. **Fig. 4(b) (p. A48-8)** labels the camber curve's x-intercept at
        y = 0 as β and draws both tips at x = 0.
     c. **Figs 9 and 24** show both tips level, with the middle bulged
        to +x.
   - **Conclusion:** the intended equation is x_c = β(1 − (2y_c)²) with
     −0.5 ≤ y_c ≤ 0.5. The printed form is a bracketing typo. This is
     still our reading, but it is now checked against the paper's own
     numbers.
3. **Orientation: settled by the corrected reading plus the stated flow
   direction.**
   - Flow direction is stated (§2.3, p. A48-9): "there is an inlet located
     at x = −L_B, an outlet at x = L_B", with "u = (1, 0, 0) at the
     inlet". So the flow goes towards +x.
   - With β > 0, the middle of the crescent is at x = +β, downstream of
     its tips. So **the tips point upstream and the hollow side faces the
     flow**.
   - Under the 0-to-1 reading it would be the opposite, so the typo
     question and the orientation question are the same question. The
     x_cam check answers both.
   - Figure arrows:
     - Fig. 1 (p. A48-4) has a flow arrow "U" pointing right, but no x
       axis.
     - Fig. 26 (p. A48-36) has an x axis (0–10), and the wake goes to +x.
       Zoomed in, the body's middle bulges towards its wake.
     - Figs 9 and 24 have no axes or arrows.
   - Remaining caveat: no sentence says "concave side upstream" in words.
4. **Construction details of Eq. (2.14)** are not fully specified: x_1 is
   evaluated with y = s, and the forebody lies on the −normal side. Our
   construction (src/crescent.py) reproduces the paper's x_cam to rounding
   and matches Fig. 24 by eye (figures/crescent_outlines_check.png).
   **Status:** the code uses the centred reading. It is used so far only
   for the geometry check; the owner has not yet adopted the camber
   reading.

## 5. A serious resolution problem (to discuss)
AR ≈ 19.6 means a maximum thickness of 1/AR ≈ **0.051 D**, thinner near the
tips:

| grid | thickness in cells |
|---|---|
| D40 | ≈ 2.0 cells |
| D60 | ≈ 3.1 cells |
| D80 | ≈ 4.1 cells |

At 2 cells, the lattice can mis-handle the body. A link between two fluid
nodes can cross the body without touching a solid node, so fluid would
"leak through", and our interpolated bounce-back assumes at least one fluid
node behind each wall node. The sharp corners of the square were already a
problem at D40 (VALIDATION_PLAN.md).
Options to discuss (not chosen):
- a much finer grid for the crescent;
- a thicker optimum: the paper notes a second peak at AR ≈ 8, "within 2 %"
  of the best at U* = 5 (§4, p. A48-17); its parameters are not tabulated;
- set a minimum thickness and say so (this changes the shape).

## 6. Geometry-only leak count (run 2026-11-27, no flow; src/crescent_leakcheck.py)
OpUM_P, centred-camber reading, hollow side upstream. Five sub-cell
placements per grid: shifts (0,0), (½,0), (0,½), (¼,¼), (½,½) cells.
The thickness is identical under either camber reading.

| grid | max thickness | solid nodes vs exact area | leaking links (range over placements) | leaks reach (from a tip) | fallback links | solid pieces |
|---|---|---|---|---|---|---|
| D40 | 2.0 cells | 64–70 vs 66.5 | 8–20 | ≤ 0.13 D | 0 | 1 |
| D60 | 3.1 cells | 142–151 vs 149.7 | 12–26 | ≤ 0.075 D | 0 | 1 |
| D80 | 4.1 cells | 258–268 vs 266.1 | 10–24 | ≤ 0.056 D | 0 | 1 |

What it shows (figures/crescent_leakcheck.png, upper tip):
- Near each tip the body is a chain of single solid cells touching only at
  corners, and diagonal links slip between them.
- At D60 and D80 the last 1–3 cells of each tip contain no solid node at
  all.
- **Leaks exist at every grid and every placement.** The leaky stretch
  shrinks with grid size (≤ 0.13 D → ≤ 0.056 D from each tip), but the
  number of leaking links does not: the tip tapers to zero thickness, so
  some stretch is always thinner than a cell.
- The rest of the body (more than about 0.06–0.13 D from a tip) is leak-free
  at all three grids, and no wall link lacks its interpolation partner.

**The proposed rule was unattainable.** The tip-check proposal in
STUDY_PLAN.md said "Any leak at a grid rules that grid out". Because the
tip thickness goes to zero, that rule would rule out every grid. It is
kept visible there, with this note. A usable replacement (e.g. a maximum
leaky length from the tips, or a flow-based test) is for the owner to
decide before the flow check. I have not chosen one.

**Is D80 needed?** Geometry alone cannot say. At D40 the whole body is
only 1–2 cells thick, and the leaky tip stretch (up to 0.13 D per tip)
is about a quarter of the body's height combined. At D80 it is about a
tenth. Whether that changes the forces is what the (gated) flow check
answers.
