"""Round 16 correction candidate, not an admitted producer or a historical replay."""
from __future__ import annotations

from dataclasses import asdict, replace
import math
from pathlib import Path
from types import MappingProxyType

from native_eset.backends import background_fresh as fresh, round16_background as archive
from native_eset.backends import v172 as parent, v172_successor as successor
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-p1r-background-correction-candidate"
THEORY = parent.THEORY
OBSERVABLE = "p1r_background_correction_candidate"
SCOPE = "REPLACEMENT_BACKGROUND_CANDIDATE_ONLY_NO_PHYSICAL_OUTPUT_ADMISSION"
SCHEMA = "NATIVE_ESET_BACKGROUND_CORRECTION_CANDIDATE_RECEIPT_V2"
SPEC_SCHEMA = "NATIVE_ESET_BACKGROUND_CORRECTION_CANDIDATE_SPEC_V2"
DENSE = "dense_background_CANDIDATE.csv"
MINIMAL = "minimal_endpoint_repair_CANDIDATE.csv"
GR_OFF = "GR_off_EXTERNAL_REFERENCE_CONTROL_ONLY.csv"
MEM_NULL = "MEM_null_CANDIDATE_AUDIT.csv"
COMMON = frozenset({DENSE, GR_OFF, MEM_NULL, "comparison_DIAGNOSTIC.csv", "run_spec.json", "audit.json", "receipt.json", "receipt.sha256"})
GATES = (
    "AUTHORITY_IDENTITY_EXACT", "UNITS_NORMALIZATION_COMPLETE", "SPECIES_REGISTRY_COMPLETE",
    "BACKGROUND_EQUATIONS_TRACEABLE", "PARAMETER_PROVENANCE_COMPLETE", "GR_OFF_STATE_RECOVERY",
    "MEM_NULL_TOGGLE_RECOVERY", "BIANCHI_CONSERVATION_RESIDUAL_PASS", "NUMERICAL_CONVERGENCE_PASS",
    "REPRODUCTION_PASS", "DATA_USE_FIREWALL_PASS", "OUTPUT_SCHEMA_PREAUTHORIZED",
    "NO_UNAUTHORIZED_OUTPUTS", "INDEPENDENT_REPLAY_PASS",
)
TOLERANCES = MappingProxyType({"E_H_over_H0_max_abs": 1e-12, "distance_duality_max_abs_Mpc": 1e-9, "origin_abs": 1e-12})


class BackgroundCorrectionError(ValueError):
    """Correction candidate source, numerical, or receipt failure."""


def require(condition, label):
    if not condition:
        raise BackgroundCorrectionError(label)


def artifacts(instance):
    require(instance in ("parent", "successor"), "unknown fixed candidate instance")
    return COMMON | ({MINIMAL} if instance == "parent" else set())


def control_product_metadata(identity):
    """Artifact-specific role and identity; no GR control inherits candidate scope."""
    source_id = require_sha256(identity["adapter_identity_sha256"])
    instance = identity["instance"]
    require(instance in ("parent", "successor"), "unknown control source instance")
    common = {"source_native_instance": instance, "source_native_adapter_sha256": source_id,
              "frame": "NATIVE_V172_EINSTEIN_FIXED_MP", "gauge": "NOT_APPLICABLE_BACKGROUND",
              "coordinate": "N=ln(a), redshift", "physical_provider_admitted": False,
              "physical_outputs_authorized": [], "production_scoring_authorized": False,
              "data_use": "INTERNAL_HOMOGENEOUS_RECOVERY_NO_DATA_NO_FIT"}
    return {
        GR_OFF: {**common, "model_id": "control:p1r:homogeneous-full-off:"+source_id,
                 "scope": "EXTERNAL_REFERENCE_CONTROL_ONLY", "role": "FIXED_SOURCE_HOMOGENEOUS_GR_OFF_RECOVERY_NOT_CLASS",
                 "units": {"N": "1", "z": "1", "H_GR_full_off_internal": "H/Hstar"},
                 "overrides": {"material_mass_0": 0., "cMEM2_late": 0., "cT2": 0., "chi_i": 0., "v_i": 0.},
                 "normalization": "source-native H/Hstar; no H0 reroot; not matched LambdaCDM"},
        MEM_NULL: {**common, "model_id": "control:p1r:homogeneous-mem-null:"+source_id,
                   "scope": "INTERNAL_MEM_NULL_RECOVERY_AUDIT_ONLY", "role": "FIXED_SOURCE_NATIVE_MEM_NULL_RECOVERY",
                   "units": {"N": "1", "z": "1", "rPi_MEM_null": "1", "Pi_MEM_null": "Hstar^2 MP^2"},
                   "overrides": {"cMEM2_late": 0.}}
    }


