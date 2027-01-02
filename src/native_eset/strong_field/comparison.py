"""Matched prescribed echoes. No field solution, observational score or provider."""
from __future__ import annotations

from dataclasses import asdict, replace
import math
import warnings

from native_eset.evidence.receipts import canonical_json, digest_bytes
from .collapse import Echo, echo_mesh
from .transport import exponential_step, finite, native_gate


ARMS = {
    "A": "V134_EVEN_TRUNCATED",
    "B": "SYNTHETIC_DUAL_TRUNCATED_CONTROL",
    "C": "V172_FULL_SYNTHETIC_DUAL",
}
GRIDS = (256, 512, 1024, 2048)
GROWTH_EXTENSION = (4096, 8192, 16384, 32768)
CYCLES = 6
SCALES = (1.0, 0.5, 0.1)
BASELINE_TOL = 1e-8
TIE_TOL = 1e-12


def campaign_spec() -> dict:
    return dict(identity="SF-MATCHED-ECHO-1", arms=ARMS.copy(), steps_per_period=GRIDS,
                additional_growth_grids=GROWTH_EXTENSION,
                cycles=CYCLES, gate_power=2, initial_pi=0., dual_scales=SCALES,
                growth_rates=(0., Echo().nu/2), stop_scale=0., temperature=1.,
                reference="integrating factor with independent graded quarter quadrature",
                method="frozen exponential midpoint on quartic quarter mesh",
                coordinate="s=-log(rho), rho in initial remaining proper time units",
                peak="maximum stress on mesh nodes, earliest tie",
                baseline_final_abs_tol=BASELINE_TOL, tie_abs_tol=TIE_TOL)


def _check_scale(d: float) -> None:
    finite(d)
    if not 0 <= d <= 1:
        raise ValueError("synthetic dual scale outside [0,1]")


def gate_extrema(spec: Echo, d: float, start: float) -> dict:
    """Continuous extrema on a whole period starting at a crest. Earliest zero wins."""
    _check_scale(d)
    end = start + spec.period
    omega = math.tau / spec.period

    def crest(s):
        return dict(value=native_gate(math.exp(spec.nu*s), 0, spec.scale), s=s)

    # Squared magnitude is exp(2 nu s) times (cos² + d² sin²).
    # Its maximum is at end. A minimum other than start must occur in the
    # first quarter, since the next trough has a larger exponential envelope.
    low = crest(start)
    if d == 0:
        low = dict(value=0., s=start + spec.period/4)
    else:
        # Stationary phases solve nu*d²*tan² - omega*(1-d²)*tan + nu = 0.
        b = omega*(1-d*d)
        disc = b*b - 4*(spec.nu*d)**2
        if disc > 0:
            angle = math.atan2(b + math.sqrt(disc), 2*spec.nu*d*d)
            s = start + angle/omega
            amplitude = math.exp(spec.nu*s)
            a = native_gate(amplitude*math.cos(angle), d*amplitude*math.sin(angle), spec.scale)
            if a < low["value"]:
                low = dict(value=a, s=s)
    return dict(minimum=low, maximum=crest(end))


def _deltas(values: dict) -> dict:
    return {"B-A": values["B"]-values["A"], "C-B": values["C"]-values["B"],
            "C-A": values["C"]-values["A"]}


