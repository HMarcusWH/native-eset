"""Read-only HIST-001D Set A dependency audit. Print a diagnostic JSON receipt."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from native_eset.evidence import observable_graph as og
from native_eset.historical.hist001_source import verify_hist001_source

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research/legacy/hist001"
GOLD = ROOT / "src/native_eset/historical/hist001_golden_rows.json"
C = 299792.458
G = 4.30091e-6


def comoving(z):
    # Simpson integration in flat LCDM. Distance in kpc.
    n = 4096
    def inv(i):
        return (0.3 * (1 + z * i / n)**3 + 0.7)**-0.5
    return C * 1000 / 70 * z / (3*n) * math.fsum(
        (1 if i in (0, n) else 4 if i % 2 else 2) * inv(i) for i in range(n+1))


def graph(lens):
    node = og.Observable
    return {
        "image": node("measured", "pixels", source=lens + "/lens imaging"),
        "redshifts": node("measured", "1", source=lens + "/redshifts"),
        "geometry": node("inferred", "kpc", ("redshifts",), nuisance=("H0", "Om0")),
        "radius": node("inferred", "arcsec", ("image",), nuisance=("SIE", "shear", "light subtraction")),
        "shape": node("inferred", "1", ("image",), nuisance=("SIE", "shear")),
        "mass": node("inferred", "1e10 Msun", ("radius", "shape", "geometry")),
        "sigma_sie": node("derived", "km/s", ("radius", "geometry")),
        "aperture": node("derived", "kpc", ("radius", "geometry")),
        "stellar": node("inferred", "km/s", ("spectrum",)),
        "spectrum": node("measured", "spectrum", source=lens + "/spectroscopy"),
    }


def reconstruct(row, scale):
    lens = row["lens_id"]
    z, s, b, mass, sigma = (float(row[k]) for k in (
        "z_deflector", "z_source", "einstein_radius_arcsec_central",
        "lensing_mass_1e10Msun_central", "sigma_sie_kms_central"))
    d, ds = comoving(z), comoving(s)
    ratio = ds / (ds - d)
    crit = C**2 * ratio / (4 * math.pi * G * (d / (1 + z)))
    m = math.pi * (b * scale)**2 * crit / 1e10
    v = C * math.sqrt(math.radians(b / 3600) * ratio / (4 * math.pi))
    nodes = graph(lens)
    return dict(lens=lens, z_lens=z, z_source=s, radius_arcsec=b, kpc_per_arcsec=scale,
                published_mass_1e10_msun=mass, circular_mass_1e10_msun=m,
                published_sie_kms=sigma, equivalent_sie_kms=v,
                mass_percent=100*(m/mass-1), sie_percent=100*(v/sigma-1),
                graph={k: asdict(t) for k, t in nodes.items()},
                primary=og.audit(nodes, ("radius", "sigma_sie")),
                alternative=og.audit(nodes, ("mass",)),
                joint_request=og.audit(nodes, ("radius", "mass", "sigma_sie")))


def diagnostics(rows, ids, mass_key="mass_pull_sigma"):
    if [r["lens_id"] for r in rows] != ids:
        raise ValueError("unexpected Set A order")
    pulls = [(float(r["einstein_radius_pull_sigma"]), float(r[mass_key])) for r in rows]
    if not all(math.isfinite(x) for pair in pulls for x in pair):
        raise ValueError("nonfinite pull")
    return dict(pulls_radius_mass=dict(zip(ids, pulls)),
                radius_only=sum(abs(x) <= 2 for x, _ in pulls),
                mass_only=sum(abs(y) <= 2 for _, y in pulls),
                both_cuts=sum(max(abs(x), abs(y)) <= 2 for x, y in pulls),
                negative_control_only_diagonal_sum_squares=sum(x*x+y*y for x, y in pulls))


def report(full=False):
    lock = verify_hist001_source(SOURCE)
    ids = lock["lens_ids"]
    base = SOURCE / "swells_pack_v2/cleaned"
    data = base / "lens_set_A_run_fo_74bb5e.csv"
    scales = base / "setA_scale_kpc_per_arcsec.csv"
    controls = SOURCE / "archived_rangefinder/setA_reg_v2_projection_ablation_summary.json"
    with scales.open(encoding="utf-8") as f:
        k = {r["lens_id"]: float(r["scale_kpc_per_arcsec"]) for r in csv.DictReader(f)}
    with data.open(encoding="utf-8") as f:
        rows = [reconstruct(r, k[r["lens_id"]]) for r in csv.DictReader(f)]
    if [r["lens"] for r in rows] != ids or list(k) != ids:
        raise ValueError("Set A identity mismatch")
    golden = GOLD.read_bytes()
    if sha256(golden).hexdigest() != "c7f53f3c419dd1ab1d7a09a68a5d8a4ea5499b440ce01673f1fe7a08408f1f9f":
        raise ValueError("golden rows changed")
    tables = json.loads(golden)["tables"]
    comparisons = {name: diagnostics(tables[name], ids) for name in ("setA_center.csv", "setA_spherical.csv")}
    files = [data, scales, GOLD, controls, Path(__file__), Path(og.__file__)]
    env = {"python": sys.version.split()[0]}
    if full:
        import hist001d_d2d as d2d
        replay = d2d.execute(SOURCE)
        env.update(replay["environment"])
        files.extend([ROOT / "tools/hist001d_d2c.py", ROOT / "tools/hist001d_d2d.py"])
        for i, n in enumerate(d2d.SOURCE_GRID_POINTS):
            grid = []
            for lens in replay["new_numerical_identity_results"]:
                point = lens["grid_results"][i]
                if point["radial_points"] != n:
                    raise ValueError("D2d grid mismatch")
                grid.append(dict(point, lens_id=lens["lens_id"]))
            comparisons[f"D2d_{n}"] = diagnostics(grid, ids, "projected_mass_pull_sigma")
    if GOLD.read_bytes() != golden or verify_hist001_source(SOURCE) != lock:
        raise ValueError("source changed during measurement audit")
    return dict(source="SWELLS III Table 1, arXiv:1201.1677, frozen March HIST001 transcription",
                model="HISTORICAL_ESET3_4/ra0_gated_geometry_sigmoid_reg_v2",
                prior_status="SIE + shear fit, original priors not reconstructed",
                schema="HIST001D_D3_REGRESSION_V1", role="REGRESSION_ONLY",
                source_lock_sha256=lock["source_lock_sha256"], environment=env,
                command="python tools/hist001d_d3.py" + (" --d2d" if full else ""),
                inputs={p.name: sha256(p.read_bytes()).hexdigest() for p in files},
                reference={"H0_km_s_Mpc": 70, "Om0": 0.3, "role": "EXTERNAL_REFERENCE_CONTROL_ONLY"},
                rows=rows, comparisons=comparisons,
                archived_controls={x["projection_mode"]: x["results"] for x in json.loads(controls.read_bytes())["modes"]},
                joint_status="BLOCKED", reason="No verified joint covariance or posterior for shared aperture and lens fit",
                excluded=["stellar: no independent benchmark", "sigma_sie: derived", "joint: unsupported"],
                physical_provider_admitted=False, holdout_scored=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d2d", action="store_true")
    print(json.dumps(report(parser.parse_args().d2d), sort_keys=True, allow_nan=False))
