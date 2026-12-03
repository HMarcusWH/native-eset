"""Read-only Round 16 admitted archive re-export; no new native solver or authority."""
from __future__ import annotations

import csv
import io
import math
from pathlib import Path
import platform
from types import MappingProxyType
import zipfile

from native_eset.backends import class_reference as control
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.graph.resolver_adapter import REF_DIR, approved_lock, authorize_physical_output, run_pinned_resolver
from native_eset.graph.snapshot import GraphSnapshot
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-round16-admitted-archive"
THEORY = "NATIVE_ESET_V172"
OBSERVABLE = "round16_admitted_background_archive_reexport"
SCOPE = "ROUND16_EXACT_ARCHIVED_BACKGROUND_PRODUCTS_ONLY"
SCHEMA = "NATIVE_ESET_ROUND16_BACKGROUND_ARCHIVE_RECEIPT_V1"
PROVIDER = "eset:provider:current-t1r-t3r-p1r-narrow-background-v0.1"
PROVIDER_SCOPE = "CURRENT_V1_7_2_T1R_T3R_P1R_NARROW_BACKGROUND_V0_1"
PRODUCT_SCOPE = "CURRENT_V1_7_2_T1R_T3R_P1R_NARROW_BACKGROUND_PRODUCTS_V0_1"
MODEL = "CURRENT_V1_7_2_T1R_T3R_P1R_BACKGROUND_WITH_F6_PROVENANCE"
ARCHIVE_PREFIX = "Native_ESET_Current_Narrow_Background_Provider_Admission_v0_1/"
ARCHIVE_SHA256 = "a15c0f10c05d3ca07ed15ad7c6e4ca3fde55b537faebb7c0438c60a19bfbd070"
CHECKPOINT_SHA256 = "223239bff495eb792255bb4af08d06092e3be2c243868ebf5e739641c9d9566f"
CONTROL_ARCHIVE_SHA256 = "ac4c55ec1255244444e29c3e60b6030603fe4b840f7b1785d5fd262c153912ad"
CONTROL_RECEIPT_SHA256 = "0873aac6895b84482127849299cf88d591b804a9207457d6e503b3d7991374af"
CONTROL_CODE_SHA256 = "4c70168741789a20915852a2752967cbbf8c272351f40c7bf24ca1d10476d2e5"
CONTROL_PREFIX = "outputs/class-ref-3eb448e124b56921a65118369df0a6d6a95b4f4961b867503479c5cd472beac8/"
PRODUCTS = MappingProxyType({
    "E_z_background_table": ("E_z_background_table_ADMITTED.csv", ("z", "E"), 301),
    "H_z_background_table": ("H_z_background_table_ADMITTED.csv", ("z", "H_km_s_Mpc"), 301),
    "D_A_z_background_table": ("D_A_z_background_table_ADMITTED.csv", ("z", "D_A_Mpc"), 301),
    "D_L_z_background_table": ("D_L_z_background_table_ADMITTED.csv", ("z", "D_L_Mpc"), 301),
    "GR_off_state_recovery_table": ("GR_off_state_recovery_table_ADMITTED_AUDIT.csv", ("N", "z", "H_GR_full_off_internal"), 2201),
    "Pi_MEM_null_toggle_table": ("Pi_MEM_null_toggle_table_ADMITTED_AUDIT.csv", ("N", "z", "rPi_MEM_null", "Pi_MEM_null"), 2201),
})
SOURCE_FILES = frozenset(v[0] for v in PRODUCTS.values()) | {"README.md", "SHA256SUMS.json", "output_consistency_audit.json", "provider_admission_decision.json"}
OUTPUTS = frozenset(v[0] for v in PRODUCTS.values()) | {"run_spec.json", "audit.json", "class_comparison_DIAGNOSTIC.csv"}
ARTIFACTS = OUTPUTS | {"receipt.json", "receipt.sha256"}


class BackgroundArchiveError(ValueError):
    """The exact source or scoped archive consumer failed a gate."""


def require(condition, message):
    if not condition:
        raise BackgroundArchiveError(message)


