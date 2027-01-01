"""J2141 issue #84. Development diagnostics only, optional historical dependencies."""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy import integrate, optimize, special


def ring_v2(x: float) -> tuple[float, float]:
    """Newtonian ring quadrature for v²/(GM/Rd), x=R/Rd. No Bessel functions.

    Move the derivative of the planar potential kernel onto the exponential
    surface density. Integrate the cosine-weighted kernel over azimuth, split
    the residual logarithmic singularity and use s=x +/- u² near the split.
    """
    if not math.isfinite(x) or not 0 < x <= 100:
        raise ValueError("outside the ring audit domain")

    def kernel(s):
        ratio2 = ((s - x)/(s + x))**2
        return math.exp(-s)/math.pi * (
            (s*s+x*x)/(s+x)*special.ellipkm1(ratio2) - (s+x)*special.ellipe(1-ratio2)
        )

    def part(sign, width):
        def fn(u):
            return 2*u*kernel(x + sign*u*u)
        return integrate.quad(fn, 0, math.sqrt(width), epsabs=2e-13, epsrel=2e-13)

    low, low_err = part(-1, x)
    high, high_err = part(1, 60)
    return low+high, low_err+high_err


def pair_bounds(radii, baryons, data, errors):
    """All strictly ordered positive radial pairs. No projection or fitting."""
    r, v, y, sigma = (np.asarray(z, dtype=float) for z in (radii, baryons, data, errors))
    if (r.ndim != 1 or len(r) < 2 or not (r.shape == v.shape == y.shape == sigma.shape)
            or not np.isfinite([r, v, y, sigma]).all() or np.any(np.diff(r) <= 0)
            or np.any(r <= 0) or np.any(v <= 0) or np.any(sigma <= 0)):
        raise ValueError("expected ordered positive radii, baryonic speeds and errors")
    rows = []
    for i in range(len(r)):
        for j in range(i+1, len(r)):
            q = v[j] / v[i]
            rows.append(dict(radii_kpc=[r[i], r[j]], ratio=q,
                             lower_bound=(q*y[i]-y[j])/(sigma[j]+q*sigma[i])))
    return rows


def minimax(matrix, data, errors):
    """Minimize the largest absolute pull under 1 <= a1 <= ... <= 1/sqrt(.05).

    Use either diagonal intrinsic velocities or the projected slit operator.
    Independently check primal feasibility before returning the attaining vector.
    """
    design, y, sigma = (np.asarray(z, dtype=float) for z in (matrix, data, errors))
    if (design.ndim != 2 or not min(design.shape) or y.shape != (design.shape[0],)
            or y.shape != sigma.shape or np.any(sigma <= 0)
            or not all(np.isfinite(z).all() for z in (design, y, sigma))):
        raise ValueError("invalid design or observations")
    n = design.shape[1]
    # Nonnegative increments remove the poorly conditioned chain of one
    # constraint per radial bin. A unit increment changes all subsequent bins.
    tails = np.cumsum(design[:, ::-1], axis=1)[:, ::-1]
    cap = 1/math.sqrt(.05)
    lhs = np.vstack([np.column_stack([tails, -sigma]), np.column_stack([-tails, -sigma]),
                     np.r_[np.ones(n), 0.]])
    offset = y - tails[:, 0]
    rhs = np.r_[offset, -offset, cap-1]
    result = optimize.linprog(np.r_[np.zeros(n), 1.], A_ub=lhs, b_ub=rhs,
                              bounds=(0, None), method="highs",
                              options={"primal_feasibility_tolerance": 1e-9,
                                       "dual_feasibility_tolerance": 1e-9})
    if not result.success or not np.isfinite(result.x).all():
        raise ArithmeticError("no finite minimax solution")
    a, k = 1+np.cumsum(result.x[:-1]), float(result.x[-1])
    residuals = (design @ a - y)/sigma
    violation = max(0., 1-min(a), max(a)-cap, np.max(-np.diff(a), initial=0.),
                    abs(np.max(abs(residuals))-k), -k)
    if not math.isfinite(violation) or violation > 2e-7:
        raise ArithmeticError(f"infeasible minimax witness {violation=} {k=} {n=} {residuals=}")
    # For any ||z||_1 <= 1, min_a z.(Ma-y)/sigma bounds the minimax
    # value below. Evaluate that minimum on the increment simplex, using
    # the solver only to propose the signed weights.
    m = y.size
    dual = -result.ineqlin.marginals
    weights = sigma*(dual[:m] - dual[m:2*m])
    weights /= max(1., np.linalg.norm(weights, ord=1))
    w = weights/sigma
    lower = float(-w@offset + (cap-1)*min(0., min(w@tails)))
    if not math.isfinite(lower) or abs(k-lower) > 2e-7:
        raise ArithmeticError("minimax dual gap")
    return dict(max_pull=k, attainment_error=float(violation), witness=a.tolist(),
                dual_weights=weights.tolist(), dual_lower=lower,
                pulls=residuals.tolist(), solver="scipy.linprog/highs", status=int(result.status))


