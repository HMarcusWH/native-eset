"""R34 source-locked HYREC-2 internal recombination; no authority transfer.

The archived parent is an independent regression control. New P2 histories
bind a freshly executed BG8 campaign and the exact same finite background.
"""
from __future__ import annotations

from dataclasses import asdict, replace
import io
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from types import MappingProxyType

from native_eset.backends import bg8_primat as bg8, v172 as parent, v172_successor as successor
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, source_tree_digest, write_immutable
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-p2-hyrec2-r34-internal"
THEORY = parent.THEORY
OBSERVABLE = "p2_source_native_internal_recombination_visibility"
CLAIM = "P2_SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_PHYSICAL_PROVIDER"
SCHEMA = "NATIVE_ESET_P2_R34_INTERNAL_RECEIPT_V1"
R34 = "Native_ESET_Round16_Round14R34_P2_Current_Recombination_Visibility_Runtime_v0_1.zip"
STEP16 = "P2_Successor_Recombination_Visibility_Runtime_Report_v0_1.md"
PINS = MappingProxyType({
    R34: (2028945, "50eb5ef291b7a68b5a9e67ebdc40c4d0fb34bc310144e824d064489ad7b14277"),
    STEP16: (1705, "3c8823adcc87b5778bb6817708c7ba4783a5eaa5a0078f915e8138d4c58a993e"),
})
CONSTANTS = "R34_Atomic_Mass_and_Constants_Manifest_v0_1.json"
IDENTITY = "R34_Recombination_Runtime_Identity_v0_1.json"
ORACLE = "P2_CURRENT_ESET_RECOMBINATION_VISIBILITY_v0_1.csv"
RAW_FINE = "P2_Raw_HYREC_ESET_DLNA_0_002.csv"
RAW_COARSE = "P2_Raw_HYREC_ESET_DLNA_0_004.csv"
INPUT = "current_p1r_bg8_input.dat"
H_ARRAY = "H_p1r_dlna_0.002.txt"
TRAJECTORY = "P1R_FORWARD_TRAJECTORY_v0_2.csv"
CORE = "P1R_CORE_CONTRACT_v0_2.json"
R34_METRICS = "P2_Current_Runtime_Metrics_v0_1.json"
R34_GATES = "R34_P2_Current_Recombination_Runtime_Gate_Audit_v0_1.json"
PEEBLES = "independent_peebles_check.py"
DRIVER = "hyrec_external_h_driver.c"
SOURCES = ("hyrectools.c", "helium.c", "hydrogen.c", "history.c", "energy_injection.c", DRIVER)
RAW_COLUMNS = ("N", "z", "x_e", "T_b_K")
TABLE_COLUMNS = ("N", "z", "x_e", "n_e_m^-3", "GammaT_hat", "tau_optical", "visibility_hat", "T_b_K", "dlnTb_dN", "mu_bar_kg")
NROWS = 4097
ZMAX = 8000.0
DLNA_FINE, DLNA_COARSE = 0.002, 0.004
REPORT_RTOL = 1e-4  # new finite engineering comparison, not historical equality
ARTIFACTS = frozenset({"run_spec.json", "bg8_campaign.json", "audit.json", "fine_raw.csv", "coarse_raw.csv", "table.csv", "receipt.json", "receipt.sha256"})


class P2IntegrityError(ValueError):
    """Invalid external sources, same-instance binding, numerical result or receipt."""


def require(condition, label):
    if not condition:
        raise P2IntegrityError(label)


