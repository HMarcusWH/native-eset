"""Frozen June 27 G-D notebook replay, not an ESET physical provider.

Only six independently pinned, externally supplied original files are read.
The two exact notebook code cells are executed in a fresh namespace, not a
caller-supplied program or a reconstructed BVP. No source file is modified.
"""
from __future__ import annotations

import contextlib
import csv
import io
import math
from pathlib import Path
import platform
from types import MappingProxyType

from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

STEM = "addendum_g_gravity_chi_background_residual_solver_v0_1"
AUDIT = "addendum_g_gravity_chi_background_solution_audit_v0_1.json"
SPEC = "addendum_g_gravity_chi_background_residual_solver_spec_v0_1.json"
REALIZATION = "addendum_g_gravity_chi_background_realization_contract_v0_1.json"
SOURCE_PINS = MappingProxyType({
    STEM + ".ipynb": (4586, "a0380d6584c022349c6e59201fae3efb09b91a9b8b5a6b2f66f3d425aa2e099f"),
    STEM + ".csv": (220267, "998a868d75e20335806f297093c66f56658f11b1030648665a50ad280ed2cf12"),
    STEM + ".json": (6737, "03d6b4a9308b2970759fbae585efe6c9c0fb8189fcf04539ed1546f975801011"),
    AUDIT: (8772, "888cae3fafc379c2152a0d50774384b3682788f8cfee2822538973959a224d7e"),
    SPEC: (6727, "9b300b9da71f68bcbbd029130f097954adcf467f2102ac275a62fb417011c684"),
    REALIZATION: (15911, "650790c661870a33d6683c969cbdb8e4d8aac4950a2397491221925fbc4b9eaf"),
})
BACKEND = "legacy-june-gd-variable-f"
THEORY = "HISTORICAL_VARIABLE_F"
MODEL = "GD-RC-BASELINE-01-JUNE27-EXECUTED-Z-BVP"
OBSERVABLE = "historical_gd_background_regression"
SCHEMA = "NATIVE_ESET_HIST002_GD_RECEIPT_V1"
CLAIM = "HISTORICAL_GD_FINITE_GRID_REGRESSION_ONLY_NOT_PHYSICAL_PROVIDER"
COLUMNS = tuple("N a z y_ln_z z_N z_NN y_N y_NN V_wall u_chi Omega_SM Omega_MEM D_BG E2 E "
                "E_N_over_E Fbar_over_F0 Gstar_over_G0 R_z abs_R_z".split())
ROWS = 601
ATOL = 1e-10
RTOL = 1e-9
RESIDUAL_LIMIT = 1e-6
WATCHES = ("G_D_SOL_A_LOW_DENOMINATOR_MARGIN_FLAG", "G_D_SOL_A_GRAVITY_DRIFT_FLAG")
ARTIFACTS = {"trajectory.csv", "run_spec.json", "receipt.json", "receipt.sha256"}


class HistoricalGDIntegrityError(ValueError):
    """Invalid source, output, or receipt; not a theory falsification."""


def require(condition, message):
    if not condition:
        raise HistoricalGDIntegrityError(message)


def source_lock():
    return {name: {"bytes": size, "sha256": sha} for name, (size, sha) in SOURCE_PINS.items()}


def _read_bounded(path, limit):
    require(path.stat().st_size <= limit, "file exceeds budget: " + path.name)
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    require(len(raw) <= limit, "file exceeds budget: " + path.name)
    return raw


def load_sources(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), "regular external G-D source directory required")
    result = {}
    for name, (size, sha) in SOURCE_PINS.items():
        raw = _read_bounded(resolve_regular_file(root, name), size)
        require(len(raw) == size and digest_bytes(raw) == sha, "unapproved G-D source bytes: " + name)
        result[name] = raw
    return result


def run_spec():
    return {"schema": "NATIVE_ESET_HIST002_GD_SPEC_V1", "backend_id": BACKEND,
            "theory_id": THEORY, "finite_model_id": MODEL, "observable": OBSERVABLE,
            "source_lock": source_lock(), "coordinate": "N=ln(a)",
            "frame": "HISTORICAL_VARIABLE_F_FLRW", "gauge": "HOMOGENEOUS_BACKGROUND",
            "unit_convention": "dimensionless archived E and E2; no unit-normalized H0 claim",
            "parameters": {"K0": "1.0", "lambda_U": "1.0", "Omega_m0": "0.3",
                           "Omega_r0": "0.00009", "Omega_MEM0": "0.0"},
            "boundary": {"N_min": "-6", "N_max": "0", "z_N_left": "0", "z_right": "1"},
            "solver": {"method": "original z-state solve_bvp", "initial_nodes": 240,
                       "tolerance": "1e-6", "max_nodes": 20000, "export_rows": ROWS},
            "comparison": {"atol": ATOL, "rtol": RTOL}, "data_use": "REGRESSION",
            "claim_intent": "REGRESSION_ONLY", "claim_boundary": CLAIM}


