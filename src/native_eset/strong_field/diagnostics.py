"""Separate material, null, local leakage and asymptotic tests. No global classifier."""
from __future__ import annotations

import math

from .transport import finite, native_gate, positive


def stress_and_lapse(energy: float, pressure: float, pi: float, radial_gradient: float) -> dict:
    """Isotropic comoving Euler check. radial_gradient is d_r(p+Pi)."""
    finite(energy, pressure, pi, radial_gradient)
    effective = pressure + pi
    inertia = energy + effective
    positive(inertia)
    return dict(rest_energy=energy, spatial_pressure=effective,
                d_log_lapse_dr=-radial_gradient / inertia)


def focusing(*, theta, shear2, vorticity2, ric_nn, div_acceleration,
             expansion, optical_shear2, ric_kk, pi, n_dot_k) -> dict:
    """Timelike and twist-free affine null Raychaudhuri. Ricci inputs are TOTAL."""
    finite(theta, shear2, vorticity2, ric_nn, div_acceleration, expansion, optical_shear2,
           ric_kk, pi, n_dot_k)
    if min(shear2, optical_shear2, vorticity2) < 0 or n_dot_k >= 0:
        raise ValueError("invalid optical norms or future-directed null normalization")
    return dict(dot_theta=-theta**2 / 3 - shear2 + vorticity2 - ric_nn + div_acceleration,
                null_focusing=optical_shear2 + ric_kk,
                d_expansion_d_affine=-expansion**2 / 2 - optical_shear2 - ric_kk,
                delta_Tkk_mem=pi * n_dot_k**2)


def wave_beam(remaining: float, amplitude: float = 0.2) -> dict:
    """Exact vacuum trace-free tidal example on 0 < rho <= 1, not Paper III's spacetime."""
    positive(remaining, amplitude)
    if amplitude >= 0.25 or remaining > 1:
        raise ValueError("require 0 < amplitude < 1/4 and remaining <= 1")
    # Screen Jacobi equation J'' = diag(-a, a) J / rho^2, rho=1-lambda.
    p = (1 + math.sqrt(1 - 4 * amplitude)) / 2
    q = (1 + math.sqrt(1 + 4 * amplitude)) / 2
    rates = (-p / remaining, -q / remaining)
    shear2 = (rates[0] - rates[1])**2 / 2
    optical = focusing(theta=0, shear2=0, vorticity2=0, ric_nn=0, div_acceleration=0,
                       expansion=sum(rates), optical_shear2=shear2, ric_kk=0, pi=0, n_dot_k=-1)
    return dict(remaining=remaining, widths=[remaining**p, remaining**q], ric_kk=0,
                expansion=sum(rates), shear2=shear2, tidal_amplitude=amplitude / remaining**2,
                optical_residual=optical["d_expansion_d_affine"] + (p + q) / remaining**2)


def kerr_probe(mass, spin, r, cos_polar, scale, omega, tau, n=2) -> dict:
    """Kerr control in geometrized units, signed dimensionless spin, BL coordinates."""
    positive(mass, r, scale, tau)
    finite(spin, cos_polar, omega)
    if abs(spin) > 1 or abs(cos_polar) > 1 or r < mass * (1 + math.sqrt(1 - spin**2)):
        raise ValueError("require a Kerr exterior point")
    curvature = 48 * mass**2 / complex(r, mass * spin * cos_polar)**6
    gate = native_gate(curvature.real, curvature.imag, scale, n)
    return dict(spin=spin, radius=r, cos_polar=cos_polar, ir=curvature.real, ip=curvature.imag,
                gate=gate, local_harmonic_leakage=gate / math.hypot(1, omega * tau))


def radiation_difference(times, reference, candidate) -> dict:
    """Matched retarded-time samples in one Bondi frame, one real news component."""
    if len(times) < 2 or not len(times) == len(reference) == len(candidate):
        raise ValueError("matched time series required")
    finite(*times, *reference, *candidate)
    delta = [a - b for a, b in zip(candidate, reference)]
    integral = 0.0
    for i in range(1, len(times)):
        dt = times[i] - times[i-1]
        positive(dt)
        integral += dt * (delta[i]**2 + delta[i-1]**2) / 2
    finite(integral)
    return dict(peak_abs=max(map(abs, delta)), time_l2=math.sqrt(integral))


def transverse_length(arrival, terminal, c, b_star) -> float:
    """Paper II Thm 2.5. None denotes a stipulated infinite end, never missing data."""
    finite(arrival)
    positive(c, b_star)
    if terminal is None:
        return math.inf
    finite(terminal)
    if terminal < arrival:
        raise ValueError("arrival beyond the cut")
    return (terminal - arrival) / (c * b_star)


def gr_threshold_control(pulse, formation, concealment) -> dict:
    """Paper VI Thm A reference labels, never an inference from ESET data."""
    finite(pulse, formation, concealment)
    if formation >= concealment:
        raise ValueError("require formation < concealment")
    return dict(pulse=pulse, black_region=pulse > formation,
                complete_null_infinity=pulse >= concealment,
                unbounded_visible_abs_ir=pulse <= concealment,
                role="EXTERNAL_REFERENCE_CONTROL_ONLY")
