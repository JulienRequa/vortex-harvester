# Crescent: geometry from the source paper (DRAFT, nothing chosen yet)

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

## 4. What I could NOT confirm (needs the owner before choosing)
1. **Which optimum.** "The published optimal geometry" is not a single
   shape: 6 amplitude optima + 3 variants (Table 5) and 4 power optima
   (Table 6). **Suggestion:** OpUM_P. It is optimised for power across a range
   of flow speeds (U* 6–10), which matches our question.
2. **Eq. (2.13) as printed conflicts with the paper's own figures.**
   x_c = β(1 − 2y_c)² is 0 at y_c = +0.5 but 4β at y_c = −0.5 (lopsided).
   Fig. 4(b) (p. A48-8) and Fig. 9 (p. A48-17) show a symmetric arc that is
   0 at both tips and β in the middle. That matches x_c = β(1 − (2y_c)²) =
   β(1 − 4y_c²). This is probably a typesetting error, but it is my reading,
   not something the paper states.
3. **Orientation: which side faces upstream is not stated in words.** The
   paper says only "aligned perpendicular to the oncoming flow" (abstract).
   The answer follows from four statements together:
   - the flow moves towards +x: the inlet condition is u = (1, 0, 0)
     (§2.3, p. A48-9);
   - the forebody is at x < 0 (§2.2);
   - β > 0 bends the camber line towards +x (Fig. 4b);
   - all optima have β > 0 (Tables 5, 6).
   So the **tips point upstream and the hollow (concave) side faces the
   flow**, with the bulge downstream. This is an inference from the paper's
   coordinate system, not a quoted sentence.
4. **Construction details of Eq. (2.14)** are not fully specified. Two
   points are unclear:
   - how x_1 (given as a function of y) is evaluated at arc length s; I
     assume x_1(s) with y = s;
   - which way the normal points (forebody towards −x).
   Implementing it the natural way and comparing with Fig. 24 by eye is
   the best check available.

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