def _metadata():
    return {"backend_id": BACKEND, "theory_id": THEORY, "model_id": MODEL,
            "observable": OBSERVABLE, "scope": SCOPE,
            "model_identity": {"provider_id": PROVIDER, "provider_archive_sha256": ARCHIVE_SHA256,
                               "finite_identity_equivalence_to_VC1_or_successor": "NOT_ASSERTED"},
            "frame": "NATIVE_V172_EINSTEIN_FIXED_MP", "gauge": "NOT_APPLICABLE_BACKGROUND",
            "coordinate": {"background_tables": "redshift", "internal_audit_tables": "N=ln(a) and redshift"},
            "units": {"E": "1", "H": "km/s/Mpc", "D_A": "Mpc", "D_L": "Mpc",
                      "internal_audit_columns": "source-native archive-only internal normalization"},
            "H0_role": "INPUT_ANCHORED_NOT_PREDICTED",
            "E_normalization": "original Round16 H/H_star, no renormalization"}


def _read(path, limit):
    p = Path(path)
    require(p.is_file() and not p.is_symlink() and p.stat().st_size <= limit, "regular bounded source file required")
    with p.open("rb") as f:
        raw = f.read(limit + 1)
    require(len(raw) <= limit, "source file grew beyond budget")
    return raw


