"""Pinned R31 PRIMAT-rate bridge. New internal BG8 execution, never admission.

The parent R30 oracle and R31 extension are distinct from the missing STEP14
successor wrapper. The numerical runtime retains the R6 conditional weak entry,
R14 weak tables, source-native PRIMAT p coordinates and scoped P1R background.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import io
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys
import tempfile
from types import MappingProxyType
import zipfile

from native_eset.backends import v172 as parent, v172_successor as successor
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, source_tree_digest, write_immutable
from native_eset.serialization import require_relative_path, require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-bg8-primat-r31-internal"
THEORY = parent.THEORY
OBSERVABLE = "bg8_source_native_internal_composition_and_response"
CLAIM = "BG8_SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_PHYSICAL_PROVIDER"
SCHEMA = "NATIVE_ESET_BG8_R31_INTERNAL_RECEIPT_V1"
R31 = "Native_ESET_Round16_Round14R31_BG8_Mass7_Richardson_Tail_Resolution_Audit_v0_1.zip"
R32 = "Native_ESET_Round16_Round14R32_BG8_Physical_Abundance_Authority_Admission_v0_1.zip"
R6 = "Native_ESET_Round16_Round14R6_BG8_Predecoupling_Weak_History_Internal_Bridge_v0_1.zip"
STEP12 = "BG8_Rerooted_LowerBaryon_Successor_Replay_Report_v0_1.md"
STEP14 = "R30_Rerooted_Successor_Provider_Audit_Report_v0_1.md"
STEP15 = "BG8_Rerooted_Successor_Physical_Abundance_Authority_Report_v0_1.md"
MERGE = "MERGE_STDOUT.txt"
R14_MEMBER = "inputs/Native_ESET_Round16_Round14R14_BG8_PrecisionWeak_Full26x100_Propagation_v0_1.zip"
WHEEL = "inputs/primat-0.3.3-exact-commit.whl"
BRIDGE = "source/r31_bridge_base.py"
ORACLE = "inputs/R30_ESET_Background_PRIMAT_p_Robust_Envelope_Execution_v0_1.json"
R30_AUDIT = "inputs/BG8_R30_PRIMAT_p_Semantics_Transport_and_ESET_Background_Bridge_Audit_v0_1.json"
TAIL_ORACLE = "results/R31_mass7_h1p28_execution_v0_1.json"
R6_AUDIT = "BG8_Predecoupling_Weak_History_Execution_Audit_v0_1.json"
R32_AUTHORITY = "results/BG8_Current_BBN_Composition_Authority_v0_1.json"
PRIMAT_COMMIT = "4bf97d5082eee54b9df50d88f43182bb651fea80"
PINS = MappingProxyType({
    R31: (7151771, "52e3cfeecb16f1f5b86bd3f2f6d8db8c8f847d002a48b14ab296b81f32a954cf"),
    R32: (28590, "3cc43bf7e7a0c3b764ad2ad9f921893cdaa273d647f8a0959c1b5938225e64e7"),
    R6: (42450, "ce07fe91dfa0fc321cc582e6bbbddcb02515e09e82eca8bd2d5c3fde7a58f1b3"),
    STEP12: (1189, "e2187aa2a404ad78e495e233bf834194db8101011db1249f83888d6df75a9785"),
    STEP14: (1751, "2425b962dc4b7ac345f0955f9613cc150601154c216764c2ed84944b764170d8"),
    STEP15: (1343, "b93cb090c9ebc3533a6d50ba31b2884bacfb9374df85ecafc539d6aed67bdfbf"),
    MERGE: (14556, "1046350d476fbc51ccd03fc0b615538bb91aff0678a03d16a07d0ba10d19834f"),
})
INNER_PINS = MappingProxyType({
    R14_MEMBER: (682306, "9fdceaa1898d97fd8470e709a59d17ddb09035a5c93ffd6d61cc1838763571be"),
    WHEEL: (6517657, "43e835865331ac93322907a2a5ff531ccf2163b43c9b8b94f0c75012f1f3d4ee"),
    BRIDGE: (6223, "0472d21a22db3e7af7cd7597694418a00230926c80ab208bc519a8692862a43c"),
    ORACLE: (176869, "6fe8b617921d3bd662c1c1135181120a8143c7966f898ecca12f290c694c5441"),
    TAIL_ORACLE: (77752, "ec3f0b84cf0412226d1c8fe1b02fefb88cc0b69ca42cec5acbacd38361ced373"),
})
OBS = ("YPBBN", "DoH", "He3oH", "Li7oH")
STEPS = (0.16, 0.32, 0.64)
PRIMARY = (2e-6, 3e-16, 0.03)
TIGHT = (8e-7, 8e-17, 0.015)
AGGREGATE_TOL = 0.01  # original R28/R31, not relaxed
REPLAY_RTOL = 1e-4  # new finite engineering comparison, not historical bit equality
BARYON_TOL = 1e-10
NEGATIVE_TOL = 1e-12
OMEGA_PARENT = 0.024879441347977923
ARTIFACTS = frozenset({"run_spec.json", "campaign.json", "receipt.json", "receipt.sha256"})
MAX_CAMPAIGN_BYTES = 4_000_000


class BG8IntegrityError(ValueError):
    """Invalid external source, run identity or receipt."""


def require(c, label):
    if not c:
        raise BG8IntegrityError(label)


def relative(a, b):
    return abs(a-b)/max(abs(a), abs(b), 1e-300)


def _pinned(root, name, pin):
    path = resolve_regular_file(Path(root), name)
    size, digest = pin
    require(path.stat().st_size == size, "BG8 source size mismatch: " + name)
    with path.open("rb") as f:
        raw = f.read(size+1)
    require(len(raw) == size and parent.sha(raw) == digest, "BG8 source SHA mismatch: " + name)
    return raw


def _zip_members(raw, *, max_total=64_000_000):
    """Read exact trusted ZIP after outer pin; reject paths and zip bombs."""
    result = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        require(len(infos) <= 5000 and len({i.filename for i in infos}) == len(infos), "duplicate or excessive ZIP members")
        require(sum(i.file_size for i in infos) <= max_total, "BG8 ZIP extraction budget exceeded")
        for i in infos:
            # ZipInfo.filename is already normalized (including Windows separators
            # and NUL truncation). Validate the original name before using it.
            raw_name = i.orig_filename
            require_relative_path(raw_name[:-1] if raw_name.endswith("/") else raw_name)
            require(raw_name == i.filename, "BG8 ZIP filename normalization denied")
            mode = (i.external_attr >> 16) & 0xFFFF
            require(not stat.S_ISLNK(mode), "BG8 ZIP symlink denied")
            if i.is_dir():
                continue
            with z.open(i) as f:
                b = f.read(i.file_size+1)
            require(len(b) == i.file_size, "BG8 ZIP member length mismatch")
            result[i.filename] = b
    return result


def _manifest(members, expected_count):
    manifest = strict_loads(members["SOURCE_MEMBER_HASHES.json"])
    if "members" in manifest:
        records = [(x["path"], x["sha256"], x["size_bytes"]) for x in manifest["members"]]
    else:
        records = [(k, v, None) for k, v in manifest.items()]
    require(len(records) == expected_count and len({x[0] for x in records}) == expected_count,
            "BG8 manifest inventory mismatch")
    for name, digest, size in records:
        require(name in members and parent.sha(members[name]) == require_sha256(digest)
                and (size is None or size == len(members[name])), "BG8 member SHA mismatch: " + name)
    return expected_count


def read_sources(root, instance):
    require(instance in ("parent", "successor"), "unknown fixed BG8 instance")
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), "explicit BG8 source directory required")
    names = (R31, R32, R6) if instance == "parent" else tuple(PINS)
    raw = {n: _pinned(root, n, PINS[n]) for n in names}
    r31, r32, r6 = (_zip_members(raw[n]) for n in (R31, R32, R6))
    for name, (size, digest) in INNER_PINS.items():
        require(len(r31[name]) == size and parent.sha(r31[name]) == digest, "BG8 inner source pin mismatch: " + name)
    r14 = _zip_members(r31[R14_MEMBER])
    counts = {"R31": _manifest(r31, 17), "R32": _manifest(r32, 16), "R14": _manifest(r14, 23),
              "R6": _manifest(r6, 6)}
    wheel = _zip_members(r31[WHEEL])
    meta = wheel["primat-0.3.3.dist-info/METADATA"].decode("utf-8")
    require("Version: 0.3.3\n" in meta and "License-Expression: GPL-3.0-or-later\n" in meta,
            "unexpected PRIMAT wheel identity/license")
    require("Tag: cp313-cp313-manylinux_2_17_x86_64" in wheel["primat-0.3.3.dist-info/WHEEL"].decode(),
            "unexpected PRIMAT wheel ABI")
    require("primat-0.3.3.dist-info/licenses/COPYING" in wheel and "primat-0.3.3.dist-info/licenses/LICENCE" in wheel,
            "missing archived PRIMAT license notices")
    audit = strict_loads(r31[R30_AUDIT])
    require(audit["upstream"]["PRIMAT_commit"] == PRIMAT_COMMIT and
            audit["upstream"]["PRIMAT_exact_wheel_sha256"] == INNER_PINS[WHEEL][1], "PRIMAT source provenance mismatch")
    oracle = strict_loads(r31[ORACLE])
    require(len(oracle["active"]) == 61 and len(oracle["fixed"]) == 6 and len(oracle["raw_records"]) == 61
            and oracle["steps"] == list(STEPS), "R30 oracle nuisance inventory mismatch")
    auth = strict_loads(r32[R32_AUTHORITY])
    require(auth["branch"]["primat_commit"] == PRIMAT_COMMIT and auth["status"] == "ADMITTED_SCOPED"
            and auth["uncertainty_semantics"]["physical_cross_reaction_covariance"] == "UNKNOWN_NOT_ZERO",
            "unexpected historical R32 authority")
    return {"raw": raw, "r31": r31, "r14": r14, "r32": r32, "r6": r6, "wheel": wheel,
            "manifest_counts": counts, "oracle": oracle, "audit": audit, "old_authority": auth}


def _materialize(files, root):
    root.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        path = root / require_relative_path(name)
        write_immutable(path, raw)


def _runtime_contract():
    # The recovered wheel is a specific CPython/Linux binary build. No fallback
    # to another upstream package, optional JIT setting or numerical dependency.
    import importlib.metadata as md
    require(sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 13)
            and platform.system() == "Linux" and platform.machine() == "x86_64", "BG8 pinned wheel requires Linux x86_64 CPython 3.13")
    versions = {k: md.version(k) for k in ("numpy", "scipy", "numba", "llvmlite")}
    require(versions == {"numpy": "2.3.5", "scipy": "1.17.0", "numba": "0.65.1", "llvmlite": "0.47.0"},
            "BG8 local numerical dependency lock mismatch")
    return {"python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
            **versions, "primat": "0.3.3", "primat_commit": PRIMAT_COMMIT,
            "nuclear_kernel": "PRIMAT_PYTHON_LT_KERNEL_NUMBA_ENABLED", "workers": 4}


def _bridge(sources, tmp):
    """Execute only the pinned original bridge definitions, relocating two paths."""
    _materialize(sources["r14"], tmp/"r14")
    _materialize(sources["wheel"], tmp/"site")
    require(not any(k == "primat" or k.startswith("primat.") for k in sys.modules), "BG8 worker must start without PRIMAT imports")
    text = sources["r31"][BRIDGE].decode("utf-8")
    stop = "if __name__=='__main__':"
    require(text.count(stop) == 1, "unexpected R31 bridge main marker")
    text = text.split(stop)[0]
    for old, new in (("'/mnt/data/r31_primat/site'", repr(str(tmp/"site"))),
                     ("'/mnt/data/r31_r14/r14_precision_weak_full_network.py'", repr(str(tmp/"r14/r14_precision_weak_full_network.py")))):
        require(text.count(old) == 1, "unexpected R31 bridge path")
        text = text.replace(old, new)
    ns = {"__file__": str(tmp/"r31_bridge_base.py"), "__name__": "r31_bridge_defs"}
    exec(compile(text, ns["__file__"], "exec"), ns)
    for name, module in list(sys.modules.items()):
        if name == "primat" or name.startswith("primat."):
            filename = getattr(module, "__file__", None)
            require(filename is not None and Path(filename).resolve().is_relative_to((tmp/"site").resolve()),
                    "PRIMAT imported outside exact extracted wheel: " + name)
    require(ns["CFG"].use_numba is True and list(ns["ACTIVE"]) == sources["oracle"]["active"]
            and list(ns["FIXED"]) == sources["oracle"]["fixed"] and tuple(ns["STEPS"]) == STEPS,
            "PRIMAT native nuisance/kernel identity mismatch")
    require(len(ns["SP"]) == 12 and len(ns["P_NAMES"]) == 67 and len(set(ns["P_NAMES"])) == 67,
            "PRIMAT LT network inventory mismatch")
    return ns


def _background(ns, sources, archive, successor_root, instance):
    """Fresh source-derived finite background; rebind actual nested R11 globals."""
    from scipy.integrate import solve_ivp
    from scipy.interpolate import PchipInterpolator
    from scipy.optimize import brentq
    import numpy as np
    members = parent.read_sources(archive)
    if instance == "parent":
        require(successor_root is None, "parent BG8 forbids successor authority")
        identity = parent.frozen_identity(archive)
        core = strict_loads(members[parent.CORE_FILE])
        reference = parent.CANDIDATE
        frozen = parent.replay_frozen(archive, identity)
        full_rows, p1r_comparison = frozen.rows, frozen.comparison
    else:
        require(successor_root is not None, "successor BG8 requires exact authority root")
        identity = successor.successor_identity(archive, successor_root)
        core = successor.derive_core(members)
        reference = successor.RECORDED_IDENTITY
        # New internal execution, not a claim that STEP11's missing oracle is recovered.
        with parent._original_module(members) as (mod, np, _):
            cfg = replace(mod.Parameters(), rho_b_0=successor.RHO_B)
            from dataclasses import asdict
            require(asdict(cfg) == core["parameters"], "successor source parameter binding mismatch")
            m2 = core["finite_instance"]["m_chi2"]
            grid = np.linspace(cfg.N_i, cfg.N_f, parent.NROWS)
            sol = mod.solve(m2, cfg, "Radau", grid)
            require(sol.success and np.array_equal(sol.t, grid) and np.all(np.isfinite(sol.y)), "successor BG8 background failed")
            raw = mod.rows(sol, m2, cfg)
            require(all(tuple(r) == parent.COLUMNS for r in raw), "successor background schema mismatch")
            full_rows = tuple(tuple(float(r[k]) for k in parent.COLUMNS) for r in raw)
        p1r_comparison = {"original_oracle": "NOT_RECOVERED", "independent_algebra": parent.audit_algebra(full_rows, core),
                          "original_31_gate_campaign_in_this_call": "NOT_RUN"}
    r11 = ns["NS"]["ns"]
    grid = r11["r7_N"]
    require(len(grid) == 701 and np.all(np.diff(grid)>0), "R7 background grid mismatch")
    with parent._original_module(members) as (mod, np, _):
        p = replace(mod.Parameters(), rho_b_0=core["parameters"]["rho_b_0"])
        from dataclasses import asdict
        require(asdict(p) == core["parameters"], "dense BG8 source parameter binding mismatch")
        m2 = core["finite_instance"]["m_chi2"]
        hstar = mod.physical_unit_anchor(p)["Hstar_s_inverse_if_reduced_planck_anchor_is_adopted"]
        dense = solve_ivp(lambda n, y: mod.rhs(n,y,m2,p),(-22.,-15.),[p.chi_i,p.v_i,p.s_i,p.rPi_i],
                          method="Radau",rtol=2e-11,atol=2e-13,max_step=.01,dense_output=True)
        require(dense.success and np.all(np.isfinite(dense.y)), "R7 dense background solve failed")
        def T9(n):
            return p.T_gamma0_K*mod.species(float(n),p)["T_gamma_over_T0"]/1e9
        def Hs(n):
            return mod.background(float(n),dense.sol(float(n)),m2,p)["H"]*hstar
        n0 = float(brentq(lambda n:T9(n)-1.,-22.,-18.))
        require(abs(n0-float(grid[0]))<1e-10 and grid[-1]==-15, "T9=1 handoff mismatch")
        r6 = strict_loads(sources["r6"][R6_AUDIT])
        xn_entry = r6["entry_state"]["X_n_at_N_minus22"]
        require(xn_entry == 0.20645540684936178, "conditional R6 weak entry mismatch")
        weak = ns["weakT9"]
        pre = solve_ivp(lambda n,x:[(weak(T9(n))[1]*(1-x[0])-weak(T9(n))[0]*x[0])/Hs(n)],
                        (-22.,n0),[xn_entry],method="Radau",rtol=1e-11,atol=1e-13,max_step=.005)
        require(pre.success and np.all((pre.y>=0)&(pre.y<=1)), "conditional weak history failure")
        xn_fresh = float(pre.y[0,-1])
        t_new = np.array([T9(n) for n in grid]); h_new = np.array([Hs(n) for n in grid])
        ratio = p.rho_b_0/0.15
        density = r11["r7_rhob"]*ratio
        # Verify the physical baryon scaling from the actual source anchor, not just CFG.
        rho0 = r11["RHO_B0_G_CM3"]*ratio
        rhoerr = float(np.max(np.abs(density/(rho0*np.exp(-3*grid))-1)))
        require(rhoerr<1e-12 and np.all(t_new>0) and np.all(h_new>0), "R7 density/history mismatch")
        # Dense bridge and 2201-row source solution must agree on overlapping points.
        hi=parent.COLUMNS.index("H"); ti=parent.COLUMNS.index("T_gamma_over_T0")
        overlap=[r for r in full_rows if -22<=r[0]<=-15]
        overlap_h=max(relative(Hs(r[0])/hstar,r[hi]) for r in overlap)
        overlap_t=max(relative(T9(r[0])*1e9/p.T_gamma0_K,r[ti]) for r in overlap)
        require(max(overlap_h,overlap_t)<1e-8, "dense history differs from finite background")
        parent_knot={"H_relative_max":float(np.max(np.abs(h_new/r11["r7_H"]-1))),
                     "T9_relative_max":float(np.max(np.abs(t_new/r11["r7_T9"]-1)))}
        if instance=="parent":
            require(max(parent_knot.values())<1e-10, "fresh parent differs from archived R7 H/T9 knots")
            # Exact historical R14/R30 uses a frozen R13 entry, not our new weak integration.
            xn=float(ns["xn"])
            require(xn==0.13509519153646068, "frozen parent weak entry mismatch")
            h_used,t_used=r11["r7_H"],r11["r7_T9"]
        else:
            xn=xn_fresh
            require(abs(xn-.134890549331910)<1e-9, "fresh successor differs from STEP12 conditional handoff")
            h_used,t_used=h_new,t_new
        # Update the actual nested R11 interpolation globals and its exported R14/bridge references.
        for key, values in (("_T9_i",t_used),("_H_i",h_used),("_rhob_i",density)):
            r11[key]=PchipInterpolator(grid,values,extrapolate=False)
        r11["RHO_B0_G_CM3"]=rho0
        r11["ETA_B"]=float(r11["ETA_B"])*ratio
        ns["NS"]["entries"]["ESET"]=xn
        ns["xn"]=xn
        ns["CFG"].Omegabh2=OMEGA_PARENT*ratio
        ns["NUCL"]=ns["UpdateNuclearRates"](ns["CFG"])
        require(ns["NUCL"].species_LT==ns["SP"] and list(ns["NUCL"]._lt_net.names[1:])==list(ns["P_NAMES"]),
                "rebound PRIMAT species/reaction registry changed")
        require(ns["rhob"].__globals__ is r11 and ns["Hs"].__globals__ is r11 and ns["T9"].__globals__ is r11,
                "nested runtime binding is not actual R11 namespace")
        rb=max(relative(ns["rhob"](float(n)),float(d)) for n,d in zip(grid,density))
        hb=max(relative(ns["Hs"](float(n)),float(d)) for n,d in zip(grid,h_used))
        tb=max(relative(ns["T9"](float(n)),float(d)) for n,d in zip(grid,t_used))
        require(max(rb,hb,tb)<1e-12, "nested runtime history rebind failure")
        history=[[float(n),float(t),float(h),float(d)] for n,t,h,d in zip(grid,t_used,h_used,density)]
    require(parent.read_sources(archive)==members, "VC1 source changed during BG8 background generation")
    if instance=="successor":
        require(successor.successor_identity(archive,successor_root)==identity, "successor authority changed")
    return {"instance":instance,"background_adapter_identity_sha256":identity.content_sha256(),
            "recorded_candidate_identity_sha256":reference,"original_successor_payload_verified":False if instance=="successor" else None,
            "core_sha256":core["core_contract_sha256"],"family_sha256":core["family_contract_sha256"],
            "background_trajectory_sha256":parent.sha(parent.trajectory_bytes(full_rows)),"background_comparison":p1r_comparison,
            "dense_history_sha256":parent.sha(canonical_json(history)),"dense_history":history,"dense_history_rows":len(history),
            "dense_vs_finite_H_relative_max":overlap_h,"dense_vs_finite_T_relative_max":overlap_t,
            "parent_knot_comparison":parent_knot,"N_start":n0,"N_end":-15.,"T9_start":float(t_used[0]),"T9_end":float(t_used[-1]),
            "conditional_Xn_at_minus22":xn_entry,"fresh_weak_Xn_at_T9_1":xn_fresh,"used_Xn_at_T9_1":xn,
            "weak_entry_policy":"FROZEN_R13_PARENT_ENTRY" if instance=="parent" else "FRESH_POST_MINUS22_FROM_CONDITIONAL_R6_ENTRY",
            "rho_b_0":p.rho_b_0,"m_chi2":m2,"rho_b0_g_cm3":rho0,"Omegabh2":ns["CFG"].Omegabh2,
            "Hstar_s_inverse_input_anchor":hstar,"density_ratio_to_parent":ratio,"baryon_density_formula_relative_max":rhoerr,
            "nested_history_rebind_relative_max":{"H":hb,"T9":tb,"rho_b":rb}}


# Forked workers inherit only the freshly bound original bridge definitions.
_WORKER_NS = None


def _solve_case(assign, settings=PRIMARY):
    import numpy as np
    from scipy.integrate import solve_ivp
    ns = _WORKER_NS
    require(ns is not None, "BG8 worker context missing")
    require(set(assign)<=set(ns["ACTIVE"]) and all(math.isfinite(v) and abs(v)<=1.28 for v in assign.values()),
            "invalid internal nuisance assignment")
    ns["reset_p"]()
    for name,value in assign.items():
        setattr(ns["CFG"],"p_"+name,float(value))
    nucl=ns["NUCL"]; nucl.apply_variations(ns["CFG"])
    sp=ns["SP"]; y=np.zeros(len(sp)); y[sp.index("n")]=ns["xn"]; y[sp.index("p")]=1-ns["xn"]
    def rhs(n,Y):
        n=float(n);return np.asarray(nucl.rhsLT(Y,ns["T9"](n)*1e9,ns["rhob"](n),ns["wn"],ns["wp"]))/ns["Hs"](n)
    def jac(n,Y):
        n=float(n);return np.asarray(nucl.JacobianLT(Y,ns["T9"](n)*1e9,ns["rhob"](n),ns["wn"],ns["wp"]))/ns["Hs"](n)
    sol=solve_ivp(rhs,(ns["N0"],ns["NF"]),y,method="Radau",jac=jac,rtol=settings[0],atol=settings[1],max_step=settings[2])
    require(sol.success and sol.t[-1]==ns["NF"] and np.all(np.isfinite(sol.y)), "BG8 Radau solve failed")
    weights=np.array([ns["Amap"][s] for s in sp]); mass_error=float(np.max(np.abs(weights@sol.y-1)))
    minimum=float(np.min(sol.y))
    require(mass_error<BARYON_TOL and minimum>=-NEGATIVE_TOL, "BG8 unprojected state conservation/positivity failure")
    out=ns["diag"](sol.y[:,-1])
    require(all(math.isfinite(float(x)) and x>0 for x in out.values()), "invalid BG8 diagnostic abundance")
    return {"abundances":out,"minimum_unprojected_abundance":minimum,"baryon_residual_max":mass_error,
            "solver_nodes":len(sol.t)}


def _coordinate_worker(task):
    name, steps=task
    return {"reaction":name,"steps":{str(h):{"plus":_solve_case({name:h}),"minus":_solve_case({name:-h})} for h in steps}}


def _witness_worker(task):
    label, assign=task
    return label,{"plus":_solve_case(assign),"minus":_solve_case({n:-v for n,v in assign.items()})}


def _values(rec):
    return rec["abundances"]


def _gradient(records, names, active, steps):
    by={r["reaction"]:r["steps"] for r in records}
    require(len(by)==len(records)==len(active) and set(by)==set(active), "incomplete nuisance response inventory")
    require(all(set(v)==set(map(str,steps)) for v in by.values()), "incomplete finite-difference step inventory")
    return {o:{str(h):{n:(math.log(_values(by[n][str(h)]["plus"])[o])-math.log(_values(by[n][str(h)]["minus"])[o]))/(2*h)
                       if n in by else 0.0 for n in names} for h in steps} for o in OBS}


def _richardson(grad, names, h1, h2):
    require(h2==2*h1,"Richardson pair not a factor of two")
    return {o:{n:(4*grad[o][str(h1)][n]-grad[o][str(h2)][n])/3 for n in names} for o in OBS}


def _aggregate(grad, names):
    a=[abs(grad[n]) for n in names]
    return {"l1":math.fsum(a),"l2":math.sqrt(math.fsum(x*x for x in a)),"top5_l1":math.fsum(sorted(a,reverse=True)[:5])}


def _summary(m1,m2,names):
    result={}
    for o in OBS:
        a,b=_aggregate(m1[o],names),_aggregate(m2[o],names)
        d={k:relative(a[k],b[k]) for k in a}
        result[o]={"production":a,"coarse":b,"relative_change":d,"pass":max(d.values())<AGGREGATE_TOL}
    return result


def _witnesses(pool, m1,m2,names,active,central,observables=OBS):
    tasks=[]; signs={}
    for o in observables:
        for label,m in (("production",m1),("coarse",m2)):
            a={n:float((m[o][n]>0)-(m[o][n]<0)) for n in active if m[o][n]!=0}
            key=o+":"+label;signs[key]=a;tasks.append((key,a))
    raw=dict(pool.map(_witness_worker,tasks));result={}
    for o in observables:
        d={}
        for label in ("production","coarse"):
            key=o+":"+label;values=raw[key]
            d[label]={"assignments":signs[key],"raw":values,
                      "plus_log_shift":math.log(_values(values["plus"])[o]/central[o]),
                      "minus_log_shift":math.log(_values(values["minus"])[o]/central[o])}
        a,b=d["production"],d["coarse"]
        d["relative_change"]={k:relative(a[k],b[k]) for k in ("plus_log_shift","minus_log_shift")}
        d["pass"]=max(d["relative_change"].values())<AGGREGATE_TOL;result[o]=d
    return result


def _archived_comparison(records, oracle, steps):
    # Every old parent plus/minus response value, not just a headline norm.
    actual={x["reaction"]:x["steps"] for x in records}
    if steps==STEPS:
        reference={x["reaction"]:x["steps"] for x in oracle["raw_records"]}
    else:
        reference={x["reaction"]:{str(steps[0]):{k:x[k] for k in ("plus","minus")}} for x in oracle["records_h1p28"]}
    require(set(actual)==set(reference),"archived response inventory mismatch")
    count=exact=0;worst=0.;by_obs={o:0. for o in OBS}
    for n in reference:
        for h in map(str,steps):
            for k in ("plus","minus"):
                for o in OBS:
                    a,b=_values(actual[n][h][k])[o],reference[n][h][k][o]
                    e=relative(a,b);worst=max(worst,e);by_obs[o]=max(by_obs[o],e)
                    count+=1;exact+=float(a).hex()==float(b).hex()
    return {"cells":count,"binary64_equal":exact,"max_relative":worst,"max_by_observable":by_obs,
            "engineering_tolerance":REPLAY_RTOL,"pass":worst<REPLAY_RTOL}


def _campaign(ns, sources, bg, instance):
    global _WORKER_NS
    _WORKER_NS=ns
    names=list(ns["P_NAMES"]);active=list(ns["ACTIVE"]);fixed=list(ns["FIXED"])
    require(set(names)==set(active)|set(fixed) and not set(active)&set(fixed),"BG8 coordinate partition mismatch")
    # Original recovered solve_with versus our non-clipping audit wrapper.
    original=ns["solve_with"]({});primary=_solve_case({});tight=_solve_case({},TIGHT)
    central=_values(primary);convergence={o:relative(central[o],_values(tight)[o]) for o in OBS}
    require(all(float(central[o]).hex()==float(original[o]).hex() for o in OBS),"audit wrapper changed original central solution")
    reference=sources["oracle"]["central"] if instance=="parent" else strict_loads(sources["raw"][MERGE])["central"]
    central_ref={o:relative(central[o],reference[o]) for o in OBS}
    with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context("fork")) as pool:
        records=list(pool.map(_coordinate_worker,[(n,STEPS) for n in active]))
        grad=_gradient(records,names,active,STEPS)
        prod=_richardson(grad,names,.16,.32);coarse=_richardson(grad,names,.32,.64)
        summary=_summary(prod,coarse,names)
        witnesses=_witnesses(pool,prod,coarse,names,active,central)
        # The parent archive already required R31. Replay that exact extension.
        # On the successor use the same upward octave only for its own L1-only
        # mass-7 tail failure with all other gates passing.
        li=summary["Li7oH"]["relative_change"]
        tail_trigger=instance=="parent" or (not summary["Li7oH"]["pass"] and li["l1"]>=AGGREGATE_TOL
            and max(li["l2"],li["top5_l1"])<AGGREGATE_TOL and witnesses["Li7oH"]["pass"]
            and all(summary[o]["pass"] and witnesses[o]["pass"] for o in OBS if o!="Li7oH"))
        tail=None
        if tail_trigger:
            tail_records=list(pool.map(_coordinate_worker,[(n,(1.28,)) for n in active]))
            gtail=_gradient(tail_records,names,active,(1.28,))
            for o in OBS:grad[o]["1.28"]=gtail[o]["1.28"]
            cross=_richardson(grad,names,.64,1.28)
            tail_summary=_summary(coarse,cross,names)
            tail_witness=_witnesses(pool,coarse,cross,names,active,central,("Li7oH",))
            tail={"reason":"REPLAY_FROZEN_PARENT_R31" if instance=="parent" else "MASS7_L1_ONLY_TAIL_FAILURE",
                  "records":tail_records,"candidate":coarse,"crosscheck":cross,"summary":tail_summary,"witnesses":tail_witness}
    _WORKER_NS=None
    comparison={"central_relative":central_ref,"central_pass":max(central_ref.values())<REPLAY_RTOL}
    if instance=="parent":
        comparison["original_R30_response_values"]=_archived_comparison(records,sources["oracle"],STEPS)
        comparison["original_R31_response_values"]=_archived_comparison(tail["records"],strict_loads(sources["r31"][TAIL_ORACLE]),(1.28,))
    else:
        comparison["original_STEP14_full_response_oracle"]="NOT_RECOVERED"
    selected={o:(tail["summary"][o]["production"] if o=="Li7oH" and tail else summary[o]["production"]) for o in OBS}
    original_gates={o:{"aggregate":summary[o]["pass"],"nonlinear_witness":witnesses[o]["pass"]} for o in OBS}
    final_gates={o:dict(g) for o,g in original_gates.items()}
    if tail:final_gates["Li7oH"]={"aggregate":tail["summary"]["Li7oH"]["pass"],"nonlinear_witness":tail["witnesses"]["Li7oH"]["pass"]}
    archived_norms={}
    if instance=="parent":
        old=sources["old_authority"]["physical_outputs"]
        keys=dict(zip(OBS,("Y_p","D_over_H","He3_over_H","mass7_over_H")))
        archived_norms={o:old[keys[o]]["conservative_log_bound"] for o in OBS}
    else:
        old=strict_loads(sources["raw"][MERGE])["summary"]
        archived_norms={o:old[o]["production"]["l1"] for o in OBS}
    norm_diffs={o:relative(selected[o]["l1"],archived_norms[o]) for o in OBS}
    comparison["archived_L1_relative"]=norm_diffs
    comparison["archived_L1_1pct_engineering_pass"]=max(norm_diffs.values())<AGGREGATE_TOL
    numerical_pass=max(convergence.values())<REPLAY_RTOL and all(all(g.values()) for g in final_gates.values())
    comparison_pass=comparison["central_pass"] and comparison["archived_L1_1pct_engineering_pass"] and (
        instance=="successor" or (comparison["original_R30_response_values"]["pass"] and comparison["original_R31_response_values"]["pass"]))
    return {"background":bg,"central_primary":primary,"central_tight":tight,"central_relative":convergence,
            "original_bridge_central_bit_equal":True,"coordinates":{"ordered":names,"active":active,"fixed":fixed},
            "steps":list(STEPS),"records":records,"gradients":grad,"richardson_production":prod,"richardson_coarse":coarse,
            "aggregate_summary":summary,"nonlinear_witnesses":witnesses,"tail_extension":tail,
            "original_gate_results":original_gates,"final_gate_results":final_gates,"selected_linearized_log_gradient_norms":selected,
            "archived_comparison":comparison,"numerical_gates_pass":numerical_pass,"archived_comparison_pass":comparison_pass,
            "status":"PASS_INTERNAL_NUMERICAL_CAMPAIGN" if numerical_pass and comparison_pass else "FAIL_INTERNAL_NUMERICAL_OR_ARCHIVED_COMPARISON_GATE",
            "uncertainty_semantics":"LOCAL_LINEAR_CORRELATION_AGNOSTIC_NORM_ONLY_NOT_CERTIFIED_NONLINEAR_BOUND",
            "cross_reaction_covariance":"UNKNOWN_NOT_ZERO","D_over_H_validation_weight":0,"physical_provider_admitted":False,
            "physical_outputs_authorized":[],"downstream_authority_inherited":False,"canonical_graph_mutated":False,
            "validation":"NOT_ESTABLISHED","full_NEVO_thermal_history_executed":False}


def _worker_entry(request, destination):
    """Fresh subprocess, never called on arbitrary caller-provided code."""
    require(source_tree_digest()==request["code_sha256"],"worker imported wrong package")
    environment=_runtime_contract()
    archive=Path(request["vc1_archive"]);root=Path(request["bg8_source_root"]);instance=request["instance"]
    child=Path(request["successor_source_root"]) if request["successor_source_root"] else None
    sources=read_sources(root,instance)
    with tempfile.TemporaryDirectory(prefix="native-eset-bg8-sources-") as temp:
        ns=_bridge(sources,Path(temp));bg=_background(ns,sources,archive,child,instance)
        campaign=_campaign(ns,sources,bg,instance)
    require(read_sources(root,instance)["raw"]==sources["raw"],"BG8 sources changed during run")
    require(source_tree_digest()==request["code_sha256"],"BG8 package changed during execution")
    campaign["environment"]=environment;campaign["source_manifest_counts"]=sources["manifest_counts"]
    campaign["scope"]=CLAIM
    write_immutable(Path(destination),canonical_json(campaign))


def replay_bg8(vc1_archive, bg8_source_root, instance, *, successor_source_root=None):
    require_capability(BACKEND,THEORY,OBSERVABLE)
    # Preflight rejects invalid inputs before spawning a numerical worker.
    read_sources(bg8_source_root,instance)
    parent.read_sources(vc1_archive)
    if instance=="successor":
        require(successor_source_root is not None,"successor BG8 authority root required")
        successor.successor_identity(vc1_archive,successor_source_root)
    else:require(successor_source_root is None,"parent BG8 forbids successor authority")
    code=source_tree_digest()
    request={"instance":instance,"vc1_archive":str(Path(vc1_archive).resolve()),
             "bg8_source_root":str(Path(bg8_source_root).resolve()),
             "successor_source_root":str(Path(successor_source_root).resolve()) if successor_source_root else None,
             "code_sha256":code}
    # Only the actual imported package directory is added to the isolated worker.
    package_parent=Path(__file__).resolve().parents[2]
    command="import sys,json; sys.path.insert(0,sys.argv[1]); from native_eset.backends.bg8_primat import _worker_entry; _worker_entry(json.loads(sys.argv[2]),sys.argv[3])"
    env=dict(os.environ);env.update({"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","NUMBA_NUM_THREADS":"1"})
    with tempfile.TemporaryDirectory(prefix="native-eset-bg8-run-") as td:
        dest=Path(td)/"campaign.json"
        proc=subprocess.run([sys.executable,"-I","-c",command,str(package_parent),json.dumps(request),str(dest)],
                            cwd=td,env=env,capture_output=True,text=True,timeout=1800)
        require(proc.returncode==0 and dest.is_file(),"BG8 isolated numerical worker failed: "+proc.stderr[-1600:])
        require(dest.stat().st_size<=MAX_CAMPAIGN_BYTES,"BG8 campaign exceeds resource budget")
        result=strict_loads(dest.read_bytes())
    require(source_tree_digest()==code and result["scope"]==CLAIM and result["physical_provider_admitted"] is False,
            "BG8 worker scope/code mismatch")
    return result


def run_spec(instance,campaign):
    bg=campaign["background"]
    return {"schema":"NATIVE_ESET_BG8_INTERNAL_RUN_SPEC_V1","backend_id":BACKEND,"theory_id":THEORY,"observable":OBSERVABLE,
            "claim_boundary":CLAIM,"instance":instance,"background_adapter_identity_sha256":bg["background_adapter_identity_sha256"],
            "recorded_candidate_identity_sha256":bg["recorded_candidate_identity_sha256"],"background_core_sha256":bg["core_sha256"],
            "background_trajectory_sha256":bg["background_trajectory_sha256"],"dense_history_sha256":bg["dense_history_sha256"],
            "background_binding":"FRESH_SOURCE_EXECUTION_NO_PRIOR_RECEIPT_INHERITANCE","vc1_archive_sha256":parent.ARCHIVE_SHA256,
            "source_sha256s":{n:PINS[n][1] for n in ((R31,R32,R6) if instance=="parent" else tuple(PINS))},
            "successor_authority_pins":{successor.BRANCHES:successor.BRANCHES_PIN[1],successor.STEP11:successor.STEP11_PIN[1]} if instance=="successor" else {},
            "inner_source_pins":{n:v[1] for n,v in INNER_PINS.items()},"primat_commit":PRIMAT_COMMIT,
            "scope":CLAIM,"rho_b_0":str(bg["rho_b_0"]),"m_chi2":str(bg["m_chi2"]),"steps":list(STEPS),
            "primary":list(PRIMARY),"tight":list(TIGHT),"aggregate_tolerance":AGGREGATE_TOL,"comparison_tolerance":REPLAY_RTOL,
            "D_over_H_validation_weight":0,"conventional_cdm_retained":True,"physical_provider_admitted":False}


def _artifacts(instance,campaign,code):
    require_sha256(code)
    spec=canonical_json(run_spec(instance,campaign));out={"run_spec.json":spec,"campaign.json":canonical_json(campaign)}
    spec_sha=parent.sha(spec)
    run_id="bg8-"+parent.semantic({"spec_sha256":spec_sha,"code_sha256":code,"environment":campaign["environment"]})
    receipt={"schema":SCHEMA,"run_id":run_id,"spec_sha256":spec_sha,"code_sha256":code,
             "environment":campaign["environment"],"output_files":{k:parent.sha(v) for k,v in out.items()},
             "campaign_status":campaign["status"],"claim_boundary":CLAIM,"physical_provider_admitted":False,
             "physical_outputs_authorized":[],"empirical_validation":"NOT_ESTABLISHED","production_scoring_authorized":False,
             "downstream_authority_inherited":False,"D_over_H_validation_weight":0}
    raw=canonical_json(receipt);return receipt,{**out,"receipt.sha256":(parent.sha(raw)+"\n").encode("ascii"),"receipt.json":raw}


def run_bg8(vc1_archive,bg8_source_root,instance,output_root,*,successor_source_root=None):
    code=source_tree_digest();campaign=replay_bg8(vc1_archive,bg8_source_root,instance,successor_source_root=successor_source_root)
    require(source_tree_digest()==code,"BG8 package changed")
    rec,files=_artifacts(instance,campaign,code);root=Path(output_root)
    require(not root.is_symlink(),"symlink output root denied")
    folder=root/rec["run_id"];folder.mkdir(parents=True,exist_ok=False)
    try:
        for name,raw in files.items():write_immutable(folder/name,raw)
    except BaseException:
        for name in files:(folder/name).unlink(missing_ok=True)
        folder.rmdir();raise
    return {"status":campaign["status"],"run_id":rec["run_id"],"output_dir":str(folder),"receipt_sha256":parent.sha(files["receipt.json"]),
            "claim_boundary":CLAIM,"physical_provider_admitted":False,"numerical_gates_pass":campaign["numerical_gates_pass"],
            "archived_comparison_pass":campaign["archived_comparison_pass"]}


def verify_bg8_receipt(vc1_archive,bg8_source_root,instance,path,*,successor_source_root=None,expected_sha256=None):
    path=Path(path);folder=path.parent
    require(path.name=="receipt.json" and folder.is_dir() and not folder.is_symlink(),"invalid BG8 receipt path")
    require({p.name for p in folder.iterdir()}==ARTIFACTS,"wrong BG8 artifact inventory")
    files={}
    for name in ARTIFACTS:
        p=resolve_regular_file(folder,name);limit=MAX_CAMPAIGN_BYTES if name=="campaign.json" else 150_000
        require(p.stat().st_size<=limit,"BG8 artifact size exceeded")
        with p.open("rb") as f:raw=f.read(limit+1)
        require(len(raw)<=limit,"BG8 artifact grew beyond limit");files[name]=raw
    digest=parent.sha(files["receipt.json"])
    require(expected_sha256 is None or require_sha256(expected_sha256)==digest,"external BG8 receipt digest mismatch")
    require(files["receipt.sha256"]==(digest+"\n").encode("ascii"),"BG8 receipt sidecar mismatch")
    rec=strict_loads(files["receipt.json"]);code=source_tree_digest()
    require(type(rec) is dict and canonical_json(rec)==files["receipt.json"] and rec.get("schema")==SCHEMA and rec.get("code_sha256")==code,
            "BG8 receipt schema/package mismatch")
    require(rec.get("claim_boundary")==CLAIM and rec.get("physical_provider_admitted") is False and rec.get("physical_outputs_authorized")==[]
            and rec.get("D_over_H_validation_weight")==0,"BG8 receipt claim firewall mismatch")
    campaign=replay_bg8(vc1_archive,bg8_source_root,instance,successor_source_root=successor_source_root)
    require(source_tree_digest()==code,"BG8 package changed during verification")
    expected,raw=_artifacts(instance,campaign,code)
    require(folder.name==expected["run_id"] and files==raw,"BG8 receipt differs from fresh execution")
    return {"status":"VERIFIED_BG8_FRESH_INTERNAL_EXECUTION_ONLY","campaign_status":campaign["status"],"receipt_sha256":digest,
            "run_id":expected["run_id"],"external_digest_matched":expected_sha256 is not None,"physical_provider_admitted":False,
            "empirical_validation":"NOT_ESTABLISHED"}
