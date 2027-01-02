"""Finite-window experiments in dimensionless reference units. See docs/STRONG_FIELD.md."""
from __future__ import annotations

from dataclasses import dataclass
import math

from .transport import (
    FullLaw, exponential_step, finite, gate_variation, historical_gate,
    historical_target, local_screen, native_gate, positive, relaxation,
)


@dataclass(frozen=True)
class Echo:
    """Prescribed oscillatory history, s=-log(rho), rho in initial proper-time units."""
    nu: float = 2.4
    q: float = 0.6
    alpha: float = 0.25
    theta0: float = 0.1
    scale: float = 20.0
    period: float = 1.0
    modulus0: float = 0.02
    growth: float = 0.0

    def __post_init__(self):
        positive(self.nu, self.q, self.alpha, self.theta0, self.scale, self.period, self.modulus0)
        finite(self.growth)
        if self.nu <= 2:
            raise ValueError("use the Paper V exponent regime")

    def sample(self, s: float, dual_scale: float = 1.0) -> dict:
        finite(s, dual_scale)
        if not 0 <= dual_scale <= 1:
            raise ValueError("synthetic dual scale outside [0,1]")
        rho = math.exp(-s)
        positive(rho)
        omega = math.tau / self.period
        envelope = math.exp(self.nu * s)
        # Quadrature dual is a synthetic input, not a result of Paper V.
        ir, sine = envelope * math.cos(omega*s), envelope * math.sin(omega*s)
        # On an exactly represented quarter event the signed component is
        # analytically zero. Adjacent samples retain their small nonzero values.
        quarter = round(4*s/self.period)
        if quarter % 2 and s == self.period*quarter/4:
            ir, sine = 0., envelope if quarter % 4 == 1 else -envelope
        ip = dual_scale * sine
        theta = -self.q / rho
        tau = relaxation(theta, self.alpha, self.theta0)
        modulus = self.modulus0 * math.exp(self.growth * s)
        positive(modulus)
        legacy = historical_gate(ir, self.scale)
        target = historical_target(theta, self.alpha, self.theta0, modulus, legacy)
        a = native_gate(ir, ip, self.scale)
        da_ds = gate_variation(ir, ip, self.nu*ir - omega*sine,
                               self.nu*ip + dual_scale*omega*ir, self.scale)
        # Chosen zeta/tau = modulus, T=1. This is a prescribed coefficient audit.
        law = FullLaw(theta, tau, tau*modulus, 1.0, a, da_ds/rho, -self.growth/rho)
        return dict(rho=rho, ir=ir, ip=ip, tau_over_rho=tau/rho, legacy_gate=legacy,
                    legacy_target=target, target_bound=3*self.alpha*modulus, law=law)


def echo_mesh(period: float, steps: int) -> list[float]:
    """Resolve narrow dips about the two signed zeros with a graded quarter mesh."""
    positive(period)
    if type(steps) is not int or steps < 4 or steps % 4:
        raise ValueError("steps must be a positive multiple of four")
    quarter = steps // 4
    nodes = []
    for j in range(steps+1):
        segment, k = divmod(j, quarter)
        u = k / quarter
        f = u**4 if segment % 2 else 1 - (1-u)**4
        nodes.append((segment + f) * period / 4)
    return nodes


def echo_history(spec: Echo, cycles: int, steps: int, initial_pi: float = 0.0) -> list[dict]:
    """Two independent exponential midpoint evolutions and scalar tangent returns."""
    if type(cycles) is not int or cycles < 1:
        raise ValueError("expected positive integer cycles")
    finite(initial_pi)
    phase = echo_mesh(spec.period, steps)
    legacy = current = initial_pi
    records = []
    for cycle in range(cycles):
        legacy_log = current_log = 0.0
        for j in range(steps):
            ds = phase[j+1] - phase[j]
            sample = spec.sample(cycle*spec.period + phase[j] + ds/2)
            rate = 1 / sample["tau_over_rho"]
            legacy = exponential_step(legacy, sample["legacy_target"]*rate, rate, ds)
            drive, full_rate = sample["law"].coefficients()
            rho = sample["rho"]
            current = exponential_step(current, drive*rho, full_rate*rho, ds)
            legacy_log -= ds * rate
            current_log -= ds * rho * full_rate
        end = spec.sample((cycle+1)*spec.period)
        law = end.pop("law")
        records.append(dict(cycle=cycle+1, **end, native_gate=law.gate,
                            legacy_pi=legacy, full_pi=current,
                            legacy_return=math.exp(legacy_log), full_return=math.exp(current_log),
                            # Only at nonzero phases of signed I_R. 8 pi G=1.
                            legacy_direct_ratio=abs(legacy) / math.sqrt(abs(end["ir"]))))
    return records


