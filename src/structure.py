"""
The spring-mounted body: a mass on a spring with a damper, moving in y only.

    m * a + c * v + k * y = F        (per unit span, lattice units)

  m : mass of the body              k : spring stiffness
  c : damping (= the harvester:     F : fluid force on the body (lift)
      energy it removes is the energy we could harvest)

Time stepping: Newmark "average acceleration" (beta = 1/4, gamma = 1/2).
In words: assume the acceleration during a step is the average of its
values at the start and the end of the step. For a spring this keeps the
energy exactly (no artificial damping or growth), and it is stable for any
step size. Its only error is a tiny lengthening of the period, about
(omega*dt)^2/12, which is ~1e-5 here.

Definitions (Menon & Mittal 2021, Eq. 2.3; see V02_VALIDATION_PLAN.md):
    m* = 2m/(rho D^2),   U* = U/(f_n D),  f_n = sqrt(k/m)/(2 pi) (in vacuum),
    zeta = c / (2 sqrt(k m)).
"""
import math


def parameters(mstar, Ustar, zeta, D, U, rho=1.0):
    """Lattice-unit m, k, c from the dimensionless m*, U*, zeta."""
    m = 0.5 * mstar * rho * D**2
    fn = U / (Ustar * D)                  # natural frequency, cycles per time step
    k = m * (2 * math.pi * fn) ** 2
    c = 2.0 * zeta * math.sqrt(k * m)
    return m, k, c


def newmark_step(y, v, a, F, m, c, k, dt=1.0):
    """
    Advance (y, v, a) by one step dt under force F (taken at the end of the
    step). Returns the new (y, v, a).
    """
    # Solve m*a1 + c*v1 + k*y1 = F with
    #   v1 = v + dt*(a + a1)/2,   y1 = y + dt*v + dt^2*(a + a1)/4
    a1 = (F - c * (v + 0.5 * dt * a) - k * (y + dt * v + 0.25 * dt * dt * a)) / (
        m + 0.5 * dt * c + 0.25 * dt * dt * k)
    v1 = v + 0.5 * dt * (a + a1)
    y1 = y + dt * v + 0.25 * dt * dt * (a + a1)
    return y1, v1, a1