def matched_history(spec: Echo, dual_scale: float, steps: int, cycles: int = CYCLES,
                    initial_pi: float = 0.) -> dict:
    """All arms share the same midpoints. No continuation of C through Z=0."""
    _check_scale(dual_scale)
    finite(initial_pi)
    if type(cycles) is not int or cycles < 1:
        raise ValueError("positive integer cycles required")
    phase = echo_mesh(spec.period, steps)
    state = dict.fromkeys(ARMS, initial_pi)
    records = []
    for period in range(cycles):
        start = period*spec.period
        peaks = {a: dict(pi=p, s=start) for a, p in state.items()}
        log_transfer = dict.fromkeys(ARMS, 0.)
        for lo, hi in zip(phase, phase[1:]):
            # Includes a zero at the end of a cell even when no midpoint
            # lands there. Never infer a crossing from rounded cos(pi/2).
            if dual_scale == 0 and hi >= spec.period/4:
                return dict(status="BLOCKED_ZERO_MATCHING", periods=records,
                            event_s=spec.period/4, last_safe_s=start+lo,
                            last_safe_pi=state, full_endpoint=None)
            ds = hi-lo
            data = spec.sample(start+lo+ds/2, dual_scale)
            rho = data["rho"]
            drive, full_rate = data["law"].coefficients()
            simple_rate = 1/data["tau_over_rho"]
            rates = (simple_rate, simple_rate, full_rate*rho)
            drives = (data["legacy_target"]*simple_rate, drive*rho, drive*rho)
            for arm, source, rate in zip(ARMS, drives, rates):
                state[arm] = exponential_step(state[arm], source, rate, ds)
                # Preserve the product order of the #85 tangent calculation.
                log_transfer[arm] -= ds*rho*full_rate if arm == "C" else ds*simple_rate
                if state[arm] > peaks[arm]["pi"]:
                    peaks[arm] = dict(pi=state[arm], s=start+hi)
        records.append(dict(period=period+1, end_s=start+spec.period, pi=state.copy(),
                            transfer={k: math.exp(v) for k, v in log_transfer.items()},
                            gates=dict(A=gate_extrema(spec, 0., start),
                                       B_and_C=gate_extrema(spec, dual_scale, start)),
                            sampled_peak=peaks, endpoint_delta=_deltas(state),
                            peak_delta=_deltas({a: p["pi"] for a, p in peaks.items()})))
    return dict(status="FINITE_WINDOW_ONLY", periods=records)


def integral_reference(spec: Echo, dual_scale: float, cycles: int = CYCLES) -> list[dict]:
    """Integrating factor evaluated without the ODE sampler, gate rates or stepper."""
    from scipy.integrate import IntegrationWarning, quad

    _check_scale(dual_scale)
    if dual_scale == 0:
        raise ValueError("matching at the first zero is undefined")
    if type(cycles) is not int or cycles < 1:
        raise ValueError("positive integer cycles required")

    def primitive(s):
        u = spec.theta0*math.exp(-s)
        return (spec.q*math.asinh(spec.q/u) - math.hypot(spec.q, u))/(3*spec.alpha)

    def activation(s, d):
        phase = math.tau*s/spec.period
        norm2 = math.cos(phase)**2 + (d*math.sin(phase))**2
        return norm2/(norm2 + (spec.scale*math.exp(-spec.nu*s))**2)

    def weight(s, end, arm):
        value = math.exp(primitive(s)-primitive(end))
        if arm == "C":
            value *= math.exp((spec.q+spec.growth)*(end-s)/2)
            value *= math.sqrt(activation(end, dual_scale)/activation(s, dual_scale))
        return value

    def kernel(s, end, arm):
        a = activation(s, 0. if arm == "A" else dual_scale)
        return spec.q*spec.modulus0*math.exp(spec.growth*s)*a*weight(s, end, arm)

    state = dict.fromkeys(ARMS, 0.)
    errors = dict.fromkeys(ARMS, 0.)
    records = []
    with warnings.catch_warnings():
        warnings.simplefilter("error", IntegrationWarning)
        for period in range(cycles):
            start = period*spec.period
            end = (period+1)*spec.period
            transfer = {}
            for arm in ARMS:
                transfer[arm] = weight(start, end, arm)
                parts, estimates = [], []
                for i in range(4):
                    # Integrate outwards from each signed zero to capture narrow dips.
                    center = start + (i + 1 - i % 2)*spec.period/4
                    direction = 1 if i % 2 else -1

                    def transformed(u):
                        s = center + direction*spec.period*u**4/4
                        return spec.period*u**3*kernel(s, end, arm)

                    val, err = quad(transformed, 0., 1., epsabs=2e-15, epsrel=2e-13)
                    parts.append(val)
                    estimates.append(err)
                state[arm] = transfer[arm]*state[arm] + math.fsum(parts)
                errors[arm] = transfer[arm]*errors[arm] + math.fsum(estimates)
                finite(state[arm], errors[arm], transfer[arm])
            records.append(dict(period=period+1, pi=state.copy(), transfer=transfer,
                                quadrature_estimate=errors.copy(), endpoint_delta=_deltas(state)))
    return records