def _archive(path, size, expected, names, member_limit, total_limit):
    raw = _read(path, size)
    require(len(raw) == size and digest_bytes(raw) == expected, "exact archive SHA-256 or size mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = z.infolist()
        require(len(members) == len(names) and {m.filename for m in members} == names, "archive inventory mismatch")
        require(all(not m.is_dir() and m.file_size <= member_limit and not m.flag_bits & 1 for m in members)
                and sum(m.file_size for m in members) <= total_limit, "archive member size/type budget")
        return {m.filename: z.read(m) for m in members}


def _rows(raw, columns, count):
    reader = csv.reader(io.StringIO(raw.decode("ascii"), newline=""))
    require(tuple(next(reader, [])) == columns, "source table header mismatch")
    rows = tuple(tuple(float(x) for x in row) for row in reader)
    require(len(rows) == count and all(len(r) == len(columns) and all(math.isfinite(x) for x in r) for r in rows), "source table shape/domain mismatch")
    return rows


def _audit_tables(files):
    t = {name: _rows(files[filename], columns, count) for name, (filename, columns, count) in PRODUCTS.items()}
    e, h, da, dl, gr, mem = (t[k] for k in PRODUCTS)
    z = tuple(r[0] for r in e)
    require(z == tuple(i*.01 for i in range(301)) and all(tuple(r[0] for r in a) == z for a in (h, da, dl)), "inconsistent fixed redshift grid")
    require(all(r[1] > 0 for r in e + h) and all(r[1] >= 0 for r in da + dl), "nonphysical table domain")
    require(all(r[:2] == s[:2] for r, s in zip(gr, mem)) and gr[0][0] == -22 and gr[-1][0] == 0
            and all(a[0] < b[0] and a[1] > b[1] for a, b in zip(gr, gr[1:])) and all(r[2] > 0 for r in gr), "internal control grid mismatch")
    require(all(r[2:] == (0., 0.) for r in mem), "MEM-null archive has nonzero values")
    eh = max(abs(a[1]-b[1]/h[0][1]) for a,b in zip(e,h))
    dual = max(abs(b[1]-(1+a[0])**2*a[1]) for a,b in zip(da,dl))
    require(eh <= 1e-12 and dual <= 1e-9 and abs(e[0][1]-1) <= 1e-12 and da[0][1] == dl[0][1] == 0, "archived output consistency failed")
    return t, {"E_H_over_H0_max_abs": eh, "distance_duality_max_abs_Mpc": dual,
               "E0_abs_from_1": abs(e[0][1]-1), "H0_km_s_Mpc": h[0][1], "MEM_null_exact_zero": True,
               "source_numeric_reexecution": "NOT_RUN_ARCHIVE_REEXPORT_ONLY"}


def _read_provider(archive, checkpoint):
    raw_checkpoint = _read(checkpoint, 1022)
    require(len(raw_checkpoint) == 1022 and digest_bytes(raw_checkpoint) == CHECKPOINT_SHA256, "exact provider checkpoint required")
    cp = strict_loads(raw_checkpoint)
    require(cp["package_sha256"] == ARCHIVE_SHA256 and cp["provider_admitted"] is True
            and cp["provider_admission_scope"] == "NARROW_BACKGROUND_ONLY" and cp["all_14_gates_pass_scoped"] is True
            and cp["output_consistency_pass"] is True and cp["validation_authorized"] is False
            and cp["production_scoring_authorized"] is False and cp["full_physical_provider_admitted"] is False
            and set(cp["physical_outputs_authorized"]) == set(PRODUCTS), "checkpoint scope mismatch")
    files = _archive(archive, 98067, ARCHIVE_SHA256, {ARCHIVE_PREFIX+n for n in SOURCE_FILES}, 150_000, 250_000)
    files = {n[len(ARCHIVE_PREFIX):]: b for n,b in files.items()}
    manifest = strict_loads(files["SHA256SUMS.json"])
    require(manifest == {n:digest_bytes(b) for n,b in files.items() if n != "SHA256SUMS.json"}, "provider member manifest mismatch")
    d = strict_loads(files["provider_admission_decision.json"])
    require(d["provider_id"] == PROVIDER and d["operative_identity"] == MODEL and d["provider_admitted"] is True
            and d["provider_admission_scope"] == "NARROW_BACKGROUND_ONLY" and d["all_14_pass_scoped"] is True
            and d["output_consistency"]["pass"] is True and d["validation_authorized"] is False
            and d["production_scoring_authorized"] is False and d["full_physical_provider_admitted"] is False
            and set(d["physical_outputs_authorized"]) == set(PRODUCTS), "admission decision scope mismatch")
    require(len(d["all_14_admission_gates"]) == 14 and all(v.startswith("PASS") for v in d["all_14_admission_gates"].values()), "source gate ledger mismatch")
    # The retained README has a stale fail-closed heading; do not silently repair it.
    require(b"CURRENT_BACKGROUND_PROVIDER_FAIL_CLOSED_WITH_REPAIR_MAP" in files["README.md"], "expected archived README discrepancy missing")
    return files


def _authority(graph_dir):
    approved_lock()
    snapshot = GraphSnapshot.load(graph_dir, REF_DIR/"graph_snapshot.lock.json")
    resolved = run_pinned_resolver(snapshot)
    provider = snapshot.nodes[PROVIDER].raw
    require(provider["operative_identity"] == MODEL and provider["validation_authorized"] is False
            and set(provider["physical_outputs_authorized"]) == set(PRODUCTS), "sealed provider identity mismatch")
    links = {"eset:locator:round16:current-background-provider-admission-package": "176RrJc-nCjypwjguW-kximNXXi7Wm9hj",
             "eset:locator:round16:current-background-provider-admission-checkpoint": "1I4HOWdKZFWxQ2Wvis1IOITNn5i8jXjG6"}
    require(all(k in provider["source_refs"] and snapshot.nodes[k].raw["artifact"]["drive_id"] == v for k,v in links.items()), "sealed source locators differ")
    return {p:authorize_physical_output(resolved, PROVIDER, p, PROVIDER_SCOPE, product_scope=PRODUCT_SCOPE) for p in PRODUCTS}


def _control(path):
    names = {CONTROL_PREFIX+n for n in control.ARTIFACTS} | {"result.json", "verified.json"}
    raw = _archive(path, 16335542, CONTROL_ARCHIVE_SHA256, names, 32_000_000, 80_000_000)
    files = {n[len(CONTROL_PREFIX):]: b for n,b in raw.items() if n.startswith(CONTROL_PREFIX)}
    rec = strict_loads(files["receipt.json"])
    require(digest_bytes(files["receipt.json"]) == CONTROL_RECEIPT_SHA256
            and files["receipt.sha256"] == (CONTROL_RECEIPT_SHA256+"\n").encode("ascii")
            and rec["schema"] == control.SCHEMA and rec["code_sha256"] == CONTROL_CODE_SHA256
            and rec["campaign_status"] == "PASS_EXTERNAL_CLASS_GR_REFERENCE"
            and rec["physical_provider_admitted"] is False and rec["physical_outputs_authorized"] == []
            and rec["production_scoring_authorized"] is False, "CLASS archived V2 receipt mismatch")
    require(rec["output_files"] == {n:digest_bytes(b) for n,b in files.items() if n not in ("receipt.json", "receipt.sha256")}, "CLASS archive output hash mismatch")
    spec, audit, result, verified = (strict_loads(b) for b in (files["run_spec.json"], files["audit.json"], raw["result.json"], raw["verified.json"]))
    for r in (rec,spec,audit,result,verified):
        control._check_reference_metadata(r,"parent-density")
    require(rec["spec_sha256"] == digest_bytes(files["run_spec.json"]) and spec["schema"] == control.SPEC_SCHEMA
            and verified["status"] == "VERIFIED_FRESH_EXTERNAL_CLASS_REFERENCE_ONLY" and verified["external_digest_matched"] is True
            and result["receipt_sha256"] == verified["receipt_sha256"] == CONTROL_RECEIPT_SHA256, "CLASS archived verification mismatch")
    for label in ("primary", "refined"):
        metrics = control._audit_outputs(files,label,"parent-density")
        require(metrics == audit[label] and all(metrics["gates"].values()), "CLASS archived numeric audit mismatch")
    require(control._precision(files) == audit["precision_differences"] and audit["precision_gate"] is True, "CLASS archived precision audit mismatch")
    return files


def _comparison(t, files):
    e,h,da,dl = (t[k] for k in tuple(PRODUCTS)[:4])
    labels = ("E", "H_km_s_Mpc", "D_A_Mpc", "D_L_Mpc")
    values = {}
    for label in ("primary", "refined"):
        b = control._table(files[label+"_background.dat"], ("z", "H [1/Mpc]", "ang.diam.dist.", "lum. dist."))
        z = b["z"][::-1]
        hh = tuple(x*control.C/1000 for x in b["H [1/Mpc]"][::-1])
        require(z[0] == 0 and z[-1] >= 3 and hh[0] > 0, "CLASS diagnostic grid coverage")
        cols = (tuple(x/hh[0] for x in hh), hh, b["ang.diam.dist."][::-1], b["lum. dist."][::-1])
        values[label] = tuple(tuple(control._interpolate(z,col,r[0]) for col in cols) for r in e)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["z"]+[f"round16_{n}" for n in labels]+[f"CLASS_parent_{n}" for n in labels]+[f"difference_{n}" for n in labels])
    diffs = []
    for i, rows in enumerate(zip(e,h,da,dl)):
        native = tuple(r[1] for r in rows)
        gr = values["primary"][i]
        diff = tuple(a-b for a,b in zip(native,gr))
        diffs.append(diff)
        writer.writerow([format(x,".17g") for x in (rows[0][0],*native,*gr,*diff)])
    metrics = {"scope":"MODEL_TO_MODEL_DIAGNOSTIC_ONLY_NO_DATA_NO_FIT_NO_PHYSICAL_BAO",
               "native_model":_metadata(), "control_model_id":"control:class-v3.3.4:parent-density",
               "control_conventions":control.reference_metadata("parent-density"),
               "comparison_units":{"E":"1","H":"km/s/Mpc","D_A":"Mpc","D_L":"Mpc"},
               "control_E_normalization":"CLASS H/H(0); native archived H/H_star retained",
               "control_receipt_sha256":CONTROL_RECEIPT_SHA256,
               "comparison_grid":"original Round16 z=0..3, step 0.01; CLASS linear interpolation; no extrapolation",
               "primary_refined_max_abs":{n:max(abs(a[j]-b[j]) for a,b in zip(values["primary"],values["refined"])) for j,n in enumerate(labels)},
               "difference_max_abs":{n:max(abs(d[j]) for d in diffs) for j,n in enumerate(labels)},
               "native_solver_convergence":"NOT_RUN_ARCHIVED_TABLES", "class_numeric_audit":"RECOMPUTED_15_GATES_PASS",
               "observational_likelihood_evaluated":False, "density_or_finite_identity_equivalence_asserted":False}
    return stream.getvalue().encode("ascii"),metrics