def consistency(rows):
    """The frozen Round 16 numerical table consistency thresholds; no authority."""
    require(len(rows) == len(fresh.GRID), "candidate output grid size")
    require(all(len(r) == 4 and all(math.isfinite(x) for x in r) and r[0] > 0 and r[1] > 0
                and r[2] >= 0 and r[3] >= 0 for r in rows), "candidate output domain")
    h0 = rows[0][1]
    result = {"E_H_over_H0_max_abs": max(abs(r[0]-r[1]/h0) for r in rows),
              "distance_duality_max_abs_Mpc": max(abs(r[3]-(1+z)**2*r[2]) for z,r in zip(fresh.GRID,rows)),
              "origin_abs": max(abs(rows[0][0]-1), abs(rows[0][2]), abs(rows[0][3]))}
    require(all(result[k] <= v for k,v in TOLERANCES.items()), "original table consistency tolerance failed")
    require(all(a[3] < b[3] for a,b in zip(rows,rows[1:])), "nonincreasing luminosity distance")
    return result


def minimal_geometry(z, e, old, hstar):
    """Parent-only minimal repair. Retain unaffected archived E/H values exactly.

    Reconstruct the historical clipped interpolation first. Then bracket every
    requested node in the full source grid and replace only the clipped rows.
    Distances deliberately retain the legacy cumulative trapezoid rule; this is
    an isolation experiment, not the converged dense replacement.
    """
    import numpy as np
    from scipy.integrate import cumulative_trapezoid

    z,e = np.asarray(z,dtype=float),np.asarray(e,dtype=float)
    q = np.array(fresh.GRID)
    require(z.ndim == e.ndim == 1 and len(z) == len(e) and len(z) >= 3,
            "source geometry shape")
    require(np.all(np.isfinite(z)) and np.all(np.isfinite(e)) and np.all(e > 0)
            and np.all(np.diff(z) > 0), "invalid source geometry grid")
    require(z[0] == 0 and z[-1] > q[-1] and math.isfinite(hstar) and hstar > 0,
            "full source grid must strictly bracket requested upper endpoint")
    consistency(old)
    keep = z <= q[-1]
    last = float(z[keep][-1])
    require(len(z[keep]) >= 2 and last < q[-1], "historical clipping hypothesis not applicable")
    clipped = np.interp(q,z[keep],e[keep]); clipped_h = clipped*hstar
    require(max(abs(float(v)-r[0]) for v,r in zip(clipped,old)) <= 1e-12
            and all(float(v).hex() == r[1].hex() for v,r in zip(clipped_h,old)),
            "historical clipped E/H reconstruction failed")
    old_dm = cumulative_trapezoid(fresh.C_KM_S/clipped_h,x=q,initial=0.)
    require(max(abs(float(d/(1+x))-r[2]) for d,x,r in zip(old_dm,q,old)) <= 1e-9
            and max(abs(float(d*(1+x))-r[3]) for d,x,r in zip(old_dm,q,old)) <= 1e-9,
            "historical distance reconstruction failed")
    full = np.interp(q,z,e)
    changed = tuple(float(x) for x in q[q>last]); unchanged = tuple(float(x) for x in q[q<=last])
    eh = tuple((r[0],r[1]) if x<=last else (float(v),float(v*hstar)) for x,v,r in zip(q,full,old))
    require(all(r[0].hex()==s[0].hex() and r[1].hex()==s[1].hex()
                for x,r,s in zip(q,eh,old) if x<=last), "unaffected E/H values changed")
    require(all(a[1] < b[1] for a,b in zip(eh[-len(changed)-1:],eh[-len(changed):])),
            "corrected high-z tail is not increasing")
    h = np.array([r[1] for r in eh]); dm = cumulative_trapezoid(fresh.C_KM_S/h,x=q,initial=0.)
    rows = tuple((a,b,float(d/(1+x)),float(d*(1+x))) for (a,b),d,x in zip(eh,dm,q))
    # Independent integral of 1/H for a piecewise-linear H on this *output*
    # grid. Its discrepancy diagnoses the legacy trapezoid approximation;
    # it is not asserted to bound the continuous native solution.
    terms=[]; quad=0.0
    for i in range(1,len(q)):
        h1,h2=map(float,h[i-1:i+1]); dz=float(q[i]-q[i-1]); dh=h2-h1
        terms.append(fresh.C_KM_S*dz/h1 if dh==0 else fresh.C_KM_S*dz*math.log1p(dh/h1)/dh)
        quad=max(quad,abs(float(dm[i])-math.fsum(terms)))
    return rows, {"route":"FULL_SOURCE_LINEAR_INTERPOLATION_THEN_RESTRICT_OUTPUT_GRID_LEGACY_TRAPEZOID",
                  "last_historical_node":last,"first_excluded_node":float(z[~keep][0]),
                  "affected_redshifts":list(changed),"unchanged_E_H_rows":len(unchanged),
                  "historical_H_binary64_equal_count":len(old),"source_grid_coverage_pass":True,
                  "output_consistency":consistency(rows),
                  "legacy_trapezoid_vs_piecewise_linear_H_integral_max_abs_Mpc":quad,
                  "dense_solver_convergence_claim":False}


