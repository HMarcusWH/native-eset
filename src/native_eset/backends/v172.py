"""Source-locked VC1/P1R internal background backend, not a physical provider.

The original producer remains external. Only the exact frozen archive executes;
no arbitrary parameters, data fitting, successor inheritance or CDM replacement.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import platform
import sys
import tempfile
from types import MappingProxyType, ModuleType
import uuid
import zipfile

from native_eset.backends.api import BackgroundOutput
from native_eset.identity import ScientificIdentity
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import source_tree_digest, write_immutable, canonical_json
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

ARCHIVE_SHA256 = "bd012cab32cc3023196eb0f870781e8517afb31346e33c41d5201f9531993d21"
ARCHIVE_BYTES = 1491961
CANDIDATE = "50ad36b0d0cfb008dcf3bd15a4e3b1c608cb00282eb640a460f348abad2ce9ef"
CORE = "6019f753b3756127fc902a4467a97f9a7fba054579b378d29e15ba536a917c43"
FAMILY = "27a53eb5d6d6a4e17cbe16a107179f5862f6f33cb37cf1fde02c66a06efc2cce"
CLAIM = "P1R_FROZEN_INTERNAL_BACKGROUND_REGRESSION_ONLY_NOT_PHYSICAL_PROVIDER"
THEORY = "NATIVE_ESET_V172"
BACKEND = "native-v1.7.2-one-map"
OBSERVABLE = "p1r_frozen_internal_background_regression"
SOURCE = "inputs/p1r_new_core_probe.py"
CORE_FILE = "inputs/P1R_CORE_CONTRACT_v0_2.json"
AUDIT_FILE = "inputs/P1R_FORWARD_BACKGROUND_AUDIT_v0_2.json"
TABLE_FILE = "inputs/P1R_FORWARD_TRAJECTORY_v0_2.csv"
FREEZE_FILE = "NATIVE_ESET_VC1_FINITE_CANDIDATE_FREEZE_v0_1.json"
SSOT = "inputs/THEORY_STATE_SSOT_v1_7_2.json"
PAPER = "inputs/Native_ESET_4_0_v1_7_2_Reproducible_Build_and_Authority_Integration_Patch.pdf"
LOCK = "inputs/requirements-lock.txt"
PINS = MappingProxyType({
    SOURCE: (30013, "4fcb69bd02f3a7d80a152ddd68b550b2922fcd1cce0c5574f1f9c30cc2b8c055"),
    CORE_FILE: (2647, "b1c942d01ae1b334d3aa1b867092fc44758c4dd35518e9b5602949de42c5d80b"),
    AUDIT_FILE: (11947, "adc3742be20aa20edc5647621dbea5571b9df597134fbf6071f277869a026049"),
    TABLE_FILE: (1838120, "09895c019c46ff047eb8340838fb6bb010778df2a6deeb610e21f19ae0620ab7"),
    "inputs/P1R_IDENTITY_LEDGER_v0_2.json": (1058, "94d7c9bfd52c01ff85c91455dc5b616a0cd53ddad1785a07e37c9106bfea6816"),
    FREEZE_FILE: (4961, "5c3942e59bc61772c0ae1587e8a1243226bdeb4363c69b7071509db1819f54b6"),
    SSOT: (13381, "309c7e36166741d7fb0aa97d17fe834594b3da5e1afef4621c82e0de4e207e04"),
    PAPER: (554749, "9ce8b93036fb145a18666d4d54f74b90141faf1849ab33e5dbbab12e989b43d4"),
    LOCK: (27, "1668a3152e33680d94637b13421c15e68bd97cd8701f7f555c691f5bc5c0b9f3"),
})
COLUMNS = tuple("N z chi v s rPi rho_gamma rho_electron_positron p_electron_positron rho_nu_massless rho_b rho_cdm T_gamma_over_T0 gamma_heating_factor rho_e_over_rho_gamma p_e_over_rho_gamma p_e_fermi_over_rho_gamma T_gamma_over_T0_a gamma_heating_factor_N rho_e_over_rho_gamma_N b material p_material w_material Pi V D H2 H h rho_r p_r rho_m activation cL2_eq cL2_neq temperature mu tau zeta rho_chi p_chi Omega_r Omega_m Omega_material Omega_chi q w_eff".split())
NROWS = 2201
ATOL, RTOL = 1e-10, 1e-9


class P1RIntegrityError(ValueError):
    """Fail-closed source, identity or numerical contract error."""


def require(c, label):
    if not c:
        raise P1RIntegrityError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def semantic(obj):
    return sha(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode())


def read_sources(archive):
    archive = Path(archive)
    require(archive.is_file() and not archive.is_symlink(), "regular authorized VC1 archive required")
    require(archive.stat().st_size == ARCHIVE_BYTES, "VC1 archive size mismatch")
    with archive.open("rb") as f:
        raw = f.read(ARCHIVE_BYTES + 1)
    require(len(raw) == ARCHIVE_BYTES and sha(raw) == ARCHIVE_SHA256, "VC1 archive SHA mismatch")
    # The outer digest is fixed, never caller supplied; do not extract arbitrary ZIP paths.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate VC1 archive members")
        members = {}
        for name, (size, digest) in PINS.items():
            info = z.getinfo(name)
            require(info.file_size == size, "VC1 member size mismatch: " + name)
            b = z.read(info)
            require(len(b) == size and sha(b) == digest, "VC1 member SHA mismatch: " + name)
            members[name] = b
    core = strict_loads(members[CORE_FILE]); freeze = strict_loads(members[FREEZE_FILE])
    payload = freeze["identity_payload"]
    require(freeze["candidate_identity_sha256"] == CANDIDATE == semantic(payload), "VC1 candidate digest mismatch")
    require(core["core_contract_sha256"] == CORE == semantic(core["finite_instance"]), "P1R core digest mismatch")
    family = {k: v for k, v in core.items() if k not in {"family_contract_sha256", "finite_instance", "core_contract_sha256"}}
    require(core["family_contract_sha256"] == FAMILY == semantic(family), "P1R family digest mismatch")
    require(core["finite_instance"]["U_off"] == 0 and payload["provider_firewall"] == {
        "physical_outputs_authorized": [], "production_scoring_authorized": False,
        "provider_admitted": False, "validation_authorized": False}, "VC1 claim firewall changed")
    require(strict_loads(members[SSOT])["global_posture"] == payload["provider_firewall"], "v1.7.2 firewall mismatch")
    require(core["species"] == payload["species"] and "conventional_CDM" in core["species"], "retained species changed")
    audit = strict_loads(members[AUDIT_FILE])
    require(audit["core_contract_sha256"] == CORE and audit["status"] == "P1R_INTERNAL_PASS"
            and len(audit["gates"]) == 31 and all(v is True for v in audit["gates"].values()),
            "original 31-gate ledger mismatch")
    return members


def _identity(members):
    core = strict_loads(members[CORE_FILE]); p = dict(core["parameters"])
    p["m_chi2"] = core["finite_instance"]["m_chi2"]
    p["U_off"] = core["finite_instance"]["U_off"]
    return ScientificIdentity(theory_id=THEORY, equation_source_sha256=PINS[PAPER][1],
        constitutive_id=FAMILY, species_id="VC1_DECLARED_SPECIES_WITH_CONVENTIONAL_CDM",
        initial_condition_id=CORE, parameters={k: str(v) for k,v in p.items()},
        enabled_modules=("BASE", "MEM", "P1R", "CONVENTIONAL_CDM"))


def frozen_identity(source_archive):
    return _identity(read_sources(source_archive))


def _table(raw):
    reader = csv.reader(io.StringIO(raw.decode("ascii"), newline=""))
    require(tuple(next(reader, [])) == COLUMNS, "P1R trajectory schema mismatch")
    rows = []
    for r in reader:
        require(len(r) == len(COLUMNS) and len(rows) < NROWS, "P1R trajectory shape mismatch")
        values = tuple(float(v) for v in r)
        require(all(math.isfinite(v) for v in values), "nonfinite P1R trajectory")
        rows.append(values)
    require(len(rows) == NROWS, "P1R trajectory length mismatch")
    return tuple(rows)


def compare_rows(actual, oracle):
    require(len(actual) == len(oracle) == NROWS, "P1R row count mismatch")
    exact, scaled = 0, 0.0
    for a,b in zip(actual, oracle):
        require(len(a) == len(b) == len(COLUMNS), "P1R column count mismatch")
        for x,y in zip(a,b):
            require(math.isfinite(x) and math.isfinite(y), "nonfinite P1R comparison")
            e=abs(x-y)/max(ATOL, RTOL*max(abs(x),abs(y)))
            require(e <= 1, "P1R trajectory exceeds candidate comparison tolerance")
            exact += x.hex() == y.hex()
            scaled = max(scaled,e)
    return {"rows":NROWS,"columns":len(COLUMNS),"cells_compared":NROWS*len(COLUMNS),
            "binary64_hex_equal_cells":exact,"max_scaled_difference":scaled,
            "comparison_atol":ATOL,"comparison_rtol":RTOL}


def audit_algebra(rows, core):
    """Independent row algebra checks; not a continuum or independent RHS theorem."""
    p=core["parameters"]; m2=core["finite_instance"]["m_chi2"]
    maxes={k:0.0 for k in ("friedmann", "raychaudhuri", "material_work", "full_mem_transport", "thermal_continuity", "fermi_pressure_consistency", "constraint_derivative_h", "total_continuity_from_constraint") }
    entropy_correction_max = 0.0
    require(len(rows) == NROWS, "P1R audit row count mismatch")
    for i, row in enumerate(rows):
        require(len(row) == len(COLUMNS) and all(math.isfinite(x) for x in row), "invalid P1R row")
        r=dict(zip(COLUMNS,row)); n=r["N"]; chi=r["chi"]; v=r["v"]; s=r["s"]; rp=r["rPi"]
        require(abs(n-(-22+i/100))<1e-12,"P1R grid changed")
        b=math.exp(-3*n); rho=p["material_mass_0"]*math.exp(p["gamma_s"]*s)*b**(1+p["c_b2"])
        pressure=p["c_b2"]*rho; w=(1+p["c_b2"])*rho; Pi=rp*w; V=m2*chi*chi/2; D=3-v*v/2
        rr=r["rho_gamma"]+r["rho_electron_positron"]+r["rho_nu_massless"]
        pr=(r["rho_gamma"]+r["rho_nu_massless"])/3+r["p_electron_positron"]
        rm=r["rho_b"]+r["rho_cdm"]
        require(D>0 and w>0 and r["temperature"]>0 and r["tau"]>0 and r["zeta"]>=0 and 1+rp>0,"P1R domain failure")
        H2=(rr+rm+rho+V)/D; H=math.sqrt(H2)
        h=-(rm+rr+pr+H2*v*v+w+Pi)/(2*H2)
        a=1/(1+(b/(1+p["z_activation"])**3)**p["activation_power"])
        sp=-3*(1+p["c_b2"])*rp/p["gamma_s"]
        rpp=-rp/(p["tau0"]*H)-3*p["cMEM2_late"]*a+1.5*p["activation_power"]*(1-a)*rp
        wlog=p["gamma_s"]*sp-3*(1+p["c_b2"]); Tlog=p["gamma_s"]*sp-3*p["c_b2"]
        Ap=3*p["activation_power"]*(1-a); zeta=p["tau0"]*w*p["cMEM2_late"]*a
        full=(rpp*w+rp*w*wlog+Pi/(p["tau0"]*H)+3*zeta/p["tau0"]+Pi*(3-wlog-Ap-Tlog)/2)/w
        work=(rho*wlog+3*(rho+pressure+Pi))/w
        rg=r["rho_gamma"]; re=r["rho_electron_positron"]; pe=r["p_electron_positron"]
        rgp=rg*(-4+r["gamma_heating_factor_N"]/r["gamma_heating_factor"])
        rep=rgp*r["rho_e_over_rho_gamma"]+rg*r["rho_e_over_rho_gamma_N"]
        thermal=(rgp+rep+3*(rg+re+rg/3+pe))/(rg+re)
        fermi=3*rg*abs(r["p_e_over_rho_gamma"]-r["p_e_fermi_over_rho_gamma"])/(rg+re)
        # Differentiate the algebraic Friedmann constraint using the source RHS,
        # including the actually interpolated thermal derivative. Unlike the
        # original algebraic Bianchi ledger, retain its finite thermal defect.
        vp=-(3+h)*v-m2*chi/H2
        static_p=rgp+rep-4*r["rho_nu_massless"]-3*rm+rho*wlog+m2*chi*v
        H2p=(static_p+H2*v*vp)/D
        total_pressure=pr+pressure+Pi+H2*v*v/2-V
        derivative_h=H2p/(2*H2)-h
        total_continuity=(3*H2p+3*(3*H2+total_pressure))/(3*H2)
        metrics={"constraint_derivative_h":derivative_h,"total_continuity_from_constraint":total_continuity,"friedmann":(r["H2"]-H2)/H2,"raychaudhuri":r["h"]-h,
                 "material_work":work,"full_mem_transport":full,"thermal_continuity":thermal,"fermi_pressure_consistency":fermi}
        derived={"b":b,"material":rho,"p_material":pressure,"w_material":w,"Pi":Pi,"V":V,"D":D,"H2":H2,"H":H,"h":h,
                 "rho_r":rr,"p_r":pr,"rho_m":rm,"temperature":p["gamma_s"]*rho/b,"mu":w*p["cT2"],"zeta":zeta,
                 "rho_b":p["rho_b_0"]*b,"rho_cdm":p["rho_cdm_0"]*b,"rho_nu_massless":p["rho_nu_massless_0"]*math.exp(-4*n),
                 "activation":a,"tau":p["tau0"],"z":math.expm1(-n),
                 "cL2_eq":p["c_b2"]+4*p["cT2"]/3+p["cMEM2_late"]*a,
                 "cL2_neq":(p["c_b2"]+4*p["cT2"]/3+p["cMEM2_late"]*a)/(1+rp),
                 "rho_chi":H2*v*v/2+V,"p_chi":H2*v*v/2-V,
                 "Omega_r":rr/(3*H2),"Omega_m":rm/(3*H2),"Omega_material":rho/(3*H2),
                 "Omega_chi":(H2*v*v/2+V)/(3*H2),"q":-1-h,"w_eff":-1-2*h/3}
        for k,x in derived.items():
            require(math.isclose(r[k],x,rel_tol=RTOL,abs_tol=ATOL), "independent algebra mismatch: "+k)
        for k,x in metrics.items():maxes[k]=max(maxes[k],abs(x))
        require(abs(rp)<p["inverse_reynolds_max"] and abs(Pi)/pressure<0.10 and 0<=s<=4 and abs(chi)<=6,"P1R state gate failed")
        require(0 <= derived["cL2_eq"] <= 1 and 0 <= derived["cL2_neq"] <= 1 and 0 <= p["cT2"] <= 1,
                "P1R local speed screen failed")
        require(zeta > 0 and s > 0, "P1R active entropy domain failed")
        entropy_correction = p["tau0"]*Pi**2/(2*zeta*derived["temperature"]*b*s)
        require(math.isfinite(entropy_correction) and 0 <= entropy_correction < p["entropy_current_correction_max"],
                "P1R entropy-current correction gate failed")
        entropy_correction_max = max(entropy_correction_max, entropy_correction)
    for k in ("friedmann", "raychaudhuri", "material_work", "full_mem_transport"):
        require(maxes[k]<1e-12,"P1R independent residual failure: "+k)
    require(maxes["thermal_continuity"]<1e-10 and maxes["fermi_pressure_consistency"]<5e-5,"P1R thermal residual failure")
    # New diagnostic gate, not a change to the source Bianchi threshold. The
    # allowed thermal interpolation defect is part of the differentiated check.
    require(maxes["constraint_derivative_h"]<1e-10 and maxes["total_continuity_from_constraint"]<1e-10,
            "P1R differentiated constraint/continuity diagnostic failure")
    require(abs(rows[-1][COLUMNS.index("H")]-1)<1e-10,"frozen H endpoint mismatch")
    maxes["entropy_current_correction_fraction_max"] = entropy_correction_max
    return maxes


@dataclass(frozen=True)
class P1RReplay:
    rows: tuple
    comparison: dict
    independent_residuals: dict
    original_residuals: dict
    environment: dict
    source_identity: str = CANDIDATE
    claim: str = CLAIM


@contextmanager
def _original_module(members):
    require(sha(members[SOURCE]) == PINS[SOURCE][1], "unapproved executable P1R source")
    try:
        import numpy as np
        import scipy
    except ImportError as exc:
        raise P1RIntegrityError("P1R original numerical dependencies unavailable; install the p1r extra") from exc
    require(np.__version__=="2.3.5" and scipy.__version__=="1.17.0","P1R original dependency lock mismatch")
    with tempfile.TemporaryDirectory(prefix="native-eset-vc1-") as tmp:
        name="_native_eset_p1r_"+uuid.uuid4().hex; mod=ModuleType(name)
        mod.__file__=str(Path(tmp)/"p1r_new_core_probe.py");sys.modules[name]=mod
        try:
            exec(compile(members[SOURCE],mod.__file__,"exec"),mod.__dict__)
            yield mod, np, scipy
        finally:
            sys.modules.pop(name,None)


def replay_frozen(source_archive, identity):
    require_capability(BACKEND, THEORY, OBSERVABLE)
    members=read_sources(source_archive); expected=_identity(members)
    require(type(identity) is ScientificIdentity and identity==expected,"wrong frozen VC1 scientific identity")
    core=strict_loads(members[CORE_FILE])
    # Execute only the SHA-locked original producer, not a caller-selected program.
    with _original_module(members) as (mod, np, scipy):
        p=mod.Parameters();require(asdict(p)==core["parameters"],"original parameter registry mismatch")
        m2=core["finite_instance"]["m_chi2"];grid=np.linspace(p.N_i,p.N_f,NROWS)
        sol=mod.solve(m2,p,"Radau",grid)
        require(sol.success and np.array_equal(sol.t,grid),"original Radau integration failed")
        rr=mod.rows(sol,m2,p); require(all(tuple(r)==COLUMNS for r in rr),"original output schema mismatch")
        rows=tuple(tuple(float(r[k]) for k in COLUMNS) for r in rr)
        residues=[mod.residual_record(float(n),sol.y[:,i],m2,p) for i,n in enumerate(grid)]
        maxima={k:max(float(r[k]) for r in residues) for k in residues[0]}
    comparison=compare_rows(rows,_table(members[TABLE_FILE])); independent=audit_algebra(rows,core)
    require(all(math.isfinite(x) and x>=0 for x in maxima.values()),"nonfinite original residuals")
    for k,x in maxima.items():
        lim=5e-5 if k=="gamma_e_fermi_pressure_consistency_normalized" else 1e-10 if k=="gamma_e_thermal_continuity_normalized" else 1e-12
        require(x<lim,"original residual failed: "+k)
    require(read_sources(source_archive)==members,"VC1 source changed during execution")
    return P1RReplay(rows,comparison,independent,maxima,{"python":platform.python_version(),"platform":platform.platform(),
        "machine":platform.machine(),"numpy":np.__version__,"scipy":scipy.__version__})


def audit_off_controls(source_archive):
    """Fixed, separate homogeneous recovery controls; not physical candidate runs.

    Material-off removes the material equations from the physical interpretation;
    their auxiliary zero-scaled-pressure/frozen-entropy coordinates are bookkeeping.
    Never evaluate 1/w, 1/T or 1/zeta on an off branch. No H0 reroot/refit.
    """
    members = read_sources(source_archive)
    core = strict_loads(members[CORE_FILE]); m2 = core["finite_instance"]["m_chi2"]
    report = {}
    with _original_module(members) as (mod, np, _):
        p = mod.Parameters(); require(asdict(p)==core["parameters"], "original parameter registry mismatch")
        grid = np.linspace(p.N_i,p.N_f,NROWS)
        base = mod.solve(m2,p,"Radau",grid)
        require(base.success and np.array_equal(base.t,grid), "off-control baseline failed")
        cases = {
            "MEM_OFF": replace(p,cMEM2_late=0.0),
            "SHEAR_OFF": replace(p,cT2=0.0),
            "SCALAR_OFF": replace(p,chi_i=0.0,v_i=0.0),
            "MATERIAL_OFF": replace(p,material_mass_0=0.0,cMEM2_late=0.0,cT2=0.0),
            "GR_OFF": replace(p,material_mass_0=0.0,cMEM2_late=0.0,cT2=0.0,chi_i=0.0,v_i=0.0),
        }
        for name, cfg in cases.items():
            sol = mod.solve(m2,cfg,"Radau",grid)
            require(sol.success and np.array_equal(sol.t,grid) and np.all(np.isfinite(sol.y)), "off-control solve failed: "+name)
            if name in {"MEM_OFF","MATERIAL_OFF","GR_OFF"}:
                require(np.all(sol.y[3]==0) and np.all(sol.y[2]==cfg.s_i), "MEM off not invariant: "+name)
            if name in {"SCALAR_OFF","GR_OFF"}:
                require(np.all(sol.y[:2]==0), "scalar off not invariant: "+name)
            if name=="SHEAR_OFF":
                require(np.array_equal(sol.y,base.y), "homogeneous shear-off changed evolution")
            max_relative = 0.0
            for i,n in enumerate(grid):
                chi,v,s,rp = map(float,sol.y[:,i]); n=float(n)
                bg = mod.background(n,sol.y[:,i],m2,cfg)
                sp = mod.species(n,cfg)
                rr=sp["rho_gamma"]+sp["rho_electron_positron"]+sp["rho_nu_massless"]
                pr=(sp["rho_gamma"]+sp["rho_nu_massless"])/3+sp["p_electron_positron"]
                rm=sp["rho_b"]+sp["rho_cdm"]
                material=cfg.material_mass_0*math.exp(cfg.gamma_s*s)*math.exp(-3*n*(1+cfg.c_b2))
                w=(1+cfg.c_b2)*material; Pi=rp*w
                H2=(rr+rm+material+m2*chi**2/2)/(3-v*v/2)
                h=-(rm+rr+pr+H2*v*v+w+Pi)/(2*H2)
                max_relative=max(max_relative,abs(bg["H2"]-H2)/H2,abs(bg["h"]-h))
                if name in {"MEM_OFF","MATERIAL_OFF","GR_OFF"}:
                    require(bg["Pi"]==bg["zeta"]==0, "MEM stress not zero: "+name)
                if name in {"SHEAR_OFF","MATERIAL_OFF","GR_OFF"}:
                    require(bg["mu"]==0, "shear stress not zero: "+name)
                if name in {"MATERIAL_OFF","GR_OFF"}:
                    require(bg["material"]==bg["p_material"]==bg["w_material"]==0, "material source not zero")
                if name=="GR_OFF":
                    # No Lambda: U_off=0. Same frozen thermal/species policy, not fitted LCDM.
                    require(math.isclose(bg["H2"],(rr+rm)/3,rel_tol=1e-12),"GR density constraint mismatch")
            require(max_relative<1e-12,"off-control algebra discrepancy: "+name)
            report[name]={"status":"PASS","rows":NROWS,"max_constraint_or_h_residual":max_relative}
    require(read_sources(source_archive)==members,"VC1 source changed during off controls")
    return {"scope":"HOMOGENEOUS_FIXED_OFF_CONTROLS_ONLY_NOT_PHYSICAL_PROVIDER","controls":report}


class NativeV172Backend:
    """Fixed internal background interface; no physical output authorization."""
    def solve(self, identity: ScientificIdentity, *, source_archive=None) -> BackgroundOutput:
        require(source_archive is not None, "explicit exact external VC1 archive required")
        r=replay_frozen(source_archive,identity)
        return BackgroundOutput(source_identity=CANDIDATE,metadata={"claim_boundary":CLAIM,
            "theory_id":THEORY,"core_sha256":CORE,"archive_sha256":ARCHIVE_SHA256,
            "coordinate":"N=ln(a)","frame":"FIXED_REDUCED_PLANCK_MASS_EINSTEIN_FRAME",
            "unit":"H/H_star, input-anchored normalization","physical_provider_admitted":"false",
            "validation":"NOT_ESTABLISHED","full_original_acceptance_in_this_call":"NOT_RUN"},
            independent_coordinate=tuple(row[0] for row in r.rows),
            normalized_hubble=tuple(row[COLUMNS.index("H")] for row in r.rows),
            residuals=r.original_residuals,internal_only=True)

# Dedicated exact-source receipt; never route through the generic GR RunSpec.
RECEIPT_SCHEMA = "NATIVE_ESET_P1R_RECEIPT_V1"
ARTIFACTS = {"trajectory.csv", "run_spec.json", "receipt.json", "receipt.sha256"}
canonical = canonical_json


def trajectory_bytes(rows):
    stream=io.StringIO(newline=""); w=csv.writer(stream,lineterminator="\n");w.writerow(COLUMNS)
    for row in rows:w.writerow(format(x,".17g") for x in row)
    return stream.getvalue().encode("ascii")


def run_spec(identity):
    return {"schema":"NATIVE_ESET_P1R_RUN_SPEC_V1","backend_id":BACKEND,"theory_id":THEORY,"observable":OBSERVABLE,
            "candidate_identity_sha256":CANDIDATE,"core_sha256":CORE,"family_sha256":FAMILY,"archive_sha256":ARCHIVE_SHA256,
            "equation_source_sha256":PINS[PAPER][1],"source_member_sha256s":{k:v[1] for k,v in PINS.items()},
            "adapter_scientific_identity_sha256":identity.content_sha256(),"scope":CLAIM,
            "method":"original fixed-mass Radau, 2201 rows","coordinate":"N=ln(a)",
            "unit":"H/H_star, input-anchored normalization","frame":"FIXED_REDUCED_PLANCK_MASS_EINSTEIN_FRAME",
            "gauge":"HOMOGENEOUS_BACKGROUND","data_use":"REGRESSION","comparison_atol":ATOL,"comparison_rtol":RTOL}


def _receipt(replay,identity,code):
    require_sha256(code)
    spec=run_spec(identity); spec_sha=sha(canonical(spec))
    return {"schema":RECEIPT_SCHEMA,"run_id":"p1r-"+semantic({"spec_sha256":spec_sha,"code_sha256":code,"environment":replay.environment}),
            "spec_sha256":spec_sha,"code_sha256":code,"environment":replay.environment,
            "output_files":{"trajectory.csv":sha(trajectory_bytes(replay.rows)),"run_spec.json":spec_sha},
            "comparison":replay.comparison,"independent_residuals":replay.independent_residuals,"original_residuals":replay.original_residuals,
            "claim_boundary":CLAIM,"physical_provider_admitted":False,"physical_outputs_authorized":[],"empirical_validation":"NOT_ESTABLISHED",
            "production_scoring_authorized":False,"scientific_authority_promoted":False,
            "full_original_acceptance_in_this_call":"NOT_RUN","off_controls_in_this_call":"NOT_RUN"}


def run_frozen(source_archive, identity, output_root):
    code=source_tree_digest(); r=replay_frozen(source_archive,identity)
    require(source_tree_digest()==code,"package code changed during execution")
    receipt=_receipt(r,identity,code)
    root=Path(output_root); require(not root.is_symlink(),"symlink output root denied")
    folder=root/receipt["run_id"];folder.mkdir(parents=True,exist_ok=False)
    raw=canonical(receipt);digest=sha(raw)
    for name,b in (("trajectory.csv",trajectory_bytes(r.rows)),("run_spec.json",canonical(run_spec(identity))),
                   ("receipt.sha256",(digest+"\n").encode()),("receipt.json",raw)):
        write_immutable(folder/name,b)
    return {"status":CLAIM,"run_id":receipt["run_id"],"output_dir":str(folder),"receipt_sha256":digest,
            "comparison":r.comparison,"claim_boundary":CLAIM,"physical_provider_admitted":False}


def verify_p1r_receipt(source_archive, identity, path, *, expected_sha256=None):
    path=Path(path);folder=path.parent
    require(path.name=="receipt.json" and folder.is_dir() and not folder.is_symlink(),"invalid receipt path")
    require({p.name for p in folder.iterdir()}==ARTIFACTS,"wrong receipt artifact inventory")
    def read(name,limit):
        p=resolve_regular_file(folder,name);require(p.stat().st_size<=limit,"invalid artifact: "+name)
        with p.open("rb") as f:b=f.read(limit+1)
        require(len(b)<=limit,"artifact exceeds resource budget: "+name);return b
    raw=read("receipt.json",150_000);digest=sha(raw)
    require(expected_sha256 is None or require_sha256(expected_sha256)==digest,"external receipt digest mismatch")
    require(read("receipt.sha256",65)==(digest+"\n").encode(),"receipt sidecar mismatch")
    record=strict_loads(raw);code=source_tree_digest()
    require(type(record) is dict and canonical(record)==raw and record.get("schema")==RECEIPT_SCHEMA,"invalid P1R receipt schema")
    require(record.get("code_sha256")==code,"verify with exact recorded package code")
    require(read("run_spec.json",64_000)==canonical(run_spec(identity)),"fixed RunSpec mismatch")
    table=read("trajectory.csv",3_000_000);_table(table)
    # Fresh actual execution. A modified receipt with recomputed hashes cannot
    # change the model, claim firewall or trajectory. Environment drift fails.
    replay=replay_frozen(source_archive,identity);expected=_receipt(replay,identity,code)
    require(source_tree_digest()==code,"package code changed during verification")
    require(folder.name==expected["run_id"] and raw==canonical(expected),"receipt identity/claim or execution mismatch")
    require(table==trajectory_bytes(replay.rows),"trajectory differs from fresh replay")
    return {"status":"VERIFIED_P1R_FRESH_REPLAY_ONLY","receipt_sha256":digest,"run_id":expected["run_id"],
            "comparison":replay.comparison,"external_digest_matched":expected_sha256 is not None,
            "physical_provider_admitted":False,"empirical_validation":"NOT_ESTABLISHED",
            "note":"Not a signature, independent-team reproduction or physical provider admission."}