def read_sources(root, instance):
    require(instance in ("parent", "successor"), "unknown fixed P2 instance")
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), "explicit P2 source directory required")
    names = (R34,) if instance == "parent" else (R34, STEP16)
    raw = {name: bg8._pinned(root, name, PINS[name]) for name in names}
    files = bg8._zip_members(raw[R34])
    manifest = strict_loads(files["SOURCE_MEMBER_HASHES.json"])
    require(len(manifest) == 48 and set(manifest) == set(files) - {"SOURCE_MEMBER_HASHES.json"}, "R34 complete source inventory mismatch")
    for name, digest in manifest.items():
        require(parent.sha(files[name]) == require_sha256(digest), "R34 member hash mismatch: " + name)
    ident = strict_loads(files[IDENTITY])
    cfiles = {name.removeprefix("runtime_source/"): value for name, value in files.items() if name.startswith("runtime_source/")}
    require(len(cfiles) == 16 and {name: parent.sha(value) for name, value in cfiles.items()} == ident["runtime_source_sha256"], "R34 runtime source map mismatch")
    meta = strict_loads(files["P2_Current_Table_Metadata_v0_1.json"])
    require(meta["table_sha256"] == parent.sha(files[ORACLE]) and meta["background_artifact_sha256"] == parent.PINS[parent.TABLE_FILE][1]
            and parent.sha(files[TRAJECTORY]) == parent.PINS[parent.TABLE_FILE][1] and parent.sha(files[CORE]) == parent.PINS[parent.CORE_FILE][1], "R34 frozen parent source binding mismatch")
    gates = strict_loads(files[R34_GATES])["checks"]
    require(len(gates) == 11 and all(v is True for v in gates.values()), "R34 historical gate inventory mismatch")
    if instance == "successor":
        require(successor.RECORDED_IDENTITY.encode() in raw[STEP16], "STEP16 recorded candidate reference mismatch")
    return {"raw": raw, "files": files, "runtime": cfiles, "manifest": manifest, "historical_gates": gates}


def _environment():
    import importlib.metadata as md
    try:
        env = bg8._runtime_contract()
        require(md.version("pandas") == "2.2.3", "P2 requires archived-compatible pandas 2.2.3")
    except md.PackageNotFoundError as exc:
        raise P2IntegrityError("missing exact P2 numerical dependency") from exc
    gcc = shutil.which("gcc")
    require(gcc is not None, "explicit GCC runtime unavailable")
    gcc = Path(gcc).resolve()
    require(gcc.is_file(), "GCC path not a file")
    version = _command([gcc, "--version"], gcc.parent).decode("utf-8", errors="replace").splitlines()[0]
    return gcc, {**env, "pandas": "2.2.3", "compiler_version": version, "compiler_sha256": parent.sha(gcc.read_bytes()), "machine": platform.machine(), "compile_flags": ["-O3", "-lm"], "hyrec": "2020_SWIFT"}