def _controls(source_archive,instance,successor_root):
    """Fresh fixed off branches, with existing full five-control algebra audit."""
    members,core,identity = fresh._sources(source_archive,instance,successor_root)
    m2 = core["finite_instance"]["m_chi2"]
    with parent._original_module(members) as (mod,np,_):
        p=mod.Parameters() if instance=="parent" else replace(mod.Parameters(),rho_b_0=successor.RHO_B)
        require(asdict(p)==core["parameters"],"off-state parameter binding")
        grid=np.linspace(p.N_i,p.N_f,parent.NROWS)
        if instance=="parent":
            gates=parent.audit_off_controls(source_archive)["controls"]
        else:
            base=successor._solve(mod,np,p,grid,m2)
            gates=successor._off_controls(mod,np,p,grid,base)
        require(set(gates)=={"MEM_OFF","SHEAR_OFF","SCALAR_OFF","MATERIAL_OFF","GR_OFF"}
                and all(v["status"]=="PASS" and v["rows"]==parent.NROWS for v in gates.values()),
                "five off-state gates incomplete")
        configs={"GR_OFF":replace(p,material_mass_0=0.,cMEM2_late=0.,cT2=0.,chi_i=0.,v_i=0.),
                 "MEM_OFF":replace(p,cMEM2_late=0.)}
        outputs={};max_gr=0.
        for name,cfg in configs.items():
            sol=mod.solve(m2,cfg,"Radau",grid)
            require(sol.success and np.array_equal(sol.t,grid) and np.all(np.isfinite(sol.y)),"off-state table solve failed")
            table=[]
            for i,n in enumerate(grid):
                n=float(n); y=sol.y[:,i]; bg=mod.background(n,y,m2,cfg)
                require(bg["Pi"]==bg["zeta"]==0 and y[3]==0 and y[2]==cfg.s_i,"MEM-null invariant failed")
                if name=="GR_OFF":
                    sp=mod.species(n,cfg); rr=sum(sp[k] for k in ("rho_gamma","rho_electron_positron","rho_nu_massless","rho_b","rho_cdm"))
                    ref=rr/3
                    require(ref>0 and math.isfinite(bg["H2"]) and bg["H2"]>0 and np.all(y[:2]==0),"GR off-state domain")
                    max_gr=max(max_gr,abs(bg["H2"]-ref)/ref)
                    table.append((n,math.expm1(-n),float(bg["H"])))
                else:
                    table.append((n,math.expm1(-n),float(y[3]),float(bg["Pi"])))
            outputs[name]=tuple(table)
        require(max_gr<=1e-12,"GR source density constraint failed")
    require(fresh._sources(source_archive,instance,successor_root)==(members,core,identity),"source changed during controls")
    return outputs,{"scope":"FIVE_FRESH_HOMOGENEOUS_OFF_CONTROLS_NOT_PHYSICAL_PROVIDER",
                    "five_controls":gates,"GR_density_constraint_max_relative":max_gr,
                    "MEM_null_exact_zero":True,"control_rows_each":parent.NROWS}