def parse_table(raw):
    require(len(raw) <= 500_000, "G-D CSV exceeds budget")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    require(tuple(next(reader, [])) == COLUMNS, "G-D column order/schema mismatch")
    rows = []
    for line in reader:
        require(len(rows) < ROWS and len(line) == len(COLUMNS), "G-D row count/width mismatch")
        values = tuple(float(v) for v in line)
        require(all(math.isfinite(v) for v in values), "non-finite G-D cell")
        rows.append(values)
    require(len(rows) == ROWS, "G-D requires exactly 601 rows")
    return rows


def table_bytes(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    return out.getvalue().encode("ascii")


def close(a, b, label):
    require(math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=RTOL, abs_tol=ATOL),
            "G-D numerical mismatch: " + label)


def compare_rows(actual, expected):
    require(len(actual) == len(expected) == ROWS, "G-D row count mismatch")
    exact, maximum_scaled = 0, 0.0
    for i, (a, b) in enumerate(zip(actual, expected)):
        require(len(a) == len(b) == len(COLUMNS), "G-D row width mismatch")
        for name, x, y in zip(COLUMNS, a, b):
            close(x, y, f"{i}:{name}")
            exact += x.hex() == y.hex()
            maximum_scaled = max(maximum_scaled, abs(x-y) / max(ATOL, RTOL * max(abs(x), abs(y))))
    return {"rows": ROWS, "columns": len(COLUMNS), "cells_compared": ROWS * len(COLUMNS),
            "binary64_hex_equal_cells": exact, "max_scaled_comparison_error": maximum_scaled}


def audit_rows(rows):
    """Independent scalar arithmetic, not the notebook's RHS or a continuum proof."""
    require(len(rows) == ROWS, "G-D grid count mismatch")
    min_z, min_d, min_e2, max_g, max_r = math.inf, math.inf, math.inf, 0.0, 0.0
    for i, row in enumerate(rows):
        require(len(row) == len(COLUMNS) and all(math.isfinite(v) for v in row), "invalid G-D row")
        v = dict(zip(COLUMNS, row))
        n, z, p, r = (v[k] for k in ("N", "z", "z_N", "z_NN"))
        require(abs(n - (-6.0 + i / 100.0)) <= 1e-12, "wrong frozen N grid")
        require(z > 0 and p >= -ATOL, "G-D positive/monotone branch gate failed")
        wall = z*z - 1 - 2*math.log(z)
        sm = 0.3*math.exp(-3*n) + 9e-5*math.exp(-4*n)
        a = sm + 3*wall
        d = z*z + 2*z*p - p*p/6
        require(d > 0 and a > 0, "G-D positive denominator/expansion gate failed")
        e2 = a/d
        an = -0.9*math.exp(-3*n) - 36e-5*math.exp(-4*n) + 6*(z-1/z)*p
        dn = 2*z*p + 2*p*p + (2*z-p/3)*r
        q = (an/a - dn/d)/2
        rz = r + (3+q)*p + 6*(z-1/z)/e2 - 6*z*(2+q)
        require(abs(rz) <= RESIDUAL_LIMIT and abs(v["R_z"]) <= RESIDUAL_LIMIT,
                "original scalar residual gate failed")
        derived = {"a": math.exp(n), "y_ln_z": math.log(z), "y_N": p/z, "y_NN": r/z-(p/z)**2,
                   "V_wall": wall, "u_chi": 3*wall, "Omega_SM": sm, "Omega_MEM": 0.0,
                   "D_BG": d, "E2": e2, "E": math.sqrt(e2), "E_N_over_E": q,
                   "Fbar_over_F0": z*z, "Gstar_over_G0": 1/(z*z), "R_z": rz, "abs_R_z": abs(rz)}
        for k, expected in derived.items():
            close(v[k], expected, f"independent algebra {i}:{k}")
        require(v["D_BG"] > 0 and v["E2"] > 0 and v["E"] > 0 and v["Fbar_over_F0"] > 0
                and v["Gstar_over_G0"] > 0, "recorded positivity gate failed")
        min_z, min_d, min_e2 = min(min_z, z), min(min_d, d), min(min_e2, e2)
        max_g, max_r = max(max_g, v["Gstar_over_G0"]), max(max_r, abs(v["R_z"]))
    close(rows[0][COLUMNS.index("z_N")], 0.0, "left Neumann condition")
    close(rows[-1][COLUMNS.index("z")], 1.0, "right chi normalization")
    require(min_d < 0.01 and max_g > 10, "original provider-blocking watches not preserved")
    return {"min_z": min_z, "min_D_BG_independent": min_d, "min_E2_independent": min_e2,
            "max_Gstar_over_G0": max_g, "max_abs_exported_R_z": max_r,
            "E_at_N_0": rows[-1][COLUMNS.index("E")], "provider_blocking_watches": list(WATCHES)}


