"""Fixed-identity native P1R background geometry diagnostics; no provider promotion."""
from __future__ import annotations

import csv
from dataclasses import asdict, replace
import io
import math
from pathlib import Path
import platform
from types import MappingProxyType

from native_eset.backends import class_reference as gr, round16_background as archive
from native_eset.backends import v172 as parent, v172_successor as successor
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-p1r-fresh-background-diagnostic"
THEORY = parent.THEORY
OBSERVABLE = "p1r_fresh_background_geometry_diagnostic"
SCOPE = "FRESH_FIXED_NATIVE_BACKGROUND_DIAGNOSTIC_ONLY_NOT_PHYSICAL_PROVIDER"
SCHEMA = "NATIVE_ESET_FRESH_BACKGROUND_DIAGNOSTIC_RECEIPT_V1"
SPEC_SCHEMA = "NATIVE_ESET_FRESH_BACKGROUND_DIAGNOSTIC_SPEC_V1"
GRID = tuple(i*.01 for i in range(301))
COLS = ("E", "H_km_s_Mpc", "D_A_Mpc", "D_L_Mpc")
C_KM_S = 299792.458
# Engineering screens frozen before execution, not observational tolerances or rigorous error bounds.
TOL = 1e-7
QUAD_TOL = 1e-8
CONTROL_CODE = "4c70168741789a20915852a2752967cbbf8c272351f40c7bf24ca1d10476d2e5"
# Exact archived PR77 main runs, not a new local CLASS solve.
CONTROLS = MappingProxyType({
    "parent": ("parent-density", 16335542, "e3950618ad160daea1a3b241ccbe246c655eb1a7f692d31a9aec08af7bcb01ab",
               "0873aac6895b84482127849299cf88d591b804a9207457d6e503b3d7991374af",
               "class-ref-3eb448e124b56921a65118369df0a6d6a95b4f4961b867503479c5cd472beac8"),
    "successor": ("successor-density", 16363851, "45371c476c230388930ee75123825b99e92451f6691a807e6e9bb5fe75d8229e",
                  "a41bb81231f9f6d58939f4a489bc313179453f3ffde28faab77a05d72365b73b",
                  "class-ref-d39126fc98d0c551ccbf8f41a564f195c5d0f73f32e8d0b4ec305a1920e0e84c"),
})
# Symmetric 8-node Gauss-Legendre on [-1,1].
GL8 = ((.1834346424956498, .3626837833783620), (.5255324099163290, .3137066458778873),
       (.7966664774136267, .2223810344533745), (.9602898564975363, .1012285362903763))
ARTIFACTS = frozenset({"background_DIAGNOSTIC.csv", "comparison_DIAGNOSTIC.csv", "run_spec.json", "audit.json", "receipt.json", "receipt.sha256"})


class FreshBackgroundError(ValueError):
    """Fixed-source geometry diagnostic gate failure."""


def require(condition, label):
    if not condition:
        raise FreshBackgroundError(label)


def _scaled(a, b):
    return abs(a-b)/max(1., abs(a), abs(b))


def _compare(a, b):
    require(len(a)==len(b)==len(GRID), "geometry comparison grid mismatch")
    require(all(len(x)==len(y)==4 and all(math.isfinite(v) for v in x+y) for x,y in zip(a,b)), "geometry comparison value domain")
    return {k:{"max_abs":max(abs(x[j]-y[j]) for x,y in zip(a,b)),
               "max_scaled":max(_scaled(x[j],y[j]) for x,y in zip(a,b))} for j,k in enumerate(COLS)}


def _positive(fn, z):
    e=float(fn(z))
    require(math.isfinite(e) and e>0, "nonpositive/nonfinite native E")
    return e