def _gate_ledger(decision,instance):
    require(set(decision["all_14_admission_gates"])==set(GATES),"original admission gate inventory mismatch")
    scopes={
        "AUTHORITY_IDENTITY_EXACT":("BLOCKED","Original Round16 producer and its independent replay unrecovered; new candidate identity is bound, not approved by Theory-State."),
        "UNITS_NORMALIZATION_COMPLETE":("PASS","Fixed VC1 photon/Planck Hstar unit anchor; not predicted H0."),
        "SPECIES_REGISTRY_COMPLETE":("PASS","Declared source species only, conventional CDM retained; no broader thermal closure."),
        "BACKGROUND_EQUATIONS_TRACEABLE":("PASS","Pinned original RHS and equation source, source-row algebra reexecuted; no independent action derivation."),
        "PARAMETER_PROVENANCE_COMPLETE":("PASS","Fixed parent or STEP11-derived successor; no reroot or fit."),
        "GR_OFF_STATE_RECOVERY":("PASS","Fresh fixed homogeneous full-off; no fitted Lambda or broader perturbation claim."),
        "MEM_NULL_TOGGLE_RECOVERY":("PASS","Fresh exact zero invariant."),
        "BIANCHI_CONSERVATION_RESIDUAL_PASS":("PASS","Existing finite-grid algebra/residual gates, not continuum proof."),
        "NUMERICAL_CONVERGENCE_PASS":("PASS","Dense route only, existing finite Radau/DOP853 and two quadrature screens. Minimal route retains trapezoid diagnostic approximation."),
        "REPRODUCTION_PASS":("NOT_RUN","Run generation cannot certify its own independent replay; separate verify command reruns candidate bytes."),
        "DATA_USE_FIREWALL_PASS":("PASS","No survey observations or fits; D/H validation weight zero."),
        "OUTPUT_SCHEMA_PREAUTHORIZED":("BLOCKED","Prior archive-only authority is verified; new producer/products require separate controlling decision."),
        "NO_UNAUTHORIZED_OUTPUTS":("PASS","Only CANDIDATE/DIAGNOSTIC/AUDIT files; physical outputs empty."),
        "INDEPENDENT_REPLAY_PASS":("NOT_RUN","Same-source cross-solvers and independent quadratures are not recovery of Round4 or an independent RHS/team replay."),
    }
    require(instance in ("parent","successor"),"unknown candidate instance")
    return {k:{"original_archive_status":decision["all_14_admission_gates"][k],
               "candidate_status":scopes[k][0],"scope":scopes[k][1]} for k in GATES}


