"""Diagnostic-only provenance checks. No provider or holdout authorization."""
from __future__ import annotations

from dataclasses import dataclass
import re

from .data_roles import check_data_role


@dataclass(frozen=True)
class Observable:
    kind: str
    unit: str
    parents: tuple[str, ...] = ()
    source: str = ""
    role: str = "REGRESSION"
    nuisance: tuple[str, ...] = ()


def audit(graph: dict[str, Observable], terms: tuple[str, ...]) -> dict:
    """Trace every branch, including unscored ancestors. Sources identify measurements."""
    roots = {}
    active = set()

    def visit(name):
        if name in roots:
            return roots[name]
        if name in active or name not in graph or not name:
            raise ValueError(f"cycle or missing observable: {name}")
        node = graph[name]
        check_data_role(node.role, "REGRESSION_ONLY")
        if not node.unit or node.kind not in {"measured", "inferred", "derived"}:
            raise ValueError("missing units or invalid kind")
        active.add(name)
        if node.kind == "measured":
            if node.parents or not node.source:
                raise ValueError("measurement requires a source and no parents")
            ids = {node.source}
        else:
            if not node.parents or node.source:
                raise ValueError("inference requires explicit parents")
            ids = set().union(*(visit(p) for p in node.parents))
        active.remove(name)
        roots[name] = ids
        return ids

    for key in graph:
        visit(key)
    # Exposure follows the measurement even when an alias has a different role.
    calibration = set().union(*(roots[k] for k, v in graph.items()
                                if v.role in {"CALIBRATION", "PROVIDER_CONSTRUCTION"}))
    if not terms or len(set(terms)) != len(terms):
        raise ValueError("empty or repeated terms")
    included, excluded, shared = [], {}, set()
    seen = set()
    for name in terms:
        ids = visit(name)
        if ids & calibration:
            excluded[name] = "calibration ancestry, zero independent weight"
        elif graph[name].kind == "derived":
            excluded[name] = "derived summary, zero additional weight"
        else:
            shared.update(seen & ids)
            seen.update(ids)
            included.append(name)
    return dict(included=included, excluded=excluded, shared_sources=sorted(shared),
                sources={k: sorted(v) for k, v in roots.items()},
                joint_status="BLOCKED" if len(included) != 1 else "SINGLE_SUMMARY_ONLY")


def covariance_report(matrix, axes, expected_axes, source_sha256):
    """Check a source-labelled matrix in declared (observable, unit) order.

    Work on correlation scale so rank decisions do not depend on physical units.
    This structural check cannot authenticate a covariance or admit a likelihood.
    """
    import numpy as np

    if not re.fullmatch("[0-9a-f]{64}", source_sha256):
        raise ValueError("missing covariance provenance")
    if (not axes or axes != expected_axes or len({k for k, _ in axes}) != len(axes)
            or not all(k and u for k, u in axes)):
        raise ValueError("wrong order, names or units")
    a = np.asarray(matrix, dtype=float)
    n = len(axes)
    if a.shape != (n, n) or not np.isfinite(a).all() or (a.diagonal() <= 0).any():
        raise ValueError("invalid covariance or fixed axis")
    scale = np.sqrt(a.diagonal())
    corr = a / scale[:, None] / scale[None, :]
    if not np.isfinite(corr).all() or not np.allclose(corr, corr.T, atol=1e-12, rtol=0):
        raise ValueError("asymmetric covariance")
    eigen = np.linalg.eigvalsh((corr + corr.T) / 2)
    if eigen.min() < -1e-12:
        raise ValueError("indefinite covariance")
    rank = int((eigen > 1e-12).sum())
    return dict(rank=rank, axes=axes, source_sha256=source_sha256,
                status="BLOCKED_REDUNDANT" if rank < n else "STRUCTURE_ONLY")


def propagate(matrix, axes, expected_axes, source_sha256, jacobian):
    """Linearized propagation, with a single column per shared input."""
    import numpy as np

    covariance_report(matrix, axes, expected_axes, source_sha256)
    j = np.asarray(jacobian, dtype=float)
    if j.ndim != 2 or not len(j) or j.shape[1] != len(axes) or not np.isfinite(j).all():
        raise ValueError("invalid Jacobian")
    result = j @ np.asarray(matrix, dtype=float) @ j.T
    if not np.isfinite(result).all():
        raise ValueError("nonfinite propagated covariance")
    return result


def aperture_covariance(matrix, axes, source_sha256, theta, scale, mass_gradient):
    """Residuals (predicted angle - angle, M_model(theta*scale) - M_lens).

    Fixed model, gradient in 1e10 Msun/kpc. All distances and lens-fit
    correlations must already be propagated into the three supplied inputs.
    """
    expected = (("radius", "arcsec"), ("scale", "kpc/arcsec"), ("mass", "1e10 Msun"))
    return propagate(matrix, axes, expected, source_sha256,
                     [[-1, 0, 0], [mass_gradient * scale, mass_gradient * theta, -1]])