def geometry(fn, hstar):
    """Flat homogeneous null-ray diagnostic on z=0..3, two quadratures, no ruler."""
    require(math.isfinite(hstar) and hstar>0, "invalid Hstar unit anchor")
    inv=lambda z: 1/_positive(fn,z)
    gauss, simpson = [], []
    result=[]; max_q=0.
    for i,z in enumerate(GRID):
        if i:
            a,b=GRID[i-1],z; mid=(a+b)/2; half=(b-a)/2
            gauss.append(half*math.fsum(w*(inv(mid-half*x)+inv(mid+half*x)) for x,w in GL8))
            h=(b-a)/8
            simpson.append(h/3*math.fsum((1 if j in (0,8) else 4 if j%2 else 2)*inv(a+j*h) for j in range(9)))
        d=C_KM_S/hstar*math.fsum(gauss)
        ds=C_KM_S/hstar*math.fsum(simpson)
        e=_positive(fn,z); row=(e,e*hstar,d/(1+z),d*(1+z))
        require(all(math.isfinite(v) for v in row), "nonfinite background geometry")
        max_q=max(max_q,_scaled(d,ds));result.append(row)
    require(max_q<=QUAD_TOL, "independent geometry quadrature mismatch")
    return tuple(result),max_q


def _sources(source_archive, instance, successor_root):
    require(instance in CONTROLS, "unknown fixed native background instance")
    members=parent.read_sources(source_archive)
    if instance=="parent":
        require(successor_root is None, "parent forbids successor authority inputs")
        core=strict_loads(members[parent.CORE_FILE]); identity=parent._identity(members); source={"candidate_identity_sha256":parent.CANDIDATE}
    else:
        require(successor_root is not None, "successor requires exact source authority")
        authority=successor.read_authority(successor_root);core=successor.derive_core(members);identity=successor._identity(core)
        source={"recorded_candidate_identity_sha256":successor.RECORDED_IDENTITY,"recorded_payload_recovered":False,
                "graph_partition_sha256":authority["partition_sha256"],"step11_sha256":authority["step11_sha256"]}
    metadata={"instance":instance,"adapter_identity_sha256":identity.content_sha256(),"core_sha256":core["core_contract_sha256"],
              "family_sha256":core["family_contract_sha256"],"source_archive_sha256":parent.ARCHIVE_SHA256,
              "source_equation_sha256":parent.PINS[parent.PAPER][1],"source_producer_sha256":parent.PINS[parent.SOURCE][1],**source}
    return members,core,metadata