@dataclass(frozen=True)
class Slit:
    """SWELLS II geometry. All lengths are angular (arcsec)."""
    inclination_deg: float = 78.5
    emission_scale: float = 1.51
    seeing_fwhm: float = 0.60
    width: float = 1.0
    sampling: float = 0.593
    outer: float = 12.0

    def operator(self, positions, nr: int, nphi: int):
        """Map intrinsic velocities to emission-weighted line-of-sight means.

        Integrate Gaussian PSF over rectangular detector bins analytically.
        Midpoints in disk-plane radius and periodic azimuth. Apply projection
        to the velocity numerator only, then divide by the convolved flux.
        """
        p = np.asarray(positions, dtype=float)
        if (p.ndim != 1 or not p.size or not np.isfinite(p).all()
                or not 0 < self.inclination_deg < 90
                or not all(math.isfinite(x) and x > 0 for x in
                           (self.emission_scale, self.seeing_fwhm, self.width, self.sampling, self.outer))
                or type(nr) is not int or nr < 2 or type(nphi) is not int or nphi < 4):
            raise ValueError("invalid slit geometry or grid")
        inc = math.radians(self.inclination_deg)
        sigma = self.seeing_fwhm / math.sqrt(8*math.log(2))
        r = (np.arange(nr)+.5)*(self.outer/nr)
        phi = (np.arange(nphi)+.5)*(math.tau/nphi)
        x = r[:, None]*np.cos(phi)
        z = r[:, None]*np.sin(phi)*math.cos(inc)

        def response(offset, width):
            d = abs(offset)
            return special.ndtr((width/2-d)/sigma) - special.ndtr((-width/2-d)/sigma)

        flux = (r*np.exp(-r/self.emission_scale))[:, None] * response(z, self.width)
        projected = math.sin(inc)*np.cos(phi)
        rows = []
        for center in p:
            weights = flux*response(x-center, self.sampling)
            total = weights.sum()
            if not total > 0:
                raise ValueError("zero slit flux")
            rows.append((weights*projected).sum(axis=1)/total)
        return r, np.array(rows)


def projected_pair_bound(design, data, errors):
    """Finite-grid dual check for nonnegative monotone enhancements.

    Every allowed curve is a sum of nonnegative increments times design
    column tails. For each row pair, the minimum tail ratio is a lower
    bound on the predicted ratio. Ignore only exact zero denominators.
    """
    if np.any(design < 0) or not np.isfinite(design).all() or np.any(errors <= 0):
        raise ValueError("positive slit design and uncertainty required")
    tails = np.cumsum(design[:, ::-1], axis=1)[:, ::-1]
    bounds = []
    for i, row in enumerate(tails):
        for j in range(i+1, len(tails)):
            mask = row > 0
            q = float(np.min(tails[j, mask]/row[mask]))
            bound = (q*data[i]-data[j])/(errors[j]+q*errors[i])
            bounds.append(dict(rows=[i, j], ratio=q, lower_bound=bound))
    return max(bounds, key=lambda x: x["lower_bound"])