def _label(delta: float, estimates: tuple[float, ...]) -> str:
    """Compare the reference sign with the two finest estimates, without forcing a sign."""
    values = (delta,) + estimates
    if max(map(abs, values)) <= TIE_TOL:
        return "TIE"
    if min(values) > TIE_TOL:
        return "POSITIVE"
    if max(values) < -TIE_TOL:
        return "NEGATIVE"
    return "UNRESOLVED"


def _identity(data: dict) -> str:
    return digest_bytes(canonical_json(data))


def compare_profile(spec: Echo, d: float, campaign_id: str) -> dict:
    """A numerical comparison of one prescribed profile, with all refinements retained."""
    reference = integral_reference(spec, d)
    grids = GRIDS + (GROWTH_EXTENSION if spec.growth else ())
    inputs = dict(campaign_id=campaign_id, echo=asdict(spec), dual_scale=d)
    profile_id = _identity(inputs)
    convergence = []
    periods = []
    for steps in grids:
        previous = periods
        periods = matched_history(spec, d, steps)["periods"]
        final = periods[-1]["pi"]
        errors = {a: abs(final[a]-reference[-1]["pi"][a]) for a in ARMS}
        convergence.append(dict(steps=steps, grid_id=_identity(dict(profile_id=profile_id, steps=steps)),
                                final_pi=final, final_abs_error=errors,
                                max_period_abs_error={a: max(abs(row["pi"][a]-ref["pi"][a])
                                                             for row, ref in zip(periods, reference))
                                                      for a in ARMS}))
    decreasing = {a: all(x["final_abs_error"][a] > y["final_abs_error"][a]
                         for x, y in zip(convergence, convergence[1:])) for a in ARMS}
    resolved = all(decreasing.values()) and max(errors.values()) < BASELINE_TOL
    baseline = spec == Echo() and d == 1.
    if baseline and not resolved:
        raise ArithmeticError("matched baseline failed the frozen sixth-period convergence test")
    for row, prior, ref in zip(periods, previous, reference):
        row["endpoint_signs"] = {
            k: _label(value, (prior["endpoint_delta"][k], row["endpoint_delta"][k]))
            for k, value in ref["endpoint_delta"].items()
        }
        row["peak_signs"] = {
            k: _label(value, (prior["peak_delta"][k],)) for k, value in row["peak_delta"].items()
        }
    delta = reference[-1]["endpoint_delta"]
    share = None
    if resolved and periods[-1]["endpoint_signs"]["C-A"] in {"POSITIVE", "NEGATIVE"}:
        share = delta["C-B"]/delta["C-A"]
    peaks = {a: max((p["sampled_peak"][a] for p in periods), key=lambda v: v["pi"]) for a in ARMS}
    return dict(inputs=inputs, profile_id=profile_id, baseline=baseline, convergence=convergence,
                endpoint_test="PASS" if resolved else "INCONCLUSIVE", strictly_decreasing=decreasing,
                periods=periods, reference=reference, peak_over_window=peaks,
                ordered_final_transport_share=share)


def run_campaign(campaign_id: str) -> dict:
    spec = Echo()
    profiles = [compare_profile(replace(spec, growth=g), d, campaign_id)
                for g in (0., spec.nu/2) for d in SCALES]
    boundary = matched_history(spec, 0., GRIDS[-1])
    if boundary["status"] != "BLOCKED_ZERO_MATCHING" or boundary["full_endpoint"] is not None:
        raise ArithmeticError("unapproved continuation across zero viscosity")
    inputs = dict(campaign_id=campaign_id, echo=asdict(spec), dual_scale=0., steps=GRIDS[-1])
    return dict(profiles=profiles, zero_dual=dict(**boundary, inputs=inputs, profile_id=_identity(inputs)),
                scope="PRESCRIBED_SCALAR_ONLY", backreaction=False,
                interpretation="A to B to C only. No reverse decomposition or spacetime stability inference.")