def _generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive):
    require_capability(BACKEND,THEORY,OBSERVABLE)
    artifacts(instance); code=source_tree_digest()
    old=archive._read_provider(provider_archive,checkpoint);tables,_=archive._audit_tables(old)
    prior_auth=archive._authority(graph_dir)
    decision=strict_loads(old["provider_admission_decision.json"])
    oldvals=tuple(tuple(r[1] for r in rows) for rows in zip(*(tables[k] for k in tuple(archive.PRODUCTS)[:4])))
    reference,control_meta=fresh._control(class_archive,instance)
    native,identity,numeric,env=fresh._native(source_archive,instance,successor_root)
    dense_consistency=consistency(native)
    hstar=numeric["Hstar_km_s_Mpc"]
    controls,control_audit=_controls(source_archive,instance,successor_root)
    source=parent._table(parent.read_sources(source_archive)[parent.TABLE_FILE]);zi,hi=(parent.COLUMNS.index(k) for k in ("z","H"))
    z,e=tuple(r[zi] for r in reversed(source)),tuple(r[hi] for r in reversed(source))
    forensic=fresh._round16_forensic(source_archive,oldvals,hstar)
    require(forensic["binary64_equal_counts"]["H_km_s_Mpc"]==301 and forensic["endpoint_clamped_redshifts"]==[2.98,2.99,3.],
            "frozen Round16 endpoint forensic regression failed")
    minimal=None; repair={"status":"NOT_APPLICABLE_TO_DISTINCT_SUCCESSOR"}
    if instance=="parent":
        minimal,repair=minimal_geometry(z,e,oldvals,hstar)
        require(repair["affected_redshifts"]==[2.98,2.99,3.] and repair["unchanged_E_H_rows"]==298,"unexpected correction coverage")
        repair["minimal_vs_dense"]=fresh._compare(minimal,native)
    metadata={"backend_id":BACKEND,"theory_id":THEORY,"model_id":"p1r:"+identity["adapter_identity_sha256"],"observable":OBSERVABLE,
              "scope":SCOPE,"identity":identity,"frame":"NATIVE_V172_EINSTEIN_FIXED_MP","gauge":"NOT_APPLICABLE_BACKGROUND",
              "coordinate":{"background":"redshift","off_controls":"N=ln(a), redshift"},
              "units":dict(zip(fresh.COLS,("1","km/s/Mpc","Mpc","Mpc"))),"off_control_units":"source-native internal normalization",
              "normalization":"E=H/Hstar; source-derived input anchor, not predicted H0","data_use":"DIAGNOSTIC_NO_OBSERVATIONS_NO_FIT",
              "physical_provider_admitted":False,"physical_outputs_authorized":[],"production_scoring_authorized":False,
              "empirical_validation":"NOT_ESTABLISHED","D_over_H_validation_weight":0,"scientific_authority_promoted":False,
              "native_r_d_authorized":False,"AP_diagnostic_authorized":False,"original_producer_recovered":False,
              "finite_identity_equivalence_to_Round16_proved":False,
              "control_product_metadata":control_product_metadata(identity)}
    spec={"schema":SPEC_SCHEMA,**metadata,"provider_archive_sha256":archive.ARCHIVE_SHA256,
          "provider_checkpoint_sha256":archive.CHECKPOINT_SHA256,"prior_archive_authority_only":prior_auth,
          "prior_authority_transferred":False,"class_control":control_meta,"table_consistency_tolerances":dict(TOLERANCES),
          "dense_engineering_tolerances":{"solver_and_geometry_scaled":fresh.TOL,"quadrature_scaled":fresh.QUAD_TOL},
          "redshift_grid":"i*0.01, i=0..300","candidate_routes":["DENSE"]+(["MINIMAL_PARENT_ONLY"] if minimal is not None else []),
          "gate_inventory":list(GATES),"output_inventory":sorted(artifacts(instance))}
    ledger=_gate_ledger(decision,instance)
    audit={**metadata,"original_archive_authority_preserved":True,"prior_authority_transferred":False,
           "original_round2_to_round4_producer_and_independent_replay":"NOT_RECOVERED_IN_BOUNDED_SEARCH",
           "numerical":numeric,"dense_output_consistency":dense_consistency,"minimal_repair":repair,"off_controls":control_audit,
           "round16_posthoc_forensic":forensic,"dense_vs_round16":fresh._compare(native,oldvals),
           "dense_vs_fixed_CLASS":fresh._compare(native,reference),"class_reference":control_meta,"gate_ledger":ledger,
           "admission_ready":False,"numerical_candidate_pass":True,"original_archive_modified":False}
    out={DENSE:fresh._csv(("z",*fresh.COLS),((z,*row) for z,row in zip(fresh.GRID,native))),
         GR_OFF:fresh._csv(("N","z","H_GR_full_off_internal"),controls["GR_OFF"]),
         MEM_NULL:fresh._csv(("N","z","rPi_MEM_null","Pi_MEM_null"),controls["MEM_OFF"]),
         "comparison_DIAGNOSTIC.csv":fresh._csv(("z",*["native_"+k for k in fresh.COLS],*["Round16_"+k for k in fresh.COLS],*["CLASS_"+k for k in fresh.COLS]),
               ((z,*n,*a,*c) for z,n,a,c in zip(fresh.GRID,native,oldvals,reference))),
         "run_spec.json":canonical_json(spec),"audit.json":canonical_json(audit)}
    if minimal is not None:
        out[MINIMAL]=fresh._csv(("z",*fresh.COLS),((z,*row) for z,row in zip(fresh.GRID,minimal)))
    require(source_tree_digest()==code,"candidate package changed during execution")
    # Recheck protected inputs and source graph after all computations.
    require(archive._read_provider(provider_archive,checkpoint)==old and archive._authority(graph_dir)==prior_auth,
            "original archive or graph changed during execution")
    spec_sha=digest_bytes(out["run_spec.json"])
    run_id="background-correction-"+digest_bytes(canonical_json({"spec_sha256":spec_sha,"code_sha256":code,"environment":env}))
    rec={"schema":SCHEMA,**metadata,"run_id":run_id,"spec_sha256":spec_sha,"code_sha256":code,"environment":env,
         "status":"PASS_NUMERICAL_CANDIDATE_ADMISSION_BLOCKED","admission_ready":False,
         "gate_ledger":ledger,"output_files":{n:digest_bytes(b) for n,b in out.items()}}
    raw=canonical_json(rec);files={**out,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}
    require(set(files)==artifacts(instance),"candidate artifact inventory mismatch")
    return rec,files


