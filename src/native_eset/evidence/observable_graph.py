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


def _label(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def audit(graph: dict[str, Observable], terms: tuple[str, ...]) -> dict:
    """Trace every branch, including unscored ancestors. Sources identify measurements."""
    roots = {}
    nuisance = {}
    active = set()

    def visit(name):
        if not _label(name):
            raise ValueError("invalid observable identifier")
        if name in roots:
            return roots[name]
        if name in active or name not in graph or not name:
            raise ValueError(f"cycle or missing observable: {name}")
        node = graph[name]
        check_data_role(node.role, "REGRESSION_ONLY")
        if not isinstance(node.parents, tuple) or not isinstance(node.nuisance, tuple) or not all(
                _label(key) for key in node.nuisance):
            raise ValueError("invalid parents or nuisance identifiers")
        if not _label(node.unit) or node.kind not in {"measured", "inferred", "derived"}:
            raise ValueError("missing units or invalid kind")
        active.add(name)
        if node.kind == "measured":
            if node.parents or not _label(node.source):
                raise ValueError("measurement requires a source and no parents")
            ids = {node.source}
        else:
            if not node.parents or node.source:
                raise ValueError("inference requires explicit parents")
            ids = set().union(*(visit(p) for p in node.parents))
        active.remove(name)
        nuisance[name] = set(node.nuisance).union(*(nuisance[p] for p in node.parents))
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
    seen_nuisance, shared_nuisance = set(), set()
    for name in terms:
        ids = visit(name)
        if ids & calibration:
            excluded[name] = "calibration ancestry, zero independent weight"
        elif graph[name].kind == "derived":
            excluded[name] = "derived summary, zero additional weight"
        else:
            shared_nuisance.update(seen_nuisance & nuisance[name])
            seen_nuisance.update(nuisance[name])
            shared.update(seen & ids)
            seen.update(ids)
            included.append(name)
    return dict(included=included, excluded=excluded, shared_sources=sorted(shared),
                shared_nuisance=sorted(shared_nuisance),
                nuisance={k: sorted(v) for k, v in nuisance.items()},
                sources={k: sorted(v) for k, v in roots.items()},
                joint_status="BLOCKED" if len(included) != 1 else "SINGLE_SUMMARY_ONLY")


def _real_array(values):
    import numpy as np

    if np.ma.isMaskedArray(values):
        raise ValueError("masked inputs are not supported")
    array = np.asarray(values)
    if array.dtype.kind not in "iuf" or not np.isfinite(array).all():
        raise ValueError("expected finite real numeric entries")
    result = array.astype(float)
    if not np.isfinite(result).all():
        raise ValueError("numeric conversion overflow")
    return result


def _check(matrix, axes, expected_axes, source_sha256):
    import numpy as np

    if not isinstance(source_sha256, str) or not re.fullmatch("[0-9a-f]{64}", source_sha256):
        raise ValueError("missing covariance provenance")
    for labels in (axes, expected_axes):
        if not isinstance(labels, (tuple, list)) or not labels or not all(
                isinstance(pair, (tuple, list)) and len(pair) == 2 and all(map(_label, pair))
                for pair in labels):
            raise ValueError("invalid axis names or units")
    if axes != expected_axes or len({k for k, _ in axes}) != len(axes):
        raise ValueError("wrong order, names or units")
    a = _real_array(matrix)
    n = len(axes)
    if a.shape != (n, n) or (a.diagonal() <= 0).any():
        raise ValueError("invalid covariance or fixed axis")
    scale = np.sqrt(a.diagonal())
    with np.errstate(over="ignore", invalid="ignore"):
        corr = a / scale[:, None] / scale[None, :]
    if not np.isfinite(corr).all() or not np.allclose(corr, corr.T, atol=1e-12, rtol=0):
        raise ValueError("asymmetric covariance")
    if np.max(np.abs(corr)) > 1 + 1e-12:
        raise ValueError("invalid correlation")
    corr = (corr + corr.T) / 2
    eigen = np.linalg.eigvalsh(corr)
    if not np.isfinite(eigen).all() or eigen.min() < -1e-12:
        raise ValueError("indefinite covariance")
    rank = int((eigen > 1e-12).sum())
    report = dict(rank=rank, axes=axes, source_sha256=source_sha256,
                  status="BLOCKED_REDUNDANT" if rank < n else "STRUCTURE_ONLY")
    return report, scale, corr


def covariance_report(matrix, axes, expected_axes, source_sha256):
    """Check structure only. A digest cannot authenticate a covariance."""
    return _check(matrix, axes, expected_axes, source_sha256)[0]


def propagate(matrix, axes, expected_axes, source_sha256, jacobian):
    """Propagate from an independent basis without inverting a singular matrix."""
    import numpy as np

    report, scale, corr = _check(matrix, axes, expected_axes, source_sha256)
    if report["status"] != "STRUCTURE_ONLY":
        raise ValueError("reduce redundant input axes before propagation")
    j = _real_array(jacobian)
    if j.ndim != 2 or not len(j) or j.shape[1] != len(axes):
        raise ValueError("invalid Jacobian")
    # Use the same symmetrized matrix that passed the rank check.
    with np.errstate(over="ignore", invalid="ignore"):
        factor = (j * scale) @ np.linalg.cholesky(corr)
        result = factor @ factor.T
    if not np.isfinite(result).all():
        raise ValueError("nonfinite propagated covariance")
    return result


def aperture_covariance(matrix, axes, source_sha256, theta, scale, mass_gradient):
    """Residuals (predicted angle - angle, M_model(theta*scale) - M_lens).

    Fixed model, gradient in 1e10 Msun/kpc. All distances and lens-fit
    correlations must already be propagated into the three supplied inputs.
    """
    import math

    if not all(math.isfinite(x) for x in (theta, scale, mass_gradient)) or theta <= 0 or scale <= 0:
        raise ValueError("invalid physical aperture")
    expected = (("radius", "arcsec"), ("scale", "kpc/arcsec"), ("mass", "1e10 Msun"))
    return propagate(matrix, axes, expected, source_sha256,
                     [[-1, 0, 0], [mass_gradient * scale, mass_gradient * theta, -1]])
