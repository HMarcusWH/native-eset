"""Scalar material-frame diagnostics, signature -+++, c=1. See docs/STRONG_FIELD.md.

The historical truncation and the full v1.7.2 transport have different off
limits. None of these local operations picks a nonlinear PDE realization.
"""
from __future__ import annotations

from dataclasses import dataclass
import math


def finite(*values: float) -> None:
    if any(isinstance(v, bool) or not math.isfinite(v) for v in values):
        raise ValueError("expected finite real data")


def positive(*values: float) -> None:
    finite(*values)
    if min(values) <= 0:
        raise ValueError("expected positive data")


def _activation(magnitude: float, scale: float, n: float) -> float:
    # Keep both the base and the powered value <= 1, even for Kerr near a pole.
    finite(magnitude, scale, n)
    if scale <= 0 or n < 2:
        raise ValueError("require a positive threshold and n >= 2")
    if magnitude == 0:
        return 0.0
    if magnitude >= scale:
        return 1 / (1 + (scale / magnitude) ** n)
    power = (magnitude / scale) ** n
    if power == 0:
        raise ArithmeticError("active gate underflow is not an exact off region")
    return power / (1 + power)


def historical_gate(signed_k: float, scale: float, n: int = 2) -> float:
    """Sign-safe restriction of v1.3.4 (9.2), never the native trigger."""
    if type(n) is not int or n < 2 or n % 2:
        raise ValueError("signed historical trigger requires a positive even integer")
    finite(signed_k)
    return _activation(abs(signed_k), scale, n)


def native_gate(ir: float, ip: float, scale: float, n: float = 2) -> float:
    """v1.7.2 (14.1–2), signed Riemann and dual contractions, both L^-4."""
    finite(ir, ip)
    return _activation(math.hypot(ir, ip), scale, n)


def gate_variation(ir: float, ip: float, dir_: float, dip: float, scale: float, n: float = 2) -> float:
    """Directional derivative for a time variation or a perturbation, fixed threshold."""
    a = native_gate(ir, ip, scale, n)
    finite(dir_, dip)
    k = math.hypot(ir, ip)
    if not k:
        return 0.0  # The composite gate is differentiable at zero for n >= 2.
    # Compute the small factor explicitly when A rounds to one.
    complement = 1 - a if k < scale else (scale / k) ** n * a
    result = n * a * complement * ((ir / k) * dir_ + (ip / k) * dip) / k
    finite(result)
    return result


def weyl_diagnostics(e2: float, b2: float, scale: float, n: int = 2) -> dict:
    """Material frame norms. C² equals I_R only in vacuum. Never supplies I_P."""
    finite(e2, b2)
    if min(e2, b2) < 0:
        raise ValueError("negative spatial squared norm")
    wn = e2 + b2
    return dict(E2=e2, B2=b2, C2=8 * (e2 - b2), W_n=wn,
                eight_W_n=8 * wn, comparison_only_gate=_activation(8 * wn, scale, n))


def relaxation(theta: float, alpha: float, theta0: float) -> float:
    finite(theta)
    positive(alpha, theta0)
    tau = 3 * alpha / math.hypot(theta, theta0)
    positive(tau)
    return tau


def historical_target(theta: float, alpha: float, theta0: float, bulk: float, gate: float) -> float:
    """v1.3.4 (7.5–8, 9.3), bulk = lambda(chi) + 2 mu(chi)/3."""
    finite(bulk, gate)
    if bulk < 0 or not 0 <= gate <= 1:
        raise ValueError("require nonnegative modulus and gate in [0,1]")
    tau = relaxation(theta, alpha, theta0)
    target = -(tau * theta) * gate * bulk
    finite(target)
    return target


def exponential_step(pi: float, drive: float, rate: float, dt: float) -> float:
    """Exact frozen affine step dPi/dt = drive - rate*Pi, including rate <= 0."""
    finite(pi, drive, rate, dt)
    if dt < 0:
        raise ValueError("backward step")
    x = rate * dt
    finite(x)
    weight = dt if x == 0 else -math.expm1(-x) / rate
    result = math.exp(-x) * pi + weight * drive
    finite(result)
    return result