def _generate(archive, checkpoint, graph_dir, class_archive):
    require_capability(BACKEND, THEORY, OBSERVABLE)
    code = source_tree_digest()
    files = _read_provider(archive,checkpoint)
    t, metrics = _audit_tables(files)
    auth = _authority(graph_dir)
    cmp, compare = _comparison(t,_control(class_archive))
    spec = {"schema":"NATIVE_ESET_ROUND16_BACKGROUND_ARCHIVE_SPEC_V1", **_metadata(),
            "provider_archive_sha256":ARCHIVE_SHA256,"provider_checkpoint_sha256":CHECKPOINT_SHA256,
            "class_archive_sha256":CONTROL_ARCHIVE_SHA256,"class_receipt_sha256":CONTROL_RECEIPT_SHA256,"class_code_sha256":CONTROL_CODE_SHA256,
            "authority":auth,"H0_role":"INPUT_ANCHORED_NOT_PREDICTED", "data_use":"DIAGNOSTIC_NO_OBSERVATIONS_NO_FIT",
            "source_finite_identity_equivalence_to_VC1_or_successor":"NOT_ASSERTED"}
    audit = {**_metadata(), "archive_consistency":metrics,"comparison":compare,"original_14_admission_gates":"RETAINED_SOURCE_AUTHORITY_NOT_FRESH_DYNAMICS",
             "README_stale_heading_preserved":True,"controlling_authority":"sealed resolver and exact machine decision/checkpoint",
             "native_successor_physical_outputs_authorized":[],"native_sound_horizon_authorized":False,"AP_diagnostic_authorized":False,
             "validation_authorized":False,"production_scoring_authorized":False}
    out = {v[0]:files[v[0]] for v in PRODUCTS.values()}
    out.update({"run_spec.json":canonical_json(spec),"audit.json":canonical_json(audit),"class_comparison_DIAGNOSTIC.csv":cmp})
    require(source_tree_digest()==code,"package changed during archive audit")
    env = {"python":platform.python_version(),"system":platform.system(),"machine":platform.machine()}
    spec_sha = digest_bytes(out["run_spec.json"])
    run_id = "round16-background-"+digest_bytes(canonical_json({"spec_sha256":spec_sha,"code_sha256":code,"environment":env}))
    rec = {"schema":SCHEMA,"run_id":run_id,"spec_sha256":spec_sha,"code_sha256":code,"environment":env,
           "output_files":{n:digest_bytes(b) for n,b in out.items()},**_metadata(),"physical_outputs_reexported":list(PRODUCTS),
           "new_physical_provider_admitted":False,"scientific_authority_promoted":False,"empirical_validation":"NOT_ESTABLISHED",
           "production_scoring_authorized":False,"native_successor_physical_outputs_authorized":[]}
    raw = canonical_json(rec)
    return rec,{**out,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}