def execute_original(sources):
    # This guard is deliberately inside the execution path as well as load_sources.
    raw = sources[STEM + ".ipynb"]
    require(digest_bytes(raw) == SOURCE_PINS[STEM + ".ipynb"][1], "unapproved executable notebook")
    nb = strict_loads(raw)
    cells = [c["source"] for c in nb["cells"] if c["cell_type"] == "code"]
    require(len(cells) == 2, "unexpected notebook code inventory")
    try:
        import numpy as np
        import pandas as pd
        import scipy
        from scipy.integrate import solve_bvp
    except ImportError as exc:
        raise HistoricalGDIntegrityError("G-D numerical dependencies unavailable; install the historical extra") from exc
    require(callable(solve_bvp), "SciPy BVP solver unavailable")
    scope = {"__name__": "_frozen_gd_notebook"}
    with contextlib.redirect_stdout(io.StringIO()):
        for i, cell in enumerate(cells, start=1):
            exec(compile("".join(cell), f"<pinned-gd-cell-{i}>", "exec"), scope)

    sol = scope["sol"]
    require(bool(sol.success) and int(sol.status) == 0, "original G-D solver failed")
    solver = {"status": int(sol.status), "iterations": int(sol.niter), "internal_nodes": int(sol.x.size),
              "max_collocation_rms_residual": float(np.max(sol.rms_residuals))}
    check_solver(solver, sources)
    n, z, p, r = (scope[k] for k in ("N", "z", "z_N", "z_NN"))
    arrays = (n, np.exp(n), z, np.log(z), p, r, p/z, r/z-(p/z)**2, scope["V_wall"](z),
              scope["u_chi"](z), scope["omega_sm"](n), np.zeros_like(n), scope["D"], scope["E2"],
              np.sqrt(scope["E2"]), scope["E_N_over_E"], z*z, 1/(z*z), scope["R_z"], abs(scope["R_z"]))
    require(all(v.shape == (ROWS,) and np.all(np.isfinite(v)) for v in arrays), "invalid notebook output grid")
    rows = [tuple(float(v) for v in row) for row in zip(*arrays)]
    environment = {"python": platform.python_version(), "platform": platform.platform(),
                   "machine": platform.machine(), "numpy": np.__version__, "pandas": pd.__version__,
                   "scipy": scipy.__version__}
    return rows, solver, environment


def check_solver(solver, sources):
    meta = strict_loads(sources[STEM + ".json"])["solver_metadata"]
    require(type(solver) is dict and set(solver) == {"status", "iterations", "internal_nodes",
            "max_collocation_rms_residual"}, "solver metadata schema mismatch")
    for k, expected in (("status", meta["solver_status_code"]), ("iterations", meta["n_iterations"]),
                        ("internal_nodes", meta["n_internal_nodes"])):
        require(type(solver[k]) is int and solver[k] == expected, "solver regression mismatch: " + k)
    rms = solver["max_collocation_rms_residual"]
    require(type(rms) is float and 0 <= rms <= RESIDUAL_LIMIT, "collocation residual gate failed")
    close(rms, meta["reported_max_solver_rms_residual"], "solver-reported RMS regression")


def run_id(code, environment):
    require_sha256(code)
    require(type(environment) is dict and set(environment) == {"python", "platform", "machine", "numpy",
            "pandas", "scipy"} and all(type(v) is str and 0 < len(v) <= 256 for v in environment.values()),
            "invalid environment identity")
    return "hist002-gd-" + digest_bytes(canonical_json({"spec": run_spec(), "code_sha256": code,
                                                        "environment": environment}))