@dataclass(frozen=True)
class FullLaw:
    """Local coefficients at a point in an active region, or an exact off region.

    log_base_rate = d/dt log(tau / (zeta * T)) BEFORE gating.
    The gradient term in (5.4) also includes -dot(A)/A.
    """
    theta: float
    tau: float
    zeta: float
    temperature: float
    gate: float
    dot_gate: float
    log_base_rate: float

    def __post_init__(self):
        positive(self.tau, self.temperature)
        finite(self.theta, self.zeta, self.gate, self.dot_gate, self.log_base_rate)
        if self.zeta < 0 or not 0 <= self.gate <= 1:
            raise ValueError("invalid bulk viscosity or activation")
        if self.gate == 0 and self.dot_gate != 0:
            raise ValueError("a zero of this smooth gate must have zero derivative")
        if self.gate > 0 and self.zeta > 0 and self.effective == 0:
            raise ArithmeticError("effective viscosity underflow")

    @property
    def effective(self):
        return self.zeta * self.gate

    def coefficients(self) -> tuple[float, float]:
        if not self.effective:
            raise ValueError("no logarithmic law on the nondissipative branch")
        bracket = self.theta + self.log_base_rate - self.dot_gate / self.gate
        drive = -self.effective * self.theta / self.tau
        rate = 1 / self.tau + bracket / 2
        finite(drive, rate)
        return drive, rate

    def entropy_coordinates(self, pi: float, b: float) -> dict:
        """Active branch only. Y²/2 is the specific entropy correction.

        Use material conservation dot(b)=-b theta. No derivative of the
        curvature gate is needed in this transformed scalar equation.
        """
        positive(b)
        finite(pi)
        positive(self.effective)
        factor = math.sqrt(self.effective / self.tau)
        scale = factor * math.sqrt(b) * math.sqrt(self.temperature)
        positive(scale)
        y = pi / scale
        target = -self.theta * self.effective / scale
        derivative = (target - y) / self.tau
        finite(y, target, derivative)
        return dict(y=y, pi_per_y=scale, target=target, dot_y=derivative)

    def audit(self, pi: float, dot_pi: float) -> dict:
        """Evaluate independently supplied stress/derivative, never infer authority."""
        finite(pi, dot_pi)
        if not self.effective:
            if pi or dot_pi:
                raise ValueError("off region requires Pi=dot(Pi)=0; crossing needs matching")
            return dict(active=False, entropy_production=0.0, entropy_correction=0.0,
                        work=0.0, simple_residual=0.0, full_residual=0.0)
        drive, rate = self.coefficients()
        production = pi**2 / (self.effective * self.temperature)
        values = dict(entropy_production=production, entropy_correction=self.tau * production / 2,
                      work=-pi * self.theta,
                      simple_residual=self.tau * dot_pi + pi + self.effective * self.theta,
                      full_residual=self.tau * (dot_pi + rate * pi - drive))
        finite(*values.values())
        return dict(active=True, **values)


def local_screen(w, energy, pressure, mu, cb2, pi, law: FullLaw) -> dict:
    """Necessary v1.7.2 (4.9, 4.13–15, 5.7) proxies, not an active cone proof."""
    positive(w, energy, w + pi)
    finite(pressure, mu, cb2, pi)
    if mu < 0 or not math.isclose(energy + pressure, w, rel_tol=1e-10):
        raise ValueError("invalid shear modulus or inconsistent enthalpy")
    ct2 = mu / w
    cl2 = cb2 + 4 * ct2 / 3 + law.effective / (law.tau * w)
    proxy = cl2 * w / (w + pi)
    finite(ct2, cl2, proxy)
    return dict(Rw=abs(pi)/w, Re=abs(pi)/energy, Rp=abs(pi/pressure) if pressure else None,
                cT2=ct2, cL2=cl2, cL2_neq_proxy=proxy,
                speed_screen=all(0 <= c <= 1 for c in (ct2, cl2, proxy)),
                active_principal_symbol_proved=False)