def _native(source_archive,instance,successor_root):
    members,core,identity=_sources(source_archive,instance,successor_root)
    with parent._original_module(members) as (mod,np,scipy):
        from scipy.integrate import solve_ivp
        p=mod.Parameters() if instance=="parent" else replace(mod.Parameters(),rho_b_0=successor.RHO_B)
        require(asdict(p)==core["parameters"],"fixed source parameter mismatch")
        m2=core["finite_instance"]["m_chi2"]
        grid=np.linspace(p.N_i,p.N_f,parent.NROWS)
        primary=mod.solve(m2,p,"Radau",grid)
        require(primary.success and np.array_equal(primary.t,grid) and np.all(np.isfinite(primary.y)),"original Radau integration failed")
        original=tuple(tuple(float(r[k]) for k in parent.COLUMNS) for r in mod.rows(primary,m2,p))
        algebra=parent.audit_algebra(original,core)
        oracle=parent.compare_rows(original,parent._table(members[parent.TABLE_FILE])) if instance=="parent" else {"status":"NOT_RUN_ORIGINAL_STEP11_ORACLE_UNRECOVERED"}
        original_residuals=[mod.residual_record(float(n),primary.y[:,i],m2,p) for i,n in enumerate(grid)]
        maxima={k:max(float(r[k]) for r in original_residuals) for k in original_residuals[0]}
        for k,x in maxima.items():
            limit=5e-5 if k=="gamma_e_fermi_pressure_consistency_normalized" else 1e-10 if k=="gamma_e_thermal_continuity_normalized" else 1e-12
            require(math.isfinite(x) and 0<=x<limit,"native original residual gate: "+k)
        hstar=float(mod.physical_unit_anchor(p)["Hstar_km_s_Mpc_if_reduced_planck_anchor_is_adopted"])
        require(math.isclose(hstar,70.3367952334475,rel_tol=0.,abs_tol=1e-12),"source Hstar anchor drift")
        outputs={}; audits={}; quadrature={}; grid_convergence={}
        for label,method,rtol,atol,step in (("primary","Radau",2e-10,2e-12,.02),("refined","Radau",2e-11,2e-13,.01),("cross_solver","DOP853",2e-11,2e-13,.01)):
            sol=solve_ivp(lambda n,y:mod.rhs(n,y,m2,p),(p.N_i,p.N_f),np.array([p.chi_i,p.v_i,p.s_i,p.rPi_i]),
                          method=method,t_eval=grid,dense_output=True,rtol=rtol,atol=atol,max_step=step)
            require(sol.success and sol.sol is not None and np.array_equal(sol.t,grid) and np.all(np.isfinite(sol.y)),"native dense integration failed: "+label)
            rows=tuple(tuple(float(r[k]) for k in parent.COLUMNS) for r in mod.rows(sol,m2,p))
            audits[label]=parent.audit_algebra(rows,core)
            hidx=parent.COLUMNS.index("H")
            grid_convergence[label]={"H_max_scaled":max(_scaled(a[hidx],b[hidx]) for a,b in zip(rows,original)),
                "state_max_scaled":max(_scaled(float(a),float(b)) for a,b in zip(sol.y.ravel(),primary.y.ravel()))}
            require(max(grid_convergence[label].values())<=TOL,"native full-grid convergence failure: "+label)
            def E(z):
                n=-math.log1p(z)
                require(p.N_i<=n<=p.N_f,"native evaluation outside source domain")
                return mod.background(n,sol.sol(n),m2,p)["H"]
            outputs[label],quadrature[label]=geometry(E,hstar)
        comparisons={k:_compare(outputs["primary"],outputs[k]) for k in ("refined","cross_solver")}
        require(all(v["max_scaled"]<=TOL for d in comparisons.values() for v in d.values()),"native geometry convergence gate failed")
        env={"python":platform.python_version(),"system":platform.system(),"machine":platform.machine(),"numpy":np.__version__,"scipy":scipy.__version__}
    require(_sources(source_archive,instance,successor_root)==(members,core,identity),"native source identity changed during execution")
    return outputs["primary"],identity,{"source_primary_original_rows":parent.NROWS,"original_oracle_comparison":oracle,
        "original_residuals":maxima,"independent_row_algebra":algebra,"dense_algebra_audits":audits,"full_grid_convergence":grid_convergence,
        "distance_quadrature_max_scaled":quadrature,"geometry_convergence":comparisons,"Hstar_km_s_Mpc":hstar,
        "H0_role":"INPUT_ANCHORED_NOT_PREDICTED","convergence_scope":"FINITE_ENGINEERING_SCREENS_SHARED_SOURCE_RHS_AND_THERMAL_HISTORY",
        "full_original_31_gate_campaign_in_this_call":"NOT_RUN_FIXED_MASS_BACKGROUND_AND_GEOMETRY_ONLY"},env


