"""
Crescent cylinder from Terrington, Thompson & Hourigan (2025), J. Fluid Mech.
1024, A48, section 2.2 (see CRESCENT_SPEC.md for every source and caveat).

Construction, in the paper's units (height = 1, flow towards +x):
1. An uncambered superellipse-type body, Eqs. (2.10)-(2.12): forebody
   (x < 0) and afterbody (x > 0) with their own widths a_f, a_a and
   exponents m, n:
       x_1f(y) = -a_f (1 - |y/b|^(2/n_f))^(m_f/2),
       x_1a(y) = +a_a (1 - |y/b|^(2/n_a))^(m_a/2),   b = 0.5,
       a_f + a_a = 1/AR,  (1 - alpha) a_f = (1 + alpha) a_a.
2. A camber line, OUR READING of Eq. (2.13): x_c = beta (1 - 4 y_c^2).
   (As printed, x_c = beta (1 - 2 y_c)^2, which is lopsided and contradicts
   the paper's Figs 4 and 9; see CRESCENT_SPEC.md.)
3. Eq. (2.14): lay the thickness along the camber line's unit normal,
   using a normalised arc length s in [-0.5, 0.5] in place of y:
       point = camber(s) + normal(s) * x_1(s).
   Orientation (inference, CRESCENT_SPEC.md): beta > 0 bends the middle
   downstream, so the tips point upstream and the hollow side faces the flow.

The body's reference centre (where make_mask puts it) is the middle of its
bounding box. D = 1 is the tip-to-tip height (the paper's D).
"""
import numpy as np
from matplotlib.path import Path

# OpUM_P, Table 6 (p. A48-34): power-optimised over U* = 6, 8, 10
OPUM_P = dict(AR=19.64, alpha=-0.6262, beta=0.2915, mf=1.538, nf=1.099, ma=1.871, na=1.079)


def outline(AR, alpha, beta, mf, nf, ma, na, n=4001):
    """Closed outline (x, y) in the paper's coordinates, plus the camber line
    and the mean camber line (for checks)."""
    b = 0.5
    a_f = (1 + alpha) / (2 * AR)
    a_a = (1 - alpha) / (2 * AR)
    # camber line, then normalised arc length s in [-0.5, 0.5]
    yc = np.linspace(-0.5, 0.5, 20001)
    xc = beta * (1 - 4 * yc**2)
    seg = np.hypot(np.diff(xc), np.diff(yc))
    L = np.concatenate([[0], np.cumsum(seg)])
    s_of = L / L[-1] - 0.5
    s = np.linspace(-0.5, 0.5, n)
    cx = np.interp(s, s_of, xc)
    cy = np.interp(s, s_of, yc)
    # unit normal (y', -x') of the tangent: equals (1, 0) when beta = 0
    tx, ty = np.gradient(cx), np.gradient(cy)
    nrm = np.hypot(tx, ty)
    nx_, ny_ = ty / nrm, -tx / nrm
    u = np.clip(np.abs(s / b), 0, 1)
    x1f = -a_f * (1 - u ** (2 / nf)) ** (mf / 2)
    x1a = a_a * (1 - u ** (2 / na)) ** (ma / 2)
    fx, fy = cx + nx_ * x1f, cy + ny_ * x1f
    ax, ay = cx + nx_ * x1a, cy + ny_ * x1a
    X = np.concatenate([ax, fx[::-1]])
    Y = np.concatenate([ay, fy[::-1]])
    mean_x = cx + nx_ * 0.5 * (x1f + x1a)
    return X, Y, dict(cx=cx, cy=cy, mean_x=mean_x, s=s,
                      thickness=(x1a - x1f), a_f=a_f, a_a=a_a)


class Crescent:
    """Shape function for shapes.SHAPES: inside(X, Y), body centred at the
    middle of its bounding box, D = 1."""

    def __init__(self, params=OPUM_P):
        X, Y, info = outline(**params)
        self.x0 = 0.5 * (X.max() + X.min())
        self.X, self.Y, self.info, self.params = X - self.x0, Y, info, params
        self.path = Path(np.column_stack([self.X, self.Y]))

    def __call__(self, X, Y):
        X = np.asarray(X, dtype=np.float64)
        Y = np.asarray(Y, dtype=np.float64)
        pts = np.column_stack([X.ravel(), Y.ravel()])
        # quick reject outside the bounding box, then exact point-in-polygon
        bb = ((pts[:, 0] >= self.X.min()) & (pts[:, 0] <= self.X.max())
              & (pts[:, 1] >= self.Y.min()) & (pts[:, 1] <= self.Y.max()))
        out = np.zeros(len(pts), dtype=bool)
        if bb.any():
            out[bb] = self.path.contains_points(pts[bb])
        return out.reshape(X.shape)

    def x_cam(self):
        """Max x of the mean camber line, in the paper's coordinates (their
        definition x_cam = beta - alpha/(2 AR) should come out)."""
        return float(self.info["mean_x"].max())