def _command(args, cwd):
    env = dict(os.environ)
    env.update({"LC_ALL": "C", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
    try:
        proc = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired as exc:
        raise P2IntegrityError("P2 compiler/runtime deadline exceeded") from exc
    require(proc.returncode == 0, "P2 compiler/runtime failed: " + proc.stderr[-1000:].decode("utf-8", errors="replace"))
    return proc.stdout


def _compile(runtime, root, gcc, dlna):
    require(dlna in (DLNA_FINE, DLNA_COARSE), "unsupported HYREC grid")
    files = dict(runtime)
    if dlna == DLNA_COARSE:
        h = files["hydrogen.h"]
        old = b"#define DLNA_SWIFT   0.002"
        require(h.count(old) == 1, "unexpected R34 step definition")
        files["hydrogen.h"] = h.replace(old, b"#define DLNA_SWIFT   0.004")
    bg8._materialize(files, root)
    exe = root / "hyrec_ext"
    _command([gcc, "-O3", *SOURCES, "-lm", "-o", exe], root)
    require(exe.is_file(), "HYREC compiler produced no executable")
    return exe, {"dlna": dlna, "source_sha256s": {n: parent.sha(v) for n, v in files.items()}, "header_only_refinement": dlna == DLNA_COARSE}


def _execute(exe, input_bytes, h, c, destination):
    destination.mkdir(exist_ok=False)
    inp = destination / "input.dat"
    inp.write_bytes(input_bytes)
    if isinstance(h, bytes):
        hp = destination / "H.txt"
        hp.write_bytes(h)
    else:
        require(h in ("DIRECT", "NATIVE"), "invalid control mode")
        hp = h
    out = destination / "raw.csv"
    _command([exe, inp, hp, format(c["n_H0_m^-3"] / 1e6, ".17g"), format(c["f_He_number"], ".17g"), out, NROWS], exe.parent)
    require(out.is_file() and out.stat().st_size < 1_000_000, "invalid HYREC output size")
    return out.read_bytes()


def _raw_table(raw):
    import numpy as np
    import pandas as pd
    d = pd.read_csv(io.BytesIO(raw))
    require(tuple(d.columns) == RAW_COLUMNS and d.shape == (NROWS, 4), "P2 raw grid/schema mismatch")
    v = d.to_numpy()
    n, z, xe, tb = v.T
    require(np.all(np.isfinite(v)) and np.all(np.diff(n) > 0) and np.all(np.diff(z) < 0)
            and np.max(np.abs(n - np.linspace(-math.log1p(ZMAX), 0., NROWS))) < 5e-14
            and np.max(np.abs(z - np.expm1(-n))) < 2e-10 and np.all(xe > 0) and np.all(tb > 0), "invalid P2 finite grid/domain")
    return d


def _interpolator(trajectory):
    import numpy as np
    import pandas as pd
    from scipy.interpolate import PchipInterpolator
    p = pd.read_csv(io.BytesIO(trajectory))
    require(len(p) == parent.NROWS and np.all(np.diff(p.N) > 0) and np.all(np.isfinite(p.H)) and np.all(p.H > 0)
            and p.N.iloc[0] == -22 and p.N.iloc[-1] == 0, "invalid finite P1R background table")
    return PchipInterpolator(p.N.to_numpy(), p.H.to_numpy(), extrapolate=False)


def _h_array(hint, c, dlna):
    import numpy as np
    count = int(math.log1p(ZMAX) / dlna) + 2
    z = np.arange(count, dtype=float) * (ZMAX / count)
    h = hint(-np.log1p(z)) * c["Hstar_s^-1"]
    require(np.all(np.isfinite(h)) and np.all(h > 0) and z[0] == 0 and z[-1] < ZMAX, "invalid external H array")
    return "".join(f"{v:.17e}\n" for v in h).encode("ascii"), count


def _derive(raw, hint, c):
    """R34 opacity convention and postprocessing, with explicit domain guard."""
    import numpy as np
    import pandas as pd
    from scipy.integrate import cumulative_trapezoid
    from scipy.interpolate import PchipInterpolator
    d = _raw_table(raw)
    n, z, xe, tb = (d[k].to_numpy() for k in RAW_COLUMNS)
    a = np.exp(n)
    hh = hint(n)
    require(np.all(np.isfinite(hh)) and np.all(hh > 0), "P2 history outside P1R domain")
    nH = c["n_H0_m^-3"] * np.exp(-3*n)
    nHe = c["n_He0_m^-3"] * np.exp(-3*n)
    ne = xe*nH
    rho = nH*c["m_H_kg"] + nHe*c["m_He_kg"]
    mu = rho/(nH+nHe+ne)
    gamma = a*ne*c["sigma_T_m2"]*c["c_m_s^-1"]/c["Hstar_s^-1"]
    rate = gamma/(a*hh)
    cumulative = np.concatenate([[0.], cumulative_trapezoid(rate, n)])
    tau = cumulative[-1]-cumulative
    vis = rate*np.exp(-np.minimum(tau,745.0))
    dln = PchipInterpolator(n, np.log(tb), extrapolate=False).derivative()(n)
    table = pd.DataFrame(dict(zip(TABLE_COLUMNS, (n,z,xe,ne,gamma,tau,vis,tb,dln,mu))))
    require(np.all(np.isfinite(table.to_numpy())) and np.all(np.diff(tau) <= 0) and tau[-1] == 0 and tau[0] > 1 and np.all(vis >= 0), "P2 opacity/visibility domain failure")
    norm = float(np.trapezoid(vis,n))
    peak = int(np.argmax(vis))
    order = np.argsort(tau)
    nt = np.interp(1.,tau[order],n[order])
    metrics = {"visibility_peak_z": float(z[peak]), "tau_eq_1_z": math.exp(-float(nt))-1., "visibility_integral": norm,
        "tau_start": float(tau[0]), "tau_present": float(tau[-1]), "x_e_start": float(xe[0]), "x_e_present": float(xe[-1]),
        "T_b_start_K": float(tb[0]), "T_b_present_K": float(tb[-1]), "fully_ionized_abs_error": abs(float(xe[0])-(1+2*c["f_He_number"])),
        "dlnTb_highz_median": float(np.median(dln[z>3000])), "dlnTb_lowz_median": float(np.median(dln[z<50])),
        "opacity_identity_max_rel": float(np.max(np.abs(rate-ne*c["sigma_T_m2"]*c["c_m_s^-1"]/(hh*c["Hstar_s^-1"]))/np.maximum(np.abs(rate),1e-300))),
        "baryon_density_max_rel": float(np.max(np.abs(rho/(c["rho_b0_kg_m3"]*np.exp(-3*n))-1))),
        "temperature_ratio_max": float(np.max(tb/(c["T_gamma0_K"]*(1+z)))), "xe_max": float(np.max(xe)), "xe_min": float(np.min(xe)), "grid_rows": len(d)}
    return table, metrics


def _table_bytes(table):
    return table.to_csv(index=False, float_format="%.17g", lineterminator="\n").encode("utf-8")


def _relative_columns(a, b):
    import numpy as np
    require(np.array_equal(a.N.to_numpy(), b.N.to_numpy()) and np.array_equal(a.z.to_numpy(), b.z.to_numpy()), "P2 comparison grid mismatch")
    mask = (b.z.to_numpy() >= 500) & (b.z.to_numpy() <= 1600)
    out = {}
    for key in ("x_e", "T_b_K"):
        v = np.abs(a[key].to_numpy()-b[key].to_numpy())/np.maximum(np.abs(b[key].to_numpy()),1e-300)
        out[key] = {"visibility_window_max_relative": float(v[mask].max()), "all_grid_max_relative": float(v.max())}
    return out


def _bind_background(archive, successor_root, instance, campaign, sources):
    """No caller-supplied helium or H. Verify actual same-instance table bytes."""
    require(campaign["status"] == "PASS_INTERNAL_NUMERICAL_CAMPAIGN" and campaign["scope"] == bg8.CLAIM
            and campaign["numerical_gates_pass"] is True and campaign["archived_comparison_pass"] is True
            and campaign["physical_provider_admitted"] is False and campaign["downstream_authority_inherited"] is False
            and campaign["D_over_H_validation_weight"] == 0, "P2 requires passed internal BG8 campaign")
    bg = campaign["background"]
    require(bg["instance"] == instance, "P2/BG8 instance mismatch")
    members = parent.read_sources(archive)
    if instance == "parent":
        require(successor_root is None, "parent P2 forbids successor authority")
        identity = parent.frozen_identity(archive)
        core = strict_loads(members[parent.CORE_FILE])
        trajectory = parent.trajectory_bytes(parent.replay_frozen(archive, identity).rows)
        recorded = parent.CANDIDATE
    else:
        identity = successor.successor_identity(archive, successor_root)
        core = successor.derive_core(members)
        recorded = successor.RECORDED_IDENTITY
        with parent._original_module(members) as (mod, np, _):
            cfg = replace(mod.Parameters(), rho_b_0=successor.RHO_B)
            require(asdict(cfg) == core["parameters"], "P2 source parameter binding mismatch")
            m2 = core["finite_instance"]["m_chi2"]
            grid = np.linspace(cfg.N_i,cfg.N_f,parent.NROWS)
            sol = mod.solve(m2,cfg,"Radau",grid)
            require(sol.success and np.array_equal(sol.t,grid) and np.all(np.isfinite(sol.y)), "P2 finite background execution failed")
            raw = mod.rows(sol,m2,cfg)
            require(all(tuple(r) == parent.COLUMNS for r in raw), "P2 background schema mismatch")
            rows = tuple(tuple(float(r[k]) for k in parent.COLUMNS) for r in raw)
        parent.audit_algebra(rows,core)
        trajectory = parent.trajectory_bytes(rows)
    require(bg["background_adapter_identity_sha256"] == identity.content_sha256() and bg["recorded_candidate_identity_sha256"] == recorded
            and bg["core_sha256"] == core["core_contract_sha256"] and bg["background_trajectory_sha256"] == parent.sha(trajectory)
            and bg["rho_b_0"] == core["parameters"]["rho_b_0"] and bg["m_chi2"] == core["finite_instance"]["m_chi2"], "P2/BG8 exact background binding mismatch")
    require(parent.read_sources(archive) == members, "VC1 source changed during P2 binding")
    if instance == "successor":
        require(successor.successor_identity(archive,successor_root) == identity, "P2 successor source changed")
    c = dict(strict_loads(sources["files"][CONSTANTS])["constants"])
    yp = float(campaign["central_primary"]["abundances"]["YPBBN"])
    require(0 < yp < 1 and bg["Hstar_s_inverse_input_anchor"] == c["Hstar_s^-1"], "P2 helium/Hstar binding mismatch")
    c["Y_p"], c["X_p"] = yp, 1-yp
    c["Omega_b"] = bg["rho_b_0"]/3
    c["Omega_cb"] = (bg["rho_b_0"]+core["parameters"]["rho_cdm_0"])/3
    c["rho_b0_kg_m3"] = c["rho_crit0_kg_m3"]*c["Omega_b"]
    c["n_H0_m^-3"] = c["rho_b0_kg_m3"]*c["X_p"]/c["m_H_kg"]
    c["n_He0_m^-3"] = c["rho_b0_kg_m3"]*yp/c["m_He_kg"]
    c["f_He_number"] = yp/(c["X_p"]*c["m_He_over_m_H"])
    require(abs(c["n_He0_m^-3"]/c["n_H0_m^-3"]/c["f_He_number"]-1)<1e-12, "P2 H/He mass convention mismatch")
    lines = sources["files"][INPUT].decode("ascii").splitlines()
    require(len(lines) == 25 and float(lines[1]) == c["T_gamma0_K"] and float(lines[11]) == 3.046, "R34 input format mismatch")
    for i, val in ((2,c["Omega_b"]),(3,c["Omega_cb"]),(10,yp)):
        lines[i] = format(val,".17g")
    return trajectory,c,("\n".join(lines)+"\n").encode("ascii")


def _peebles(source, root, trajectory, c, metrics):
    root.mkdir(exist_ok=False)
    (root/CONSTANTS).write_bytes(canonical_json({"constants":c}))
    (root/TRAJECTORY).write_bytes(trajectory)
    (root/R34_METRICS).write_bytes(canonical_json(metrics))
    text = source.decode("utf-8")
    for old,new in (("Path('/mnt/data/r34_work')", "Path(__file__).resolve().parent"),
                    ("'/mnt/data/r34_p1r_full/p1r_execution/P1R_FORWARD_TRAJECTORY_v0_2.csv'", "ROOT/'P1R_FORWARD_TRAJECTORY_v0_2.csv'")):
        require(text.count(old) == 1, "unexpected Peebles source path")
        text = text.replace(old,new)
    script = root/PEEBLES
    script.write_text(text,encoding="utf-8")
    _command([sys.executable,"-I",script],root)
    report = strict_loads((root/"P2_Independent_Peebles_Comparison_v0_1.json").read_bytes())
    require(report["role"] == "SECOND_IMPLEMENTATION_STRUCTURAL_CHECK_ONLY_NOT_P2_PROVIDER", "Peebles scope mismatch")
    return report


def _compute_p2(archive, successor_root, instance, campaign, sources):
    """Internal numerical implementation. Public replay always makes BG8 fresh."""
    gcc, env = _environment()
    trajectory,c,inp = _bind_background(archive,successor_root,instance,campaign,sources)
    hint = _interpolator(trajectory)
    oldc = strict_loads(sources["files"][CONSTANTS])["constants"]
    with tempfile.TemporaryDirectory(prefix="native-eset-p2-") as temp:
        root = Path(temp)
        fine,fi = _compile(sources["runtime"],root/"fine",gcc,DLNA_FINE)
        coarse,ci = _compile(sources["runtime"],root/"coarse",gcc,DLNA_COARSE)
        # Original archived parent oracle, not the new parent composition.
        oldraw = _execute(fine,sources["files"][INPUT],sources["files"][H_ARRAY],oldc,root/"archive")
        oldtable,_ = _derive(oldraw,_interpolator(sources["files"][TRAJECTORY]),oldc)
        oldtable_raw = _table_bytes(oldtable)
        archive = {"raw_exact_byte_match": oldraw == sources["files"][RAW_FINE], "table_exact_byte_match": oldtable_raw == sources["files"][ORACLE],
                   "raw_sha256": parent.sha(oldraw),"table_sha256":parent.sha(oldtable_raw),"role":"FROZEN_PARENT_HISTORICAL_REGRESSION_ONLY"}
        fh,fn = _h_array(hint,c,DLNA_FINE)
        ch,cn = _h_array(hint,c,DLNA_COARSE)
        fr = _execute(fine,inp,fh,c,root/"fresh_fine")
        cr = _execute(coarse,inp,ch,c,root/"fresh_coarse")
        f,fm = _derive(fr,hint,c); k,km = _derive(cr,hint,c)
        conv = _relative_columns(k,f)
        conv["peak_relative_shift"] = abs(km["visibility_peak_z"]-fm["visibility_peak_z"])/fm["visibility_peak_z"]
        direct = _execute(fine,inp,"DIRECT",c,root/"direct")
        native = _execute(fine,inp,"NATIVE",c,root/"native")
        ctrl = _relative_columns(_raw_table(native),_raw_table(direct))
        standard = {"role":"NEW_MATCHED_STANDARD_CONTROL_NOT_ESET_OR_ARCHIVED_STOCK_REPLAY", "comparisons":ctrl,
                    "direct_sha256":parent.sha(direct), "external_native_H_sha256":parent.sha(native),
                    "original_stock_exact_replay":"NOT_RUN_STOCK_SOURCE_AND_ORACLE_NOT_RECOVERED"}
        peebles = _peebles(sources["files"][PEEBLES],root/"peebles",trajectory,c,fm)
    target = strict_loads(sources["files"][R34_METRICS]) if instance == "parent" else {
        "visibility_peak_z":1085.402199291,"tau_eq_1_z":1091.137701258,"visibility_integral":.999947954654,
        "x_e_start":1.16470014605,"x_e_present":.000183618780161,"T_b_present_K":.0219183885446}
    compare = {o:bg8.relative(fm[o],float(target[o])) for o in ("visibility_peak_z","tau_eq_1_z","visibility_integral","x_e_start","x_e_present","T_b_present_K")}
    gates = {"SAME_INSTANCE_BG8_AND_BACKGROUND_BINDING_PASS":True,
        "FROZEN_PARENT_ARCHIVED_RAW_AND_TABLE_EXACT_PASS":all(archive[x] for x in ("raw_exact_byte_match","table_exact_byte_match")),
        "CONSTANTS_UNITS_AND_COMPOSITION_PASS":fm["baryon_density_max_rel"]<1e-12,
        "EXTERNAL_H_ADAPTER_EXECUTION_PASS":True,
        "H_HE_CHEMISTRY_PASS":fm["fully_ionized_abs_error"]<1e-4 and fm["xe_max"]<=1+2*c["f_He_number"]+1e-8 and fm["xe_min"]>0,
        "OPACITY_IDENTITY_PASS":fm["opacity_identity_max_rel"]<1e-12,
        "VISIBILITY_NORMALIZATION_PASS":abs(1-fm["visibility_integral"])<=1e-3,
        "BARYON_TEMPERATURE_PASS":abs(fm["dlnTb_highz_median"]+1)<1e-3 and abs(fm["dlnTb_lowz_median"]+2)<.05 and fm["temperature_ratio_max"]<=1+1e-8,
        "GRID_SOLVER_CONVERGENCE_PASS":max(conv[o]["visibility_window_max_relative"] for o in ("x_e","T_b_K"))<=1e-3 and conv["peak_relative_shift"]<=2e-3 and abs(1-fm["visibility_integral"])<=1e-3,
        "MATCHED_STANDARD_ADAPTER_PASS":max(ctrl[o]["visibility_window_max_relative"] for o in ("x_e","T_b_K"))<=1e-8,
        "INDEPENDENT_PEEBLES_STRUCTURAL_PASS":peebles["gate_pass"] is True,
        "ARCHIVED_HEADLINE_COMPARISON_PASS":max(compare.values())<REPORT_RTOL}
    status = "PASS_INTERNAL_P2_CAMPAIGN" if all(gates.values()) else "FAIL_INTERNAL_P2_CAMPAIGN_GATE"
    bg = campaign["background"]
    spec = {"schema":"NATIVE_ESET_P2_INTERNAL_RUN_SPEC_V1","backend_id":BACKEND,"theory_id":THEORY,"observable":OBSERVABLE,
        "scope":CLAIM,"instance":instance,"background_identity_sha256":bg["background_adapter_identity_sha256"],
        "recorded_candidate_identity_sha256":bg["recorded_candidate_identity_sha256"],"background_core_sha256":bg["core_sha256"],
        "background_trajectory_sha256":parent.sha(trajectory),"bg8_campaign_sha256":parent.sha(canonical_json(campaign)),
        "bg8_binding":"FRESH_FULL_INTERNAL_CAMPAIGN_SAME_BACKGROUND_NO_OLD_AUTHORITY", "bg8_run_spec":bg8.run_spec(instance,campaign), "source_pins":{n:PINS[n][1] for n in sources["raw"]},
        "vc1_archive_sha256":parent.ARCHIVE_SHA256,"input_sha256":parent.sha(inp),"constants_sha256":parent.sha(canonical_json(c)),
        "Y_p":c["Y_p"],"fine_h_sha256":parent.sha(fh),"coarse_h_sha256":parent.sha(ch),"grid_rows":NROWS,"domain_N":[-math.log1p(ZMAX),0.],
        "D_over_H_validation_weight":0,"physical_provider_admitted":False,"no_extrapolation":True}
    audit = {"scope":CLAIM,"status":status,"instance":instance,"metrics":fm,"coarse_metrics":km,"constants":c,"compile_controls":[fi,ci],
        "source_manifest_count":len(sources["manifest"]),"external_H_array_sizes":[fn,cn],"archived_parent_regression":archive,
        "new_internal_gates":gates,"historical_R34_gate_status":"SOURCE_REPORTED_11_PASS_NOT_ALL_FRESH_REPLAYED",
        "original_stock_reference_replay":"NOT_RUN_STOCK_SOURCE_AND_ORACLE_NOT_RECOVERED","grid_convergence":conv,"matched_standard_control":standard,
        "independent_peebles":peebles,"archived_headline_relative":compare,"comparison_tolerance":REPORT_RTOL,
        "original_successor_table_oracle":"NOT_RECOVERED" if instance=="successor" else "NOT_APPLICABLE",
        "physical_provider_admitted":False,"physical_outputs_authorized":[],"downstream_authority_inherited":False,"empirical_validation":"NOT_ESTABLISHED",
        "production_scoring_authorized":False,"canonical_graph_mutated":False,"P3_provider_admitted":False,"D_over_H_validation_weight":0}
    return spec,{"bg8_campaign.json":canonical_json(campaign),"audit.json":canonical_json(audit),"fine_raw.csv":fr,"coarse_raw.csv":cr,"table.csv":_table_bytes(f)},env,status


def replay_p2(vc1_archive,bg8_source_root,p2_source_root,instance,*,successor_source_root=None):
    require_capability(BACKEND,THEORY,OBSERVABLE)
    code=source_tree_digest()
    sources=read_sources(p2_source_root,instance)
    require((instance=="successor") == (successor_source_root is not None), "P2 successor authority must match instance")
    _environment()
    campaign=bg8.replay_bg8(vc1_archive,bg8_source_root,instance,successor_source_root=successor_source_root)
    out=_compute_p2(vc1_archive,successor_source_root,instance,campaign,sources)
    require(read_sources(p2_source_root,instance)["raw"]==sources["raw"] and source_tree_digest()==code,"P2 source/code changed during execution")
    return out


def _artifacts(replay,code):
    require_sha256(code)
    spec,outputs,env,status=replay
    outputs={**outputs,"run_spec.json":canonical_json(spec)}
    spec_sha=parent.sha(outputs["run_spec.json"])
    run_id="p2-"+parent.semantic({"spec_sha256":spec_sha,"code_sha256":code,"environment":env})
    receipt={"schema":SCHEMA,"run_id":run_id,"spec_sha256":spec_sha,"code_sha256":code,"environment":env,
        "output_files":{n:parent.sha(v) for n,v in outputs.items()},"campaign_status":status,"claim_boundary":CLAIM,
        "physical_provider_admitted":False,"physical_outputs_authorized":[],"empirical_validation":"NOT_ESTABLISHED",
        "downstream_authority_inherited":False,"production_scoring_authorized":False,"D_over_H_validation_weight":0}
    raw=canonical_json(receipt)
    return receipt,{**outputs,"receipt.json":raw,"receipt.sha256":(parent.sha(raw)+"\n").encode("ascii")}


def run_p2(vc1_archive,bg8_source_root,p2_source_root,instance,output_root,*,successor_source_root=None):
    code=source_tree_digest(); r=replay_p2(vc1_archive,bg8_source_root,p2_source_root,instance,successor_source_root=successor_source_root)
    require(source_tree_digest()==code,"P2 package changed")
    rec,files=_artifacts(r,code)
    root=Path(output_root); require(not root.is_symlink(),"symlink output root denied")
    folder=root/rec["run_id"];folder.mkdir(parents=True,exist_ok=False)
    try:
        for n,b in files.items():write_immutable(folder/n,b)
    except BaseException:
        for n in files:(folder/n).unlink(missing_ok=True)
        folder.rmdir();raise
    return {"status":r[3],"run_id":rec["run_id"],"output_dir":str(folder),"receipt_sha256":parent.sha(files["receipt.json"]),"physical_provider_admitted":False,"claim_boundary":CLAIM}


def verify_p2_receipt(vc1_archive,bg8_source_root,p2_source_root,instance,path,*,successor_source_root=None,expected_sha256=None):
    path=Path(path);folder=path.parent
    require(path.name=="receipt.json" and folder.is_dir() and not folder.is_symlink(),"invalid P2 receipt path")
    require({p.name for p in folder.iterdir()}==ARTIFACTS,"wrong P2 artifact inventory")
    files={}
    for name in ARTIFACTS:
        p=resolve_regular_file(folder,name);limit=4_000_000 if name=="bg8_campaign.json" else 2_000_000
        require(p.stat().st_size<=limit,"P2 artifact exceeds resource budget")
        with p.open("rb") as f:raw=f.read(limit+1)
        require(len(raw)<=limit,"P2 artifact grew beyond limit");files[name]=raw
    digest=parent.sha(files["receipt.json"])
    require(expected_sha256 is None or require_sha256(expected_sha256)==digest,"external P2 receipt digest mismatch")
    require(files["receipt.sha256"]==(digest+"\n").encode("ascii"),"P2 sidecar mismatch")
    rec=strict_loads(files["receipt.json"]);code=source_tree_digest()
    require(type(rec) is dict and canonical_json(rec)==files["receipt.json"] and rec.get("schema")==SCHEMA and rec.get("code_sha256")==code,"P2 receipt schema/package mismatch")
    require(rec.get("claim_boundary")==CLAIM and rec.get("physical_provider_admitted") is False and rec.get("physical_outputs_authorized")==[] and rec.get("D_over_H_validation_weight")==0,"P2 receipt claim firewall mismatch")
    replay=replay_p2(vc1_archive,bg8_source_root,p2_source_root,instance,successor_source_root=successor_source_root)
    require(source_tree_digest()==code,"P2 package changed during verification")
    expected,raw=_artifacts(replay,code)
    require(folder.name==expected["run_id"] and files==raw,"P2 receipt differs from fresh execution")
    return {"status":"VERIFIED_P2_FRESH_INTERNAL_EXECUTION_ONLY","campaign_status":replay[3],"receipt_sha256":digest,"external_digest_matched":expected_sha256 is not None,"physical_provider_admitted":False,"empirical_validation":"NOT_ESTABLISHED"}