def _control(path,instance):
    require(instance in CONTROLS,"unknown reference instance")
    preset,size,sha,receipt_sha,run_id=CONTROLS[instance]; prefix="outputs/"+run_id+"/"
    raw=archive._archive(path,size,sha,{prefix+n for n in gr.ARTIFACTS}|{"result.json","verified.json"},32_000_000,80_000_000)
    files={n[len(prefix):]:b for n,b in raw.items() if n.startswith(prefix)}
    rec=strict_loads(files["receipt.json"]);spec=strict_loads(files["run_spec.json"]);audit=strict_loads(files["audit.json"])
    result=strict_loads(raw["result.json"]);verified=strict_loads(raw["verified.json"])
    require(digest_bytes(files["receipt.json"])==receipt_sha and files["receipt.sha256"]==(receipt_sha+"\n").encode("ascii") and rec["code_sha256"]==CONTROL_CODE and rec["schema"]==gr.SCHEMA and spec["schema"]==gr.SPEC_SCHEMA and rec["run_id"]==run_id,"reference receipt identity mismatch")
    require(rec["spec_sha256"]==digest_bytes(files["run_spec.json"]) and rec["output_files"]=={n:digest_bytes(b) for n,b in files.items() if n not in ("receipt.json","receipt.sha256")},"reference output hashes mismatch")
    for record in (rec,spec,audit,result,verified):
        gr._check_reference_metadata(record,preset)
        require(record["physical_provider_admitted"] is False,"reference scope violation")
    require(rec["campaign_status"]=="PASS_EXTERNAL_CLASS_GR_REFERENCE" and rec["physical_outputs_authorized"]==[] and rec["production_scoring_authorized"] is False and verified["status"]=="VERIFIED_FRESH_EXTERNAL_CLASS_REFERENCE_ONLY" and verified["external_digest_matched"] is True and result["receipt_sha256"]==verified["receipt_sha256"]==receipt_sha,"reference verification mismatch")
    values={}
    for label in ("primary","refined"):
        a=gr._audit_outputs(files,label,preset)
        require(a==audit[label] and all(a["gates"].values()),"reference archived numerical audit mismatch")
        b=gr._table(files[label+"_background.dat"],("z","H [1/Mpc]","ang.diam.dist.","lum. dist."))
        z=b["z"][::-1];hh=tuple(x*gr.C/1000 for x in b["H [1/Mpc]"][::-1]);require(z[0]==0 and z[-1]>=3 and hh[0]>0,"reference grid coverage")
        cols=(tuple(x/hh[0] for x in hh),hh,b["ang.diam.dist."][::-1],b["lum. dist."][::-1])
        values[label]=tuple(tuple(gr._interpolate(z,col,q) for col in cols) for q in GRID)
    require(gr._precision(files)==audit["precision_differences"] and audit["precision_gate"] is True,"reference precision audit mismatch")
    return values["primary"],{"archive_sha256":sha,"receipt_sha256":receipt_sha,"code_sha256":CONTROL_CODE,"model":gr.reference_metadata(preset),"recomputed_numeric_gates":15,"primary_refined":_compare(values["primary"],values["refined"]),"fresh_CLASS_execution":"NOT_RUN_ARCHIVED_EXACT_MAIN"}


def _round16_forensic(source_archive, oldvals, hstar):
    """Posthoc numerical reconstruction, not recovered producer or authority equivalence."""
    import numpy as np
    from scipy.integrate import cumulative_trapezoid
    source=parent._table(parent.read_sources(source_archive)[parent.TABLE_FILE])
    zidx,hidx=parent.COLUMNS.index("z"),parent.COLUMNS.index("H")
    z=np.array([r[zidx] for r in reversed(source)]);e=np.array([r[hidx] for r in reversed(source)])
    require(z[0]==0 and z[-1]>GRID[-1] and np.all(np.diff(z)>0),"frozen parent forensic grid coverage")
    mask=z<=GRID[-1]; kept=z[mask]; require(len(kept)>1 and kept[-1]<GRID[-1],"unexpected forensic source boundary")
    target=np.array(GRID)
    reconstructed=np.interp(target,kept,e[mask])
    full=np.interp(target,z,e)
    h=hstar*reconstructed
    dm=cumulative_trapezoid(C_KM_S/h,x=target,initial=0.)
    recon=tuple(tuple(map(float,row)) for row in zip(reconstructed,h,dm/(1+target),dm*(1+target)))
    metrics=_compare(recon,oldvals)
    return {"scope":"POSTHOC_NUMERICAL_PROVENANCE_DIAGNOSTIC_NOT_ORIGINAL_PRODUCER_RECOVERY_OR_ADMISSION",
            "algorithm":"ascending frozen VC1 z,H; mask z<=3 before numpy.interp (right endpoint constant); H=Hstar*E; cumulative trapezoid of c/H",
            "last_retained_z":float(kept[-1]),"first_excluded_z":float(z[~mask][0]),
            "endpoint_clamped_redshifts":[float(q) for q in target[target>kept[-1]]],
            "reconstructed_vs_archived":metrics,
            "binary64_equal_counts":{k:sum(x[j].hex()==y[j].hex() for x,y in zip(recon,oldvals)) for j,k in enumerate(COLS)},
            "untruncated_linear_E_vs_archived_max_abs":float(np.max(np.abs(full-np.array([r[0] for r in oldvals])))),
            "original_producer_recovered":False,"finite_identity_equivalence_proved":False,
            "historical_tables_modified":False,"authority_transferred":False}