@dataclass(frozen=True)
class ContractingFluid:
    """New Einstein-fluid toy, not a calibrated Native solution.

    Bianchi I including flat FLRW, 8 pi G=1, epsilon=b^(1+gamma)*exp(specific entropy),
    zeta/tau = w * cm2, mu=0. Solve for x=Pi/epsilon in u=-ln(a).
    """
    gamma: float = 1/3
    cm2: float = 0.001
    alpha: float = 0.1
    theta0: float = 0.1
    scale: float = 30.0
    n: int = 2
    shear0: tuple[float, float, float] = (0., 0., 0.)

    def __post_init__(self):
        positive(self.alpha, self.theta0, self.scale)
        finite(self.gamma, self.cm2, *self.shear0)
        if len(self.shear0) != 3 or abs(math.fsum(self.shear0)) > 1e-14:
            raise ValueError("initial shear must be diagonal and traceless")
        if min(self.gamma, self.cm2) < 0 or self.gamma + self.cm2 > 1:
            raise ValueError("invalid barotrope or equilibrium speed")
        if type(self.n) is not int or self.n < 2:
            raise ValueError("this toy uses integer n >= 2")

    def geometry(self, u, e, x):
        """Return h=|H|, I_R, coefficients of d ln I_R/du, shear and electric Weyl squares."""
        shear = [v*math.exp(3*u) for v in self.shear0]
        s2 = sum(v*v for v in shear)
        h = math.sqrt((e + s2/2)/3)
        f = 1 + self.gamma + x
        positive(h, f)
        # H_i=-h+sigma_i, dot H=-(epsilon+p+Pi+sigma^2)/2.
        # Prime here means d/du at fixed x along epsilon'=3*f*epsilon.
        de = 3*f*e
        dh = (de + 3*s2)/(6*h)
        rates = [v-h for v in shear]
        drates = [3*v-dh for v in shear]
        ir = ir_u = ir_x = 0.
        tidal = []
        for i, v in enumerate(shear):
            j = (i+1) % 3
            d = -(e*f+s2)/2 + 3*h*v + rates[i]**2
            dd = -(de*f+6*s2)/2 + 3*(dh+3*h)*v + 2*rates[i]*drates[i]
            spatial = rates[i]*rates[j]
            ds = rates[i]*drates[j] + drates[i]*rates[j]
            ir += 4*(d*d + spatial*spatial)
            ir_u += 8*(d*dd + spatial*ds)
            ir_x -= 4*d*e
            tidal.append(d)
        positive(ir)
        mean = sum(tidal)/3
        return h, ir, ir_u/ir, ir_x/ir, s2, sum((d-mean)**2 for d in tidal)

    def rhs(self, u, state):
        """Return d(log energy, x, proper time, entropy, comoving entropy production)/du."""
        log_e, x, _, _, _ = state
        e = math.exp(log_e)
        h, ir, log_u, log_x, _, _ = self.geometry(u, e, x)
        tau = relaxation(-3*h, self.alpha, self.theta0)
        slope = 3 * (1 + self.gamma + x)
        a = native_gate(ir, 0, self.scale, self.n)
        beta = self.n * (1 - a)
        coefficient = (1 + self.gamma)*self.cm2*a
        # The dot(A) term contains dx/du. Solve the scalar implicit equation.
        denominator = 1 - x*beta*log_x/2
        positive(denominator)
        if not coefficient and x:
            raise ValueError("nonzero stress on off branch")
        dx = (3*coefficient - x/(tau*h) + x*beta*log_u/2) / denominator
        production = x*x/(tau*h*coefficient) if coefficient else 0.0
        return slope, dx, 1/h, 3*x, production

    def diagnose(self, u, state):
        log_e, x, t, entropy, integrated = state
        e, b = math.exp(log_e), math.exp(3*u)
        h, ir, log_u, log_x, s2, e2 = self.geometry(u, e, x)
        tau = relaxation(-3*h, self.alpha, self.theta0)
        slope, dx, *_ = self.rhs(u, state)
        a = native_gate(ir, 0, self.scale, self.n)
        dot_ir = h*ir*(log_u + log_x*dx)
        dot_a = gate_variation(ir, 0, dot_ir, 0, self.scale, self.n)
        w = (1+self.gamma)*e
        law = FullLaw(-3*h, tau, tau*w*self.cm2, e/b, a, dot_a, h*(3-2*slope))
        pi = x*e
        audit = law.audit(pi, e*h*(dx + x*slope))
        screen = local_screen(w, e, self.gamma*e, 0, self.gamma, pi, law)
        specific = law.entropy_coordinates(pi, b) if law.effective else None
        return dict(u=u, proper_time=t, a=math.exp(-u), H=-h, energy=e, pi=pi, ir=ir,
                    gate=a, entropy=entropy, integrated_production=integrated,
                    active_entropy_coordinates=specific,
                    shear2=s2, shear_fraction=s2/(6*h*h), E2=e2, B2=0.,
                    unit_frequency_ric_kk=w+pi, dot_gate=dot_a, tau=tau,
                    constraint=(3*h*h-e-s2/2)/(3*h*h),
                    work_balance=log_e - (1+self.gamma)*3*u - entropy,
                    entropy_balance=entropy - audit["entropy_correction"]/b - integrated,
                    scaled_full_residual=audit["full_residual"]/e, **screen)


def contract(model: ContractingFluid, end: float, steps: int) -> list[dict]:
    """Fixed-step RK4 with matched GR/zero-viscosity control available at cm2=0."""
    positive(end)
    if type(steps) is not int or steps < 1:
        raise ValueError("positive integer step count required")
    du = end/steps
    state = (0., 0., 0., 0., 0.)
    history = [model.diagnose(0, state)]
    for j in range(steps):
        u = j*du

        def shifted(k, scale):
            return tuple(v + scale*du*d for v, d in zip(state, k))

        k1 = model.rhs(u, state)
        k2 = model.rhs(u + du/2, shifted(k1, 0.5))
        k3 = model.rhs(u + du/2, shifted(k2, 0.5))
        k4 = model.rhs(u + du, shifted(k3, 1))
        state = tuple(v + du*(a+2*b+2*c+d)/6 for v, a, b, c, d in zip(state, k1, k2, k3, k4))
        finite(*state)
        history.append(model.diagnose((j+1)*du, state))
    return history
