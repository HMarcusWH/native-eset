"""Source-verified J2141 Freeman and Set A diagnostic for #84, #82, #12."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import pandas as pd
import scipy

import hist001d_d2c as d2c
import hist001d_d3 as d3
from native_eset.evidence import observable_graph as og
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.historical.freeman import Slit, minimax, pair_bounds, projected_pair_bound, ring_v2
from native_eset.historical.hist001_approved import approved_hist001
from native_eset.historical.hist001_source import verify_hist001_source
from native_eset.historical.hist001c_crosswalk import inspect_noncanonical_crosswalk


def ring_checks(model, radii, gravitational_constant):
    rd = model.disk_scale_kpc
    unit = gravitational_constant * model.disk_mass_msun / rd
    checks = []
    for r in [*radii[1:], 100*rd]:
        x = float(r/rd)
        ring, error = ring_v2(x)
        historical = float(model.disk_v2(r))/unit
        checks.append(dict(x=x, rv2_over_gm_ring=x*ring, rv2_over_gm_frozen=x*historical,
                           quadrature_error_estimate=error, relative_error=4*historical/ring-1))
    if max(abs(row["relative_error"]) for row in checks) > 2e-10:
        raise ArithmeticError("ring audit failed")
    return checks


def velocity_audit(model, rotation, config, epsilon_radius_proxy):
    radii = rotation.radius_kpc.to_numpy()
    positions = rotation.radius_arcsec.to_numpy()
    data = rotation.rotation_velocity_km_s.to_numpy()
    errors = rotation.error_km_s.to_numpy()
    v = model.total_vbar(radii)
    pairs = pair_bounds(radii[1:], v[1:], data[1:], errors[1:])
    direct = minimax(np.diag(v[1:]), data[1:], errors[1:])
    best = max(pairs, key=lambda row: row["lower_bound"])
    # Single-row bounds matter when the photometric scale changes the inner speeds.
    floor = np.max((v[1:]-data[1:])/errors[1:])
    ceiling = np.max((data[1:]-v[1:]/np.sqrt(.05))/errors[1:])
    direct["analytic_bound"] = max(0., best["lower_bound"], floor, ceiling)
    if abs(direct["analytic_bound"] - direct["max_pull"]) > 2e-7:
        raise ArithmeticError("pair bound differs from numerical minimax")

    slit = Slit()
    scale = config["j2141_model"]["scale_kpc_per_arcsec"]
    gate = config["gate"]
    outer = positions >= 2.0
    grids = []
    for nr, nphi in ((120, 128), (240, 256), (480, 512)):
        r, operator = slit.operator(positions, nr, nphi)
        kpc = r*scale
        design = operator * model.total_vbar(kpc)[None, :]
        eps = epsilon_radius_proxy(kpc, gate["delta_epsilon"], gate["r0_kpc"], gate["n"], gate["epsilon_floor"])
        pred = design @ (1/np.sqrt(eps))
        residual = (pred-data)/errors
        opt = minimax(design[outer], data[outer], errors[outer])
        dual = projected_pair_bound(design[outer], data[outer], errors[outer])
        dual["arcsec"] = positions[outer][dual["rows"]].tolist()
        grids.append(dict(nr=nr, nphi=nphi, projected_km_s=pred.tolist(), outer_bound=dual,
                          frozen_gate_chi2_all=float(residual@residual),
                          frozen_gate_chi2_outer=float(residual[outer]@residual[outer]),
                          outer_minimax=opt))
    return dict(observed_arcsec=positions.tolist(), radii_kpc=radii.tolist(),
                data_km_s=data.tolist(), sigma_km_s=errors.tolist(), baryonic_km_s=v.tolist(),
                all_pairs=pairs, strongest=best, direct=direct,
                slit=asdict(slit), outer_rows=int(outer.sum()), grids=grids)


def scenario(root, approved, lock, name, multiplier, fraction):
    """Use a fresh verified import namespace each time, never edit an original solver."""
    with TemporaryDirectory(prefix="hist001_d5_") as tmp:
        target = Path(tmp)/"source"
        shutil.copytree(root, target)
        if verify_hist001_source(target) != lock:
            raise ValueError("unverified scratch copy")
        pack = target/"swells_pack_v2"
        path = pack/approved["config_path"]
        cfg = json.loads(path.read_bytes())
        if fraction != 1 or name == "FREEMAN_LIGHT_SCALE":
            # Only the disposable J2141 config changes. Set A uses the changed
            # anchor, keeping all six other photometric disk masses fixed.
            cfg["j2141_model"]["baryon_override"]["disk_mass_msun"] *= fraction
            if name == "FREEMAN_LIGHT_SCALE":
                cfg["j2141_model"]["baryon_override"]["disk_r50_kpc"] = 6.17
            path.write_bytes(canonical_json(cfg))
        with d2c.source_modules(pack):
            from solv import run_j2141_axisym_lens as j, run_setA_port_cand as seta
            from solv.baryons import J2141BaryonicModel
            from solv.constants import G_KPC_KMS2_MSUN
            from solv.dmalane import epsilon_radius_proxy

            class FreemanModel(J2141BaryonicModel):
                def disk_v2(self, r_kpc):
                    return 4*super().disk_v2(r_kpc)

            cls = J2141BaryonicModel if multiplier == 1 else FreemanModel
            template = json.loads((pack/"templates/j2141_run_manifest.json").read_bytes())["source_files"]
            rotation = j.read_csv(pack/template["rotation_curve"])
            anchor = j.read_csv(pack/template["lensing_anchor"]).iloc[0]
            crossings = []
            original_root = j.solve_einstein_radius_projected

            def traced_root(r, mass, critical):
                residual = mass - np.pi*r**2*critical
                if not np.isfinite(residual).all():
                    raise ArithmeticError("nonfinite projected root function")
                changes = np.flatnonzero(np.diff(np.sign(residual)))
                crossings.append([r[i:i+2].tolist() for i in changes])
                return original_root(r, mass, critical)

            with (patch.object(j, "J2141BaryonicModel", cls),
                  patch.object(seta, "J2141BaryonicModel", cls),
                  patch.object(j, "solve_einstein_radius_projected", traced_root),
                  patch.object(seta, "solve_einstein_radius_projected", traced_root)):
                model, _ = j.build_model(cfg, pack)
                result = dict(identity=name, disk_v2_multiplier=multiplier, j2141_mass_fraction=fraction,
                              config_sha256=digest_bytes(path.read_bytes()), disk_scale_kpc=model.disk_scale_kpc)
                if name == "FROZEN":
                    result["rings"] = ring_checks(model, rotation.radius_kpc.to_numpy(), G_KPC_KMS2_MSUN)
                if name in {"FREEMAN_FIXED", "FREEMAN_LIGHT_SCALE"}:
                    result["velocity"] = velocity_audit(model, rotation, cfg, epsilon_radius_proxy)
                # Record the no-refit inputs and rotation before inspecting lens output.
                freeze = dict(model=name, config=result["config_sha256"], lock=lock["source_lock_sha256"],
                              candidate=approved["frozen_candidate"], vbar=model.total_vbar(rotation.radius_kpc).tolist())
                result["kinematic_input_sha256"] = digest_bytes(canonical_json(freeze))
                summary = j.run(str(path), str(pack), strict_regression=(name == "FROZEN"))
                out = pack/"res"/cfg["results_subdir"]
                lens = j.read_csv(out/"j2141_lensing_output_filled.csv").iloc[0]
                radius = float(lens.predicted_einstein_radius_arcsec)
                mass = float(lens.predicted_lensing_mass_at_observed_re_1e10Msun)
                result.update(velocity_reduced_chi2=summary["metrics"]["velocity_reduced_chi2"],
                              rotation_sha256=digest_bytes((out/"j2141_solver_output_filled.csv").read_bytes()),
                              radius_arcsec=radius, mass_observed_aperture_1e10_msun=mass,
                              radius_pull=(radius-anchor.einstein_radius_arcsec_central)/anchor.einstein_radius_arcsec_err_plus,
                              mass_pull=(mass-anchor.lensing_mass_1e10Msun_central)/anchor.lensing_mass_1e10Msun_err_plus)
                rows = seta.run(str(pack), str(Path(tmp)/"seta.csv"), candidate_name=approved["frozen_candidate"])
                result["set_a"] = d3.diagnostics(rows.to_dict("records"), lock["lens_ids"])
                if len(crossings) != 7:
                    raise ArithmeticError("expected one J2141 and six Set A grids")
                result["sign_change_cells_kpc"] = dict(zip(["J2141-0001", *lock["lens_ids"]], crossings))
                result["unbracketed"] = [k for k, v in result["sign_change_cells_kpc"].items() if not v]
                return result


def report():
    root = d3.SOURCE
    lock = verify_hist001_source(root)
    crosswalk = inspect_noncanonical_crosswalk(root)
    approved = approved_hist001()
    scenarios = [scenario(root, approved, lock, *case) for case in (
        ("FROZEN", 1, 1), ("FREEMAN_FIXED", 4, 1), ("FREEMAN_QUARTER_ANCHOR", 4, .25),
        ("FREEMAN_LIGHT_SCALE", 4, 1))]
    if verify_hist001_source(root) != lock or scenarios[0]["rotation_sha256"] != scenarios[2]["rotation_sha256"]:
        raise ArithmeticError("source changed or quarter-mass degeneracy lost")
    if scenarios[0]["set_a"]["both_cuts"] != 6:
        raise ArithmeticError("lost Set A regression")
    graph = d3.graph("J2141-0001")
    graph["rotation"] = og.Observable("measured", "km/s", source="SWELLS II table 4", role="CALIBRATION")
    metadata = dict(schema="HIST001D_FREEMAN_D5_V1", command="python tools/hist001d_d5.py",
                    inputs=json.loads((root/"SOURCE_LOCK.json").read_bytes())["source_filenames_sha256"],
                    source_lock_sha256=lock["source_lock_sha256"],
                    code_sha256=source_tree_digest(), tools={p.name: digest_bytes(p.read_bytes()) for p in
                    (Path(__file__), Path(d2c.__file__), Path(d3.__file__))},
                    environment=dict(python=platform.python_version(), system=platform.platform(),
                                     numpy=np.__version__, scipy=scipy.__version__, pandas=pd.__version__),
                    historical_model=approved["finite_model_id"], gauge=approved["gauge"], frame=approved["frame"],
                    units=approved["unit_convention"], calibration="SWELLS II, Tables 2/4, Section 6",
                    projected_model="THIN_DISK_GAUSSIAN_BIN_V1", lens_model="PHENOMENOLOGICAL_ONLY")
    return dict(metadata=metadata, run_id=digest_bytes(canonical_json(metadata)), scenarios=scenarios,
                crosswalk_sha256=crosswalk["overlay_sha256"],
                outstanding=crosswalk["descriptor"]["compatibility_obligations"],
                current_theory_source="V172", calibration_weight=0,
                set_a_shared_measurements={lens: og.audit(d3.graph(lens), ("radius", "mass", "sigma_sie"))
                                           for lens in lock["lens_ids"]},
                joint=og.audit(graph, ("rotation", "radius", "mass", "sigma_sie")),
                joint_likelihood="BLOCKED_SHARED_APERTURE_NO_COVARIANCE", holdout_scored=False,
                theory_status="DISTINCT_HISTORICAL_THEORY", physical_provider_admitted=False,
                weyl_lensing_derived=False, native_v172_equivalence_proved=False,
                empirical_validation="NOT_ESTABLISHED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    payload = canonical_json(report())
    if args.out:
        write_immutable(args.out, payload)
    elif args.verify:
        if args.verify.read_bytes() != payload:
            raise SystemExit("D5 receipt differs from source replay")
        print("D5_DEVELOPMENT_DIAGNOSTIC_ONLY", digest_bytes(payload))
    else:
        print(payload.decode(), end="")
