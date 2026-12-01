"""Source-derived lower-baryon P1R execution; never a physical provider.

The sealed graph identifies the finite instance, but the original STEP11
identity payload, wrapper and trajectory were not recovered. The adapter's
new core and scientific identity are distinct from the recorded identity.
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, replace
import math
from pathlib import Path
import platform

from native_eset.backends import v172 as parent
from native_eset.backends.api import BackgroundOutput
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, source_tree_digest, write_immutable
from native_eset.identity import ScientificIdentity
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-v1.7.2-one-map-lower-baryon-successor"
THEORY = parent.THEORY
OBSERVABLE = "p1r_successor_internal_background_execution"
CLAIM = "P1R_SUCCESSOR_SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_PHYSICAL_PROVIDER"
SCHEMA = "NATIVE_ESET_P1R_SUCCESSOR_RECEIPT_V1"
INSTANCE = "eset:instance:p1r-rerooted-lowerbaryon-successor-2026-09-26"
RECORDED_IDENTITY = "110d6d25fc8fe01132f686706e4ec8fd8c574972672aa1e708e82b557be2c0d2"
GRAPH_SHA256 = "163de068decc50d5339daa0a3fa4d38441f2441bf414a3131267ea02b312bc31"
GRAPH_RELEASE = "0.16.39"
BRANCHES = "branches.jsonl"
STEP11 = "P1R_LowerBaryon_Successor_Normalization_Report_v0_1.md"
BRANCHES_PIN = (42351, "1db3c8e89eefba7475d77cbe99457c02fd3dca4e0140105970b9a6e5745a26e6")
STEP11_PIN = (1473, "7893c70fcfa02ca9abec1a4527818d4f6ebf3696689335b2554418383a770627")
RHO_B = 0.13264757549
M2 = 0.2785311194501363  # exact sealed graph binary64 value
FIXED_MASS_H = 0.996836897867265
RECORDED_H = 0.999999999999956
ROOT_XTOL = 2e-12
ROOT_RTOL = 2e-12
REPORT_ATOL = 1e-10  # finite comparison, not a continuum bound
ARTIFACTS = frozenset({"trajectory.csv", "run_spec.json", "acceptance.json", "receipt.json", "receipt.sha256"})


class SuccessorIntegrityError(ValueError):
    """Invalid successor input, identity, numerical gate or receipt."""


def require(condition, label):
    if not condition:
        raise SuccessorIntegrityError(label)


def _pinned(root, name, pin):
    path = resolve_regular_file(root, name)
    size, digest = pin
    require(path.stat().st_size == size, "successor source size mismatch: " + name)
    with path.open("rb") as stream:
        raw = stream.read(size + 1)
    require(len(raw) == size and parent.sha(raw) == digest, "successor source SHA mismatch: " + name)
    return raw


def read_authority(source_root):
    """Verify one sealed partition and exact report; not a full resolver run."""
    root = Path(source_root)
    require(root.is_dir() and not root.is_symlink(), "explicit successor source directory required")
    lock = strict_loads((Path(__file__).resolve().parents[1] / "graph/graph_snapshot.lock.json").read_bytes())
    require(lock["graph_sha256"] == GRAPH_SHA256 and lock["release_version"] == GRAPH_RELEASE,
            "successor graph authority changed; reconcile explicitly")
    require([r["sha256"] for r in lock["files"] if r["name"] == BRANCHES] == [BRANCHES_PIN[1]],
            "successor partition differs from graph lock")
    raw = _pinned(root, BRANCHES, BRANCHES_PIN)
    report = _pinned(root, STEP11, STEP11_PIN)
    records = [strict_loads(line) for line in raw.splitlines() if line.strip()]
    require(len({r["id"] for r in records}) == len(records), "duplicate graph record")
    matches = [r for r in records if r["id"] == INSTANCE]
    require(len(matches) == 1, "missing unique recorded successor instance")
    record = matches[0]
    require(record["type"] == "FiniteInstance" and record["status"] == "CANDIDATE"
            and record["identity_sha256"] == RECORDED_IDENTITY
            and record["parent_finite_instance"] == "eset:instance:vc1-base-mem-p1r-cdm-v0.1"
            and record["scope"] == "SEPARATE_SUCCESSOR_IDENTITY__PARENT_NOT_SUPERSEDED"
            and record["rho_b_0"] == RHO_B and record["m_chi_squared"] == M2
            and record["H0_rerooted"] == RECORDED_H
            and record["provider_admitted_globally"] is False and record["validated"] is False,
            "recorded successor identity or claim mismatch")
    require(b"0.996836897867265" in report and b"0.2785311194501363" in report,
            "STEP11 normalization report mismatch")
    return {"record": record, "partition_sha256": parent.sha(raw), "step11_sha256": parent.sha(report)}


def derive_core(members):
    """Construct new family/core using original canonicalization, not old identity inheritance."""
    source = strict_loads(members[parent.CORE_FILE])
    require(source["parameters"]["rho_b_0"] == 0.15 and source["finite_instance"]["m_chi2"] == 0.2759152798910502,
            "unexpected parent normalization")
    family = {k: v for k, v in source.items()
              if k not in {"family_contract_sha256", "finite_instance", "core_contract_sha256"}}
    family["parameters"] = {**family["parameters"], "rho_b_0": RHO_B}
    fh = parent.semantic(family)
    instance = {**source["finite_instance"], "family_contract_sha256": fh, "m_chi2": M2}
    ch = parent.semantic(instance)
    require(fh != parent.FAMILY and ch != parent.CORE, "successor must not reuse parent core/family")
    return {**family, "family_contract_sha256": fh, "finite_instance": instance, "core_contract_sha256": ch}


def _identity(core):
    return ScientificIdentity(theory_id=THEORY, equation_source_sha256=parent.PINS[parent.PAPER][1],
        constitutive_id=core["family_contract_sha256"], species_id="VC1_DECLARED_SPECIES_WITH_CONVENTIONAL_CDM",
        initial_condition_id=core["core_contract_sha256"],
        parameters={k: str(v) for k, v in {**core["parameters"], "m_chi2": M2, "U_off": 0.0}.items()},
        enabled_modules=("BASE", "MEM", "P1R", "CONVENTIONAL_CDM"))


def successor_identity(source_archive, source_root):
    read_authority(source_root)
    return _identity(derive_core(parent.read_sources(source_archive)))


def _target(node):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    return None


def _original_campaign(members, mod, p):
    """Run unchanged original main statements through the gate ledger.

    Exact SHA-locked source only. The caller supplies the lower-baryon
    Parameters object. Reexecute the source root separately, then keep the
    sealed recorded mass for the finite-grid campaign. Stop before the
    original summary/output writer so no parent claim or file is inherited.
    """
    require(parent.sha(members[parent.SOURCE]) == parent.PINS[parent.SOURCE][1], "wrong original producer")
    tree = ast.parse(members[parent.SOURCE])
    main = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
    require(len(main) == 1, "unexpected producer main")
    body = main[0].body
    require(_target(body[0]) == "p", "unexpected original initialization")
    root = [i for i, n in enumerate(body) if _target(n) == "m2"]
    gates = [i for i, n in enumerate(body) if _target(n) == "gates"]
    require(len(root) == len(gates) == 1 and 0 < root[0] < gates[0], "unexpected original gate structure")
    namespace = dict(mod.__dict__)
    namespace["p"] = p
    # Execute exact family construction and exact normalization statement once.
    for nodes in (body[1:root[0]+1],):
        exec(compile(ast.Module(body=nodes, type_ignores=[]), mod.__file__, "exec"), namespace)
    fresh = float(namespace["m2"])
    log_error = abs(math.log(fresh) - math.log(M2))
    require(1e-4 <= fresh <= 2 and log_error <= ROOT_XTOL + ROOT_RTOL*abs(math.log(M2)),
            "fresh root differs from sealed reference beyond original root tolerance")
    fresh_h = float(mod.final_h(fresh, p))
    require(abs(fresh_h - 1) < REPORT_ATOL, "fresh root fails endpoint normalization")
    namespace["m2"] = M2
    # Execute the remaining original numerical audit through all 31 gate expressions.
    exec(compile(ast.Module(body=body[root[0]+1:gates[0]+1], type_ignores=[]), mod.__file__, "exec"), namespace)
    expected = strict_loads(members[parent.AUDIT_FILE])["gates"]
    actual = {k: bool(v) for k, v in namespace["gates"].items()}
    require(len(actual) == 31 and set(actual) == set(expected), "original gate inventory mismatch")
    require(all(actual.values()), "successor original gates failed: " + ", ".join(k for k, v in actual.items() if not v))
    return namespace, fresh, fresh_h, log_error, actual


def _solve(mod, np, p, grid, m2):
    sol = mod.solve(m2, p, "Radau", grid)
    require(sol.success and np.array_equal(sol.t, grid) and np.all(np.isfinite(sol.y)), "successor Radau failure")
    return sol


def _off_controls(mod, np, p, grid, base):
    """Same fixed homogeneous recovery controls as parent, no re-root/refit."""
    cases = {
        "MEM_OFF": replace(p, cMEM2_late=0.0),
        "SHEAR_OFF": replace(p, cT2=0.0),
        "SCALAR_OFF": replace(p, chi_i=0.0, v_i=0.0),
        "MATERIAL_OFF": replace(p, material_mass_0=0.0, cMEM2_late=0.0, cT2=0.0),
        "GR_OFF": replace(p, material_mass_0=0.0, cMEM2_late=0.0, cT2=0.0, chi_i=0.0, v_i=0.0),
    }
    result = {}
    for name, cfg in cases.items():
        sol = _solve(mod, np, cfg, grid, M2)
        if name in {"MEM_OFF", "MATERIAL_OFF", "GR_OFF"}:
            require(np.all(sol.y[3] == 0) and np.all(sol.y[2] == cfg.s_i), "MEM off not invariant: " + name)
        if name in {"SCALAR_OFF", "GR_OFF"}:
            require(np.all(sol.y[:2] == 0), "scalar off not invariant: " + name)
        if name == "SHEAR_OFF":
            require(np.array_equal(sol.y, base.y), "homogeneous shear off altered evolution")
        residual = 0.0
        for i, n in enumerate(grid):
            n = float(n)
            chi, v, s, rp = map(float, sol.y[:, i])
            bg = mod.background(n, sol.y[:, i], M2, cfg)
            sp = mod.species(n, cfg)
            rr = sp["rho_gamma"] + sp["rho_electron_positron"] + sp["rho_nu_massless"]
            pr = (sp["rho_gamma"] + sp["rho_nu_massless"]) / 3 + sp["p_electron_positron"]
            rm = sp["rho_b"] + sp["rho_cdm"]
            material = cfg.material_mass_0 * math.exp(cfg.gamma_s * s) * math.exp(-3*n*(1+cfg.c_b2))
            w = (1 + cfg.c_b2) * material
            h2 = (rr + rm + material + M2*chi**2/2)/(3-v*v/2)
            h = -(rm + rr + pr + h2*v*v + w + rp*w)/(2*h2)
            require(math.isfinite(h2) and h2 > 0 and math.isfinite(h), "off-control domain")
            residual = max(residual, abs(bg["H2"]-h2)/h2, abs(bg["h"]-h))
            if name in {"MEM_OFF", "MATERIAL_OFF", "GR_OFF"}:
                require(bg["Pi"] == bg["zeta"] == 0, "MEM stress not zero: " + name)
            if name in {"SHEAR_OFF", "MATERIAL_OFF", "GR_OFF"}:
                require(bg["mu"] == 0, "shear stress not zero: " + name)
            if name in {"MATERIAL_OFF", "GR_OFF"}:
                require(bg["material"] == bg["p_material"] == bg["w_material"] == 0, "material source not zero")
            if name == "GR_OFF":
                require(math.isclose(bg["H2"], (rr+rm)/3, rel_tol=1e-12), "GR density constraint mismatch")
        require(residual < 1e-12, "off-control constraint discrepancy: " + name)
        result[name] = {"status": "PASS", "rows": len(grid), "max_constraint_or_h_residual": residual}
    return result


@dataclass(frozen=True)
class SuccessorReplay:
    rows: tuple
    core: dict
    acceptance: dict
    environment: dict


def replay_successor(source_archive, source_root, identity):
    """Fresh full finite campaign at the recorded mass; original oracle unavailable."""
    require_capability(BACKEND, THEORY, OBSERVABLE)
    authority = read_authority(source_root)
    members = parent.read_sources(source_archive)
    core = derive_core(members)
    require(type(identity) is ScientificIdentity and identity == _identity(core), "wrong successor scientific identity")
    with parent._original_module(members) as (mod, np, scipy):
        p = replace(mod.Parameters(), rho_b_0=RHO_B)
        require(asdict(p) == core["parameters"], "successor parameter binding mismatch")
        audit, fresh, fresh_h, log_error, gates = _original_campaign(members, mod, p)
        require(audit["family_hash"] == core["family_contract_sha256"] and audit["core_hash"] == core["core_contract_sha256"],
                "independently derived successor core differs from original serialization")
        grid, radau, rec = audit["grid"], audit["radau"], audit["rec"]
        require(len(rec) == parent.NROWS and all(tuple(r) == parent.COLUMNS for r in rec), "successor output schema mismatch")
        require(np.array_equal(radau.t, grid) and np.all(np.isfinite(radau.y)), "successor Radau grid failure")
        require(np.array_equal(audit["dop"].t, grid) and np.all(np.isfinite(audit["dop"].y)), "successor DOP853 grid failure")
        require(all(audit[key]["success"] and np.array_equal(audit[key]["t"], grid) and np.all(np.isfinite(audit[key]["y"]))
                    for key in ("rk4_raw", "rk4_half")), "successor RK4 grid failure")
        rows = tuple(tuple(float(r[k]) for k in parent.COLUMNS) for r in rec)
        require(all(math.isfinite(x) for r in rows for x in r), "nonfinite successor trajectory")
        fixed_sol = _solve(mod, np, p, grid, 0.2759152798910502)
        fixed = mod.rows(fixed_sol, 0.2759152798910502, p)
        final = float(rec[-1]["H"])
        fixed_h = float(fixed[-1]["H"])
        require(abs(fixed_h-FIXED_MASS_H) < REPORT_ATOL and abs(fixed_h-1) > REPORT_ATOL,
                "fixed-mass negative diagnostic not reproduced")
        require(abs(final-RECORDED_H) < REPORT_ATOL and abs(final-1) < REPORT_ATOL, "recorded successor endpoint mismatch")
        diff = [abs(a["H"]-b["H"])/a["H"] for a, b in zip(rec, fixed)]
        require(abs(max(diff)-0.003163102133) < REPORT_ATOL, "STEP11 full-domain H difference mismatch")
        early = max(d for r, d in zip(rec, diff) if r["N"] <= -18)
        require(early < REPORT_ATOL, "STEP11 early H difference mismatch")
        density_ratio = max(abs(r["rho_b"]/(0.15*math.exp(-3*r["N"]))-RHO_B/0.15) for r in rec)
        require(density_ratio < 1e-12, "actual baryon density not rebound")
        independent = parent.audit_algebra(rows, core)
        require(all(math.isfinite(float(x)) and x >= 0 for r in audit["residuals"] for x in r.values()),
                "nonfinite original residual")
        controls = _off_controls(mod, np, p, grid, radau)
        environment = {"python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
                       "numpy": np.__version__, "scipy": scipy.__version__}
    require(read_authority(source_root) == authority and parent.read_sources(source_archive) == members,
            "source changed during successor campaign")
    acceptance = {"scope": CLAIM, "rows": parent.NROWS, "columns": len(parent.COLUMNS),
        "original_successor_oracle_comparison": "NOT_RUN_ORACLE_NOT_RECOVERED",
        "original_successor_identity_payload_verified": False,
        "recorded_identity_sha256": RECORDED_IDENTITY, "adapter_identity_sha256": identity.content_sha256(),
        "normalization": {"recorded_m2": M2, "recorded_m2_hex": M2.hex(), "fresh_root_m2": fresh,
            "fresh_root_hex": fresh.hex(), "binary64_root_equal": fresh.hex() == M2.hex(), "log_root_difference": log_error,
            "fresh_root_H0": fresh_h, "recorded_mass_H0": final, "fixed_parent_mass_H0": fixed_h,
            "fixed_mass_is_diagnostic_only": True, "root_scan": audit["root_audit"],
            "max_relative_H_difference_N_le_minus18": early, "max_relative_H_difference_full": max(diff)},
        "baryon_rebound_max_ratio_error": density_ratio, "original_gates": gates, "cross_solver": audit["cross"],
        "initial_surface_sensitivity": audit["boundary_sensitivity"], "original_residuals": audit["residual_max"],
        "independent_residuals": independent, "off_controls": controls,
        "later_99_point_thermal_hardening": "NOT_RUN", "D_over_H_validation_weight": 0,
        "physical_provider_admitted": False, "physical_outputs_authorized": [], "validation": "NOT_ESTABLISHED",
        "canonical_graph_mutated": False, "downstream_authority_inherited": False}
    return SuccessorReplay(rows, core, acceptance, environment)


class NativeV172SuccessorBackend:
    """Separate finite-instance adapter. Never emits provider-normalized predictions."""
    def solve(self, identity: ScientificIdentity, *, source_archive=None, source_root=None) -> BackgroundOutput:
        require(source_archive is not None and source_root is not None, "explicit exact external successor sources required")
        result = replay_successor(source_archive, source_root, identity)
        return BackgroundOutput(source_identity=identity.content_sha256(), metadata={"claim_boundary": CLAIM,
            "recorded_successor_identity_sha256": RECORDED_IDENTITY, "core_sha256": result.core["core_contract_sha256"],
            "coordinate": "N=ln(a)", "unit": "H/H_star, input-anchored normalization",
            "physical_provider_admitted": "false", "original_successor_oracle": "NOT_RECOVERED",
            "validation": "NOT_ESTABLISHED"}, independent_coordinate=tuple(r[0] for r in result.rows),
            normalized_hubble=tuple(r[parent.COLUMNS.index("H")] for r in result.rows),
            residuals=result.acceptance["original_residuals"], internal_only=True)


def run_spec(identity, core):
    return {"schema": "NATIVE_ESET_P1R_SUCCESSOR_RUN_SPEC_V1", "backend_id": BACKEND, "theory_id": THEORY,
        "observable": OBSERVABLE, "scope": CLAIM, "recorded_finite_instance": INSTANCE,
        "recorded_identity_sha256": RECORDED_IDENTITY, "recorded_identity_payload_recovered": False,
        "adapter_identity_sha256": identity.content_sha256(), "parent_identity_sha256": parent.CANDIDATE,
        "core_sha256": core["core_contract_sha256"], "family_sha256": core["family_contract_sha256"],
        "source_archive_sha256": parent.ARCHIVE_SHA256, "source_member_sha256s": {k: v[1] for k, v in parent.PINS.items()},
        "graph_reference_sha256": GRAPH_SHA256, "graph_partition_sha256": BRANCHES_PIN[1], "step11_report_sha256": STEP11_PIN[1],
        "rho_b_0": str(RHO_B), "m_chi2": str(M2), "m_chi2_hex": M2.hex(), "D_over_H_validation_weight": 0,
        "data_role": "CALIBRATION_CONDITIONED_INTERNAL_EXECUTION_NOT_HELD_OUT", "physical_provider_admitted": False,
        "original_successor_trajectory_recovered": False, "frame": "FIXED_REDUCED_PLANCK_MASS_EINSTEIN_FRAME",
        "coordinate": "N=ln(a)", "unit": "H/H_star, input-anchored normalization"}


def _artifacts(replay, identity, code):
    require_sha256(code)
    spec = canonical_json(run_spec(identity, replay.core))
    outputs = {"trajectory.csv": parent.trajectory_bytes(replay.rows), "run_spec.json": spec,
               "acceptance.json": canonical_json(replay.acceptance)}
    spec_sha = parent.sha(spec)
    run_id = "p1r-successor-" + parent.semantic({"spec_sha256": spec_sha, "code_sha256": code,
                                                "environment": replay.environment})
    receipt = {"schema": SCHEMA, "run_id": run_id, "spec_sha256": spec_sha, "code_sha256": code,
        "environment": replay.environment, "output_files": {k: parent.sha(v) for k, v in outputs.items()},
        "claim_boundary": CLAIM, "physical_provider_admitted": False, "physical_outputs_authorized": [],
        "empirical_validation": "NOT_ESTABLISHED", "production_scoring_authorized": False,
        "scientific_authority_promoted": False, "D_over_H_validation_weight": 0,
        "original_successor_oracle_comparison": "NOT_RUN_ORACLE_NOT_RECOVERED"}
    raw = canonical_json(receipt)
    return receipt, {**outputs, "receipt.sha256": (parent.sha(raw)+"\n").encode("ascii"), "receipt.json": raw}


def run_successor(source_archive, source_root, identity, output_root):
    code = source_tree_digest()
    replay = replay_successor(source_archive, source_root, identity)
    require(source_tree_digest() == code, "package code changed during execution")
    receipt, files = _artifacts(replay, identity, code)
    root = Path(output_root)
    require(not root.is_symlink(), "symlink output root denied")
    folder = root / receipt["run_id"]
    folder.mkdir(parents=True, exist_ok=False)
    try:
        for name, raw in files.items():
            write_immutable(folder/name, raw)
    except BaseException:
        for name in files:
            (folder/name).unlink(missing_ok=True)
        folder.rmdir()
        raise
    return {"status": CLAIM, "output_dir": str(folder), "receipt_sha256": parent.sha(files["receipt.json"]),
            "run_id": receipt["run_id"], "original_gates_passed": 31, "off_controls_passed": 5,
            "original_successor_oracle_comparison": "NOT_RUN_ORACLE_NOT_RECOVERED", "physical_provider_admitted": False}


def verify_successor_receipt(source_archive, source_root, identity, path, *, expected_sha256=None):
    path = Path(path)
    folder = path.parent
    require(path.name == "receipt.json" and folder.is_dir() and not folder.is_symlink(), "invalid successor receipt path")
    require({p.name for p in folder.iterdir()} == ARTIFACTS, "wrong successor receipt inventory")
    def read(name, limit):
        f = resolve_regular_file(folder, name)
        require(f.stat().st_size <= limit, "successor artifact size exceeded")
        with f.open("rb") as stream:
            raw = stream.read(limit+1)
        require(len(raw) <= limit, "successor artifact grew beyond limit")
        return raw
    actual = {name: read(name, 3_000_000 if name == "trajectory.csv" else 150_000) for name in ARTIFACTS}
    digest = parent.sha(actual["receipt.json"])
    require(expected_sha256 is None or require_sha256(expected_sha256) == digest, "external successor receipt digest mismatch")
    require(actual["receipt.sha256"] == (digest+"\n").encode("ascii"), "successor receipt sidecar mismatch")
    record = strict_loads(actual["receipt.json"])
    require(type(record) is dict and canonical_json(record) == actual["receipt.json"] and record.get("schema") == SCHEMA,
            "wrong successor receipt schema")
    code = source_tree_digest()
    require(record.get("code_sha256") == code, "verify with exact recorded package")
    require(record.get("physical_provider_admitted") is False and record.get("claim_boundary") == CLAIM
            and record.get("physical_outputs_authorized") == [] and record.get("D_over_H_validation_weight") == 0,
            "successor receipt claim firewall mismatch")
    parent._table(actual["trajectory.csv"])
    replay = replay_successor(source_archive, source_root, identity)
    require(source_tree_digest() == code, "package code changed during verification")
    receipt, expected = _artifacts(replay, identity, code)
    require(folder.name == receipt["run_id"] and actual == expected, "successor receipt differs from fresh execution")
    return {"status": "VERIFIED_SUCCESSOR_FRESH_SOURCE_EXECUTION_ONLY", "receipt_sha256": digest,
        "run_id": receipt["run_id"], "external_digest_matched": expected_sha256 is not None,
        "physical_provider_admitted": False, "empirical_validation": "NOT_ESTABLISHED",
        "original_successor_oracle_comparison": "NOT_RUN_ORACLE_NOT_RECOVERED"}