def run_candidate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive,output_root):
    root=Path(output_root)
    require(not root.is_symlink() and not root.resolve().is_relative_to(Path(graph_dir).resolve())
            and (successor_root is None or not root.resolve().is_relative_to(Path(successor_root).resolve())),
            "unsafe candidate output root")
    rec,files=_generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive)
    folder=root/rec["run_id"];folder.mkdir(parents=True,exist_ok=False)
    try:
        for n,b in files.items():write_immutable(folder/n,b)
    except BaseException:
        for n in files:(folder/n).unlink(missing_ok=True)
        folder.rmdir();raise
    return {"status":rec["status"],"scope":SCOPE,"run_id":rec["run_id"],"output_dir":str(folder),
            "receipt_sha256":digest_bytes(files["receipt.json"]),"physical_provider_admitted":False,"admission_ready":False,
            "control_product_metadata":rec["control_product_metadata"]}


def verify_candidate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive,receipt_path,*,expected_sha256):
    p=Path(receipt_path);require(p.name=="receipt.json" and p.parent.is_dir() and not p.parent.is_symlink(),"invalid candidate receipt location")
    require({q.name for q in p.parent.iterdir()}==artifacts(instance),"candidate receipt inventory mismatch")
    actual={n:archive._read(resolve_regular_file(p.parent,n),500_000) for n in artifacts(instance)}
    require(require_sha256(expected_sha256)==digest_bytes(actual["receipt.json"]),"external candidate receipt digest mismatch")
    rec=strict_loads(actual["receipt.json"])
    require(rec["schema"]==SCHEMA and rec["scope"]==SCOPE and rec["physical_provider_admitted"] is False
            and rec["physical_outputs_authorized"]==[] and rec["admission_ready"] is False
            and rec["code_sha256"]==source_tree_digest(),"candidate receipt claim/package mismatch")
    require(rec["control_product_metadata"]==control_product_metadata(rec["identity"]),"candidate control product metadata mismatch")
    require(actual["receipt.sha256"]==(expected_sha256+"\n").encode("ascii"),"candidate sidecar mismatch")
    expected,files=_generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive)
    require(p.parent.name==expected["run_id"] and actual==files,"candidate receipt differs from fresh replay")
    return {"status":"VERIFIED_FRESH_CORRECTION_CANDIDATE_ONLY","scope":SCOPE,"receipt_sha256":expected_sha256,
            "external_digest_matched":True,"same_code_receipt_reexecution":"PASS","independent_Round4_replay":"NOT_RUN",
            "physical_provider_admitted":False,"admission_ready":False,
            "control_product_metadata":expected["control_product_metadata"]}