def receipt_for(rows, sources, solver, environment, code, output_raw):
    check_solver(solver, sources)
    comparison = compare_rows(rows, parse_table(sources[STEM + ".csv"]))
    metrics = audit_rows(rows)
    return {"schema": SCHEMA, "run_id": run_id(code, environment), "spec_sha256": digest_bytes(canonical_json(run_spec())),
            "code_sha256": code, "source_lock": source_lock(), "environment": environment, "solver": solver,
            "comparison": comparison, "metrics": metrics, "output_files": {
                "run_spec.json": digest_bytes(canonical_json(run_spec())), "trajectory.csv": digest_bytes(output_raw)},
            "claim_boundary": CLAIM, "physical_provider_admitted": False, "physical_outputs_authorized": [],
            "native_v172_equivalence_proved": False, "empirical_validation": "NOT_ESTABLISHED",
            "scientific_authority_promoted": False}


class LegacyGDBackend:
    def run(self, *, source_root, output_root):
        require_capability(BACKEND, THEORY, OBSERVABLE)
        source = Path(source_root)
        output = Path(output_root)
        require(not output.resolve().is_relative_to(source.resolve()), "output must not be inside frozen source")
        sources = load_sources(source)
        rows, solver, environment = execute_original(sources)
        raw = table_bytes(rows)
        receipt = receipt_for(rows, sources, solver, environment, source_tree_digest(), raw)
        require(load_sources(source) == sources, "original source changed during execution")
        final = output / receipt["run_id"]
        final.mkdir(parents=True, exist_ok=False)
        write_immutable(final / "trajectory.csv", raw)
        write_immutable(final / "run_spec.json", canonical_json(run_spec()))
        rec = canonical_json(receipt)
        sha = digest_bytes(rec)
        write_immutable(final / "receipt.sha256", (sha + "\n").encode("ascii"))
        write_immutable(final / "receipt.json", rec)  # Finalized marker, written last.
        return {"status": CLAIM, "run_id": receipt["run_id"], "output_dir": str(final),
                "receipt_sha256": sha, "comparison": receipt["comparison"], "solver": solver,
                "metrics": receipt["metrics"], "physical_provider_admitted": False}


def verify_gd_receipt(path, *, source_root, expected_sha256=None):
    """Verify exact source and current code, all rows, and a fresh original-cell replay."""
    path = Path(path)
    folder = path.parent
    require(path.name == "receipt.json" and not folder.is_symlink(), "regular finalized receipt required")
    require({p.name for p in folder.iterdir()} == ARTIFACTS, "G-D receipt artifact inventory mismatch")
    raw = _read_bounded(resolve_regular_file(folder, "receipt.json"), 150_000)
    sha = digest_bytes(raw)
    if expected_sha256 is not None:
        require(require_sha256(expected_sha256) == sha, "external receipt SHA mismatch")
    require(_read_bounded(resolve_regular_file(folder, "receipt.sha256"), 65) == (sha+"\n").encode("ascii"),
            "receipt sidecar mismatch")
    receipt = strict_loads(raw)
    require(type(receipt) is dict and canonical_json(receipt) == raw and receipt.get("schema") == SCHEMA,
            "wrong or noncanonical G-D receipt schema")
    require(_read_bounded(resolve_regular_file(folder, "run_spec.json"), 64_000) == canonical_json(run_spec()),
            "G-D spec is not the fixed historical contract")
    code = source_tree_digest()
    require(receipt.get("code_sha256") == code, "verify using the exact recorded package source")
    sources = load_sources(source_root)
    output = _read_bounded(resolve_regular_file(folder, "trajectory.csv"), 500_000)
    rows = parse_table(output)
    require(table_bytes(rows) == output, "noncanonical trajectory bytes")
    expected = receipt_for(rows, sources, receipt["solver"], receipt["environment"], code, output)
    require(canonical_json(expected) == raw and folder.name == expected["run_id"],
            "receipt identity, hashes, numeric gates or nonpromotion claims mismatch")
    replay, solver, environment = execute_original(sources)
    comparison = compare_rows(replay, rows)
    audit_rows(replay)
    require(load_sources(source_root) == sources, "original source changed during verification")
    return {"status": "VERIFIED_GD_HISTORICAL_BYTES_AND_FRESH_NOTEBOOK_REPLAY_ONLY", "receipt_sha256": sha,
            "run_id": expected["run_id"], "replay_comparison": comparison, "replay_solver": solver,
            "replay_environment": environment, "integrity_anchor": "EXTERNAL_EXPECTED_DIGEST_MATCHED"
            if expected_sha256 is not None else "SELF_CONTAINED_ONLY", "physical_provider_admitted": False,
            "empirical_validation": "NOT_ESTABLISHED", "note": "Not an authenticated proof of the recorded execution."}