def _csv(header, rows):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\n");w.writerow(header)
    for row in rows:w.writerow(format(x,".17g") for x in row)
    return s.getvalue().encode("ascii")


def _generate(source_archive,instance,successor_root,provider_archive,checkpoint,class_archive):
    require_capability(BACKEND,THEORY,OBSERVABLE);code=source_tree_digest()
    # Fail before costly solving if reference or prior admitted archive is absent or forged.
    old=archive._read_provider(provider_archive,checkpoint);tables,_=archive._audit_tables(old)
    oldvals=tuple(tuple(r[1] for r in rows) for rows in zip(*(tables[k] for k in tuple(archive.PRODUCTS)[:4])))
    control,control_meta=_control(class_archive,instance)
    native,identity,audit,env=_native(source_archive,instance,successor_root)
    metadata={"backend_id":BACKEND,"theory_id":THEORY,"model_id":"p1r:"+identity["adapter_identity_sha256"],"observable":OBSERVABLE,"scope":SCOPE,
              "identity":identity,"frame":"NATIVE_V172_EINSTEIN_FIXED_MP","gauge":"NOT_APPLICABLE_BACKGROUND","coordinate":"redshift",
              "units":dict(zip(COLS,("1","km/s/Mpc","Mpc","Mpc"))),"data_use":"MODEL_TO_MODEL_DIAGNOSTIC_NO_DATA_NO_FIT",
              "normalization":"E=H/Hstar; source photon and reduced-Planck anchor, not predicted H0","geometry_assumption":"flat homogeneous FLRW null-ray distances",
              "physical_provider_admitted":False,"physical_outputs_authorized":[],"production_scoring_authorized":False,"empirical_validation":"NOT_ESTABLISHED",
              "D_over_H_validation_weight":0,"native_r_d_authorized":False,"AP_diagnostic_authorized":False,"scientific_authority_promoted":False}
    spec={"schema":SPEC_SCHEMA,**metadata,"provider_archive_sha256":archive.ARCHIVE_SHA256,"provider_checkpoint_sha256":archive.CHECKPOINT_SHA256,"class_control":control_meta,
          "redshift_grid":"i*0.01, i=0..300","engineering_tolerances":{"solver_and_geometry_scaled":TOL,"quadrature_scaled":QUAD_TOL},
          "solver_policy":"fixed mass; original Radau, refined Radau, independent DOP853; shared exact source RHS; no reroot"}
    comparison={"Round16_archive_identity":archive.MODEL,"Round16_finite_identity_equivalence":"NOT_PROVED_NO_TRANSFER_OF_ADMISSION",
                "Round16_archive_numeric_comparison":_compare(native,oldvals),"CLASS_fixed_reference_comparison":_compare(native,control),
                "CLASS_density_match":"baryon preset only; no exact SI density/species/frame equivalence asserted"}
    forensic=_round16_forensic(source_archive,oldvals,audit["Hstar_km_s_Mpc"])
    audit={**metadata,"numerical":audit,"comparison":comparison,"round16_posthoc_forensic":forensic,"class_reference":control_meta,"original_round16_authority_reused":False}
    out={"run_spec.json":canonical_json(spec),"audit.json":canonical_json(audit),
         "background_DIAGNOSTIC.csv":_csv(("z",*COLS),((z,*row) for z,row in zip(GRID,native))),
         "comparison_DIAGNOSTIC.csv":_csv(("z",*["native_"+k for k in COLS],*["Round16_"+k for k in COLS],*["CLASS_"+k for k in COLS]),((z,*n,*a,*c) for z,n,a,c in zip(GRID,native,oldvals,control)))}
    require(source_tree_digest()==code,"package changed during geometry audit")
    spec_sha=digest_bytes(out["run_spec.json"]);run_id="fresh-p1r-background-"+digest_bytes(canonical_json({"spec_sha256":spec_sha,"code_sha256":code,"environment":env}))
    rec={"schema":SCHEMA,"run_id":run_id,"code_sha256":code,"spec_sha256":spec_sha,"environment":env,**metadata,"output_files":{n:digest_bytes(b) for n,b in out.items()},"status":"PASS_FRESH_FIXED_NATIVE_GEOMETRY_DIAGNOSTIC_ONLY"}
    raw=canonical_json(rec);return rec,{**out,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}


