"""
Unit test of the structural integrator with NO fluid (V02_VALIDATION_PLAN.md
Section 5.1 as amended by Amendment 1). Free vibration from y0 = 0.1 D.

    python src/test_structure.py    -> prints PASS/FAIL, writes figures/v02_structure_test.json
"""
import json
import math
import os

import numpy as np

from structure import parameters, newmark_step

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, U, MSTAR = 20, 0.08, 10.0
res = {}
ok_all = True

for Ustar in (3.0, 9.0):
    # ---- undamped: amplitude conservation and period error ----
    m, k, c = parameters(MSTAR, Ustar, 0.0, D, U)
    w = math.sqrt(k / m)
    T = 2 * math.pi / w
    n = int(round(10 * T)) + 5
    y, v, a = 0.1 * D, 0.0, -k * 0.1 * D / m
    ys = np.empty(n)
    for i in range(n):
        y, v, a = newmark_step(y, v, a, 0.0, m, c, k)
        ys[i] = y
    E0 = 0.5 * k * (0.1 * D) ** 2
    E_end = 0.5 * k * y**2 + 0.5 * m * v**2
    amp_err = abs(math.sqrt(E_end / E0) - 1)
    # period from upward zero crossings (linear interpolation)
    t = np.arange(1, n + 1, dtype=float)
    idx = np.nonzero((ys[:-1] < 0) & (ys[1:] >= 0))[0]
    tz = t[idx] + (-ys[idx]) / (ys[idx + 1] - ys[idx])
    T_meas = np.mean(np.diff(tz))
    per_err = T_meas / T - 1
    per_theory = (w * 1.0) ** 2 / 12
    ok1 = amp_err < 1e-6
    ok2 = abs(per_err - per_theory) <= 0.1 * per_theory and per_err < 1e-3
    # ---- damped: logarithmic decrement ----
    zeta = 0.05
    m, k, c = parameters(MSTAR, Ustar, zeta, D, U)
    y, v, a = 0.1 * D, 0.0, (-k * 0.1 * D) / m
    ys = np.empty(n)
    for i in range(n):
        y, v, a = newmark_step(y, v, a, 0.0, m, c, k)
        ys[i] = y
    pk = [ys[i] for i in range(1, n - 1) if ys[i] > ys[i - 1] and ys[i] >= ys[i + 1] and ys[i] > 0]
    delta_meas = math.log(pk[0] / pk[-1]) / (len(pk) - 1)
    delta_exact = 2 * math.pi * zeta / math.sqrt(1 - zeta**2)
    ok3 = abs(delta_meas / delta_exact - 1) < 0.01
    ok = bool(ok1 and ok2 and ok3)
    ok_all &= ok
    res[f"Ustar_{Ustar}"] = dict(period_steps=T, amplitude_error=amp_err,
                                 period_error=float(per_err), period_error_theory=per_theory,
                                 log_decrement=delta_meas, log_decrement_exact=delta_exact,
                                 amplitude_pass=bool(ok1), period_pass=bool(ok2), damping_pass=bool(ok3),
                                 verdict="PASS" if ok else "FAIL")
res["overall"] = "PASS" if ok_all else "FAIL"
print(json.dumps(res, indent=2))
json.dump(res, open(os.path.join(REPO, "figures", "v02_structure_test.json"), "w"), indent=2)