def run_archive(archive, checkpoint, graph_dir, class_archive, output_root):
    root = Path(output_root)
    require(not root.is_symlink() and not root.resolve().is_relative_to(Path(graph_dir).resolve()),
            "output root must not be a symlink or inside the sealed source graph")
    rec, files = _generate(archive,checkpoint,graph_dir,class_archive)
    folder = root/rec["run_id"]
    folder.mkdir(parents=True,exist_ok=False)
    try:
        for n,b in files.items():
            write_immutable(folder/n,b)
    except BaseException:
        for n in files:
            (folder/n).unlink(missing_ok=True)
        folder.rmdir()
        raise
    return {"status":"PASS_SCOPED_ARCHIVE_REEXPORT_AND_CONTROL_DIAGNOSTIC", "output_dir":str(folder),"run_id":rec["run_id"],
            "receipt_sha256":digest_bytes(files["receipt.json"]),**_metadata(),"new_physical_provider_admitted":False}


def verify_archive(archive,checkpoint,graph_dir,class_archive,receipt_path,*,expected_sha256):
    p = Path(receipt_path)
    require(p.name=="receipt.json" and p.parent.is_dir() and not p.parent.is_symlink(),"invalid archive receipt location")
    require({q.name for q in p.parent.iterdir()} == ARTIFACTS,"archive receipt inventory mismatch")
    actual = {n:_read(resolve_regular_file(p.parent,n), 500_000) for n in ARTIFACTS}
    require(require_sha256(expected_sha256)==digest_bytes(actual["receipt.json"]),"external archive receipt digest mismatch")
    rec, files = _generate(archive,checkpoint,graph_dir,class_archive)
    require(p.parent.name==rec["run_id"] and actual==files,"archive receipt differs from fresh source audit")
    return {"status":"VERIFIED_FRESH_ARCHIVE_AUDIT_ONLY", "receipt_sha256":expected_sha256,"external_digest_matched":True,
            **_metadata(),"new_physical_provider_admitted":False}