def run_fresh(source_archive,instance,successor_root,provider_archive,checkpoint,class_archive,output_root):
    root=Path(output_root)
    require(not root.is_symlink() and (successor_root is None or not root.resolve().is_relative_to(Path(successor_root).resolve())),"unsafe diagnostic output root")
    rec,files=_generate(source_archive,instance,successor_root,provider_archive,checkpoint,class_archive)
    folder=root/rec["run_id"];folder.mkdir(parents=True,exist_ok=False)
    try:
        for n,b in files.items():write_immutable(folder/n,b)
    except BaseException:
        for n in files:(folder/n).unlink(missing_ok=True)
        folder.rmdir();raise
    return {"status":rec["status"],"run_id":rec["run_id"],"output_dir":str(folder),"receipt_sha256":digest_bytes(files["receipt.json"]),"scope":SCOPE,"physical_provider_admitted":False}


def verify_fresh(source_archive,instance,successor_root,provider_archive,checkpoint,class_archive,receipt_path,*,expected_sha256):
    p=Path(receipt_path);require(p.name=="receipt.json" and p.parent.is_dir() and not p.parent.is_symlink(),"invalid fresh diagnostic receipt location")
    require({q.name for q in p.parent.iterdir()}==ARTIFACTS,"fresh diagnostic receipt inventory mismatch")
    actual={n:archive._read(resolve_regular_file(p.parent,n),500_000) for n in ARTIFACTS}
    require(require_sha256(expected_sha256)==digest_bytes(actual["receipt.json"]),"external fresh diagnostic receipt digest mismatch")
    rec=strict_loads(actual["receipt.json"])
    require(rec["schema"]==SCHEMA and rec["scope"]==SCOPE and rec["physical_provider_admitted"] is False and rec["physical_outputs_authorized"]==[] and rec["code_sha256"]==source_tree_digest(),"fresh diagnostic receipt claim/package mismatch")
    expected,files=_generate(source_archive,instance,successor_root,provider_archive,checkpoint,class_archive)
    require(p.parent.name==expected["run_id"] and actual==files,"fresh diagnostic receipt differs from replay")
    return {"status":"VERIFIED_FRESH_NATIVE_GEOMETRY_DIAGNOSTIC_ONLY","receipt_sha256":expected_sha256,"external_digest_matched":True,"scope":SCOPE,"physical_provider_admitted":False}
