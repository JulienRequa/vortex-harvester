"""
Shared pass/fail conventions for FUTURE tests (RULE_AUDIT.md fixes, owner
approval 2026-11-27). Graders written before that date keep their own
logic, so past verdicts are unchanged.

Fix 4: "within X%" is INCLUSIVE: |value/ref - 1| <= X. A tiny round-off
allowance (1e-12 relative) stops an exactly-at-the-limit value from
failing because of floating-point noise (e.g. 0.155 read as 0.1549999).
"""
EPS = 1e-12


def rel(value, ref):
    return value / ref - 1


def within(value, ref, tol):
    """True if value is within tol (fraction) of ref, inclusive."""
    return abs(rel(value, ref)) <= tol + EPS


def within_abs(diff, tol):
    return abs(diff) <= tol + EPS
