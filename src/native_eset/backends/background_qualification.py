"""Independent numerical formulation audit of the replacement P1R candidate.

Shares the pinned thermal/species input, not the original background/RHS or
its distance integrator. Not a clean-room physical derivation, recovered R4
replay, scientific admission, or observational AP/BAO product.
"""
from __future__ import annotations

from dataclasses import asdict, replace
import math
from pathlib import Path

from native_eset.backends import background_fresh as fresh, background_provider as candidate
from native_eset.backends import round16_background as archive, v172 as parent, v172_successor as successor
from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.graph.resolver_adapter import REF_DIR, approved_lock
from native_eset.graph.snapshot import GraphSnapshot
from native_eset.serialization import require_sha256, resolve_regular_file, strict_loads

BACKEND = "native-p1r-background-formulation-audit"
THEORY = parent.THEORY
OBSERVABLE = "p1r_replacement_independent_numeric_audit"
SCOPE = "INDEPENDENT_NUMERICAL_FORMULATION_AUDIT_ONLY_NO_PHYSICAL_OUTPUT_ADMISSION"
SCHEMA = "NATIVE_ESET_BACKGROUND_FORMULATION_AUDIT_RECEIPT_V1"
SPEC_SCHEMA = "NATIVE_ESET_BACKGROUND_FORMULATION_AUDIT_SPEC_V1"
ARTIFACTS = frozenset({"run_spec.json", "audit.json", "candidate_receipt.json", "distance_identity_DIAGNOSTIC.csv", "receipt.json", "receipt.sha256"})
# Freeze engineering screens before any protected run. Not rigorous error bounds.
STATE_TOL = 1e-7
GEOMETRY_TOL = 1e-7
IDENTITY_TOL = 1e-12


class BackgroundQualificationError(ValueError):
    """Independent formulation or receipt audit failed."""


def require(condition, label):
    if not condition:
        raise BackgroundQualificationError(label)


def scaled(x, y):
    require(math.isfinite(x) and math.isfinite(y), "nonfinite comparison")
    return abs(x-y)/max(1., abs(x), abs(y))


def distance_identity(z, H, DA):
    """Dimensionless flat-FLRW D_M/D_H identity, not an authorized AP product."""
    require(all(math.isfinite(x) for x in (z,H,DA)) and 0 <= z <= 3
            and H > 0 and DA >= 0 and (DA == 0 if z == 0 else DA > 0), "distance identity domain")
    value = (1+z)*DA*(H/fresh.C_KM_S)
    require(math.isfinite(value), "distance identity overflow")
    return value


def _expansion(n, state, p, mass2, species):
    """Friedmann and Raychaudhuri in log comoving material-energy variables.

    state = (chi, dchi/dN, ell=gamma_s*s, Pi/w, accumulated conformal integral).
    species is the exact source-owned external thermodynamic input at N.
    """
    chi, u, ell, r, _ = map(float,state)
    radiation = math.fsum(species[k] for k in ("rho_gamma", "rho_electron_positron", "rho_nu_massless"))
    pressure = math.fsum((species["rho_gamma"]/3, species["rho_nu_massless"]/3, species["p_electron_positron"]))
    dust = species["rho_b"]+species["rho_cdm"]
    rho = p.material_mass_0*math.exp(ell-3*(1+p.c_b2)*n)
    w = (1+p.c_b2)*rho
    den = 3-u*u/2
    require(den > 0, "independent Friedmann denominator")
    h2 = math.fsum((radiation,dust,rho,mass2*chi**2/2))/den
    require(math.isfinite(h2) and h2 > 0, "independent positive expansion")
    h = -math.fsum((radiation,pressure,dust,w*(1+r),h2*u*u))/(2*h2)
    # The source gate is A(b)=1/(1+(b/b_act)^power). Stable binary64 here.
    x = -3*p.activation_power*(n+math.log1p(p.z_activation))
    if x >= 0:
        t = math.exp(-x); a = t/(1+t)
    else:
        a = 1/(1+math.exp(x))
    return math.sqrt(h2), h, a


def _rhs(n, state, p, mass2, species):
    """Evaluate the unsimplified full transport bracket before scaling Pi/w.

    No call to source background(), rhs(), solve() or original distance code.
    The zero-MEM branch is evaluated by its invariant limit, not 1/zeta.
    """
    chi,u,_,r,_ = map(float,state)
    H,h,a = _expansion(n,state,p,mass2,species)
    ell_prime = -3*(1+p.c_b2)*r
    w_log = ell_prime-3*(1+p.c_b2)
    T_log = ell_prime-3*p.c_b2
    a_log = 3*p.activation_power*(1-a)
    # Pi'/w from the full law, followed by (Pi/w)' product rule.
    bracket = 3-w_log-T_log-a_log
    pi_over_w_prime = -r/(p.tau0*H)-3*p.cMEM2_late*a-r*bracket/2
    r_prime = pi_over_w_prime-r*w_log
    return (u,-(3+h)*u-mass2*chi/(H*H),ell_prime,r_prime,math.exp(-n)/H)


def _anchor(p):
    temp = p.T_gamma0_K*p.boltzmann_eV_per_K
    density = (math.pi**2/15)*temp**4
    return math.sqrt(density/p.rho_gamma_0)/p.reduced_planck_mass_eV/p.hbar_eV_s*p.mpc_km


def _independent(source_archive,instance,successor_root):
    members,core,identity = fresh._sources(source_archive,instance,successor_root)
    with parent._original_module(members) as (mod,np,_):
        from scipy.integrate import solve_ivp
        p = mod.Parameters() if instance == "parent" else replace(mod.Parameters(),rho_b_0=successor.RHO_B)
        require(asdict(p)==core["parameters"],"independent source parameter identity")
        mass2 = core["finite_instance"]["m_chi2"]
        hstar = _anchor(p)
        require(abs(hstar-70.3367952334475)<=1e-12,"independent Hstar anchor")
        grid = np.linspace(p.N_i,p.N_f,parent.NROWS)
        y0 = (p.chi_i,p.v_i,p.gamma_s*p.s_i,p.rPi_i,0.)
        # Original source solver is invoked ONLY to create the comparison
        # oracle for the successor. The alternate integration does not use it.
        if instance=="parent":
            oracle = parent._table(members[parent.TABLE_FILE])
            names = tuple(parent.COLUMNS.index(k) for k in ("chi","v","s","rPi","H"))
            reference = tuple(tuple(r[j] for j in names) for r in oracle)
            reference_role = "FROZEN_PARENT_ARCHIVED_TRAJECTORY"
        else:
            sol = mod.solve(mass2,p,"Radau",grid)
            require(sol.success and np.array_equal(sol.t,grid),"successor comparison solver failed")
            reference = tuple((*map(float,sol.y[:,i]),float(mod.background(float(n),sol.y[:,i],mass2,p)["H"])) for i,n in enumerate(grid))
            reference_role = "FRESH_SUCCESSOR_SHARED_SOURCE_REFERENCE_NOT_ORIGINAL_STEP11_ORACLE"
        campaigns = {}; state_audits = {}; distance_audits = {}; identity_rows = {}
        for label,rtol,atol,step in (("primary",2e-11,2e-13,.01),("refined",2e-12,2e-14,.005)):
            # Species/thermal functions are reused unchanged. Different state,
            # full MEM bracket, LSODA, and simultaneous conformal integral.
            sol = solve_ivp(lambda n,y:_rhs(n,y,p,mass2,mod.species(n,p)),(p.N_i,p.N_f),y0,
                            method="LSODA",rtol=rtol,atol=atol,max_step=step,t_eval=grid,dense_output=True)
            require(sol.success and sol.sol is not None and np.array_equal(sol.t,grid)
                    and np.all(np.isfinite(sol.y)),"independent LSODA integration failed")
            states=[]
            for i,n in enumerate(grid):
                y=tuple(map(float,sol.y[:,i]));H,_,a=_expansion(float(n),y,p,mass2,mod.species(float(n),p))
                s=y[2]/p.gamma_s;r=y[3]
                require(abs(r)<p.inverse_reynolds_max and 0<s<=4 and abs(y[0])<=6 and 1+r>0,
                        "independent state domain")
                cL=p.c_b2+4*p.cT2/3+p.cMEM2_late*a
                require(0<=cL<=1 and 0<=cL/(1+r)<=1,"independent causal-speed screen")
                states.append((y[0],y[1],s,r,H))
            state_audits[label]={key:max(scaled(x[j],r[j]) for x,r in zip(states,reference))
                                 for j,key in enumerate(("chi","v","s","rPi","H"))}
            require(max(state_audits[label].values())<=STATE_TOL,"independent full-grid source comparison")
            require(abs(states[-1][-1]-1)<1e-10,"independent frozen H endpoint")
            rows=[]; identities=[]; endpoint_integral=float(sol.y[4,-1])
            for z in fresh.GRID:
                n=-math.log1p(z); y=tuple(map(float,sol.sol(n)))
                H,_,_=_expansion(n,y,p,mass2,mod.species(n,p))
                integral=0. if z==0 else endpoint_integral-y[4]
                require(integral>=0 and math.isfinite(integral),"independent conformal integral domain")
                dm=fresh.C_KM_S/hstar*integral
                row=(H,H*hstar,dm/(1+z),dm*(1+z));rows.append(row)
                identities.append((distance_identity(z,row[1],row[2]),H*integral))
            campaigns[label]=tuple(rows); identity_rows[label]=tuple(identities)
            distance_audits[label]=candidate.consistency(campaigns[label])
            require(max(scaled(a,b) for a,b in identities)<=IDENTITY_TOL,"independent dimensionless distance identity")
        cross=fresh._compare(campaigns["primary"],campaigns["refined"])
        require(all(v["max_scaled"]<=GEOMETRY_TOL for v in cross.values()),"independent refinement failed")
    require(fresh._sources(source_archive,instance,successor_root)==(members,core,identity),"independent source changed")
    return campaigns["refined"],identity_rows["refined"],identity,{"source_comparison_role":reference_role,
            "state_max_scaled_by_field":state_audits,"geometry_refinement":cross,"table_consistency":distance_audits,
            "Hstar_km_s_Mpc":hstar,"full_grid_rows":parent.NROWS,"geometry_rows":len(fresh.GRID),
            "formulation":"log comoving material energy, unsimplified full MEM transport and integrated conformal distance",
            "solver":"LSODA primary/refined; no native solve/RHS/background in alternate evolution",
            "shared_thermal_and_species_provider":True,"independent_thermal_microphysics":False,
            "clean_room_physical_derivation":False,"original_Round4_recovered":False}


def _generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive):
    require_capability(BACKEND,THEORY,OBSERVABLE); code=source_tree_digest()
    # Reexecute B2 using the current exact package; never import a caller's
    # asserted verification result or upgrade the embedded candidate receipt.
    rec,files=candidate._generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive)
    require(rec["scope"]==candidate.SCOPE and rec["status"]=="PASS_NUMERICAL_CANDIDATE_ADMISSION_BLOCKED"
            and rec["physical_outputs_authorized"]==[] and rec["physical_provider_admitted"] is False
            and rec["admission_ready"] is False and rec["code_sha256"]==code,"B2 candidate firewall")
    native_rows=archive._rows(files[candidate.DENSE],("z",*fresh.COLS),len(fresh.GRID))
    require(tuple(r[0] for r in native_rows)==fresh.GRID,"B2 candidate grid")
    native=tuple(r[1:] for r in native_rows)
    alternate,identities,identity,numeric=_independent(source_archive,instance,successor_root)
    require(identity==rec["identity"],"independent candidate identity mismatch")
    comparison=fresh._compare(alternate,native)
    require(all(v["max_scaled"]<=GEOMETRY_TOL for v in comparison.values()),"independent dense candidate comparison")
    b2_spec=strict_loads(files["run_spec.json"])
    control_meta=b2_spec["class_control"]
    fields=("z",*["native_"+k for k in fresh.COLS],*["Round16_"+k for k in fresh.COLS],*["CLASS_"+k for k in fresh.COLS])
    bound_rows=archive._rows(files["comparison_DIAGNOSTIC.csv"],fields,len(fresh.GRID))
    require(tuple(r[0] for r in bound_rows)==fresh.GRID and tuple(r[1:5] for r in bound_rows)==native,
            "B2 bound comparison row identity mismatch")
    control=tuple(r[9:13] for r in bound_rows)
    rows=[];max_error=0.;control_distance_identity=0.;max_control_difference=0.
    for z,b,ids,c in zip(fresh.GRID,native,identities,control):
        q=distance_identity(z,b[1],b[2]); qc=distance_identity(z,c[1],c[2]); qi=ids[1]
        # Check alternate integrated distance against the B2 redshift
        # quadrature and note external-control distance-duality interpolation.
        max_error=max(max_error,scaled(q,qi))
        control_distance_identity=max(control_distance_identity,scaled(qc,c[1]*c[3]/(fresh.C_KM_S*(1+z))))
        max_control_difference=max(max_control_difference,abs(q-qc))
        rows.append((z,q,qi,qc,q-qc))
    require(max_error<=GEOMETRY_TOL,"distance identity independent formulation comparison")
    control_model=control_meta["model"]
    require(control_model["scope"]=="EXTERNAL_REFERENCE_CONTROL_ONLY","CLASS control scope mismatch")
    column_metadata={
        "z":{"units":"1","coordinate":"redshift"},
        "candidate_internal_DM_H_over_c":{"model_id":rec["model_id"],"scope":candidate.SCOPE,"units":"1",
                                          "frame":"NATIVE_V172_EINSTEIN_FIXED_MP","gauge":"NOT_APPLICABLE_BACKGROUND"},
        "independent_integral_identity":{"model_id":rec["model_id"],"scope":SCOPE,"units":"1",
                                         "frame":"NATIVE_V172_EINSTEIN_FIXED_MP","gauge":"NOT_APPLICABLE_BACKGROUND"},
        "CLASS_control_internal_identity":{"model_id":control_model["model_id"],"scope":"EXTERNAL_REFERENCE_CONTROL_ONLY",
                                           "units":"1","frame":control_model["frame"],"gauge":control_model["gauge"]["background"],
                                           "source_receipt_sha256":control_meta["receipt_sha256"]},
        "difference":{"model_ids":[rec["model_id"],control_model["model_id"]],"scope":"MODEL_TO_MODEL_NUMERICAL_DIAGNOSTIC_ONLY",
                      "units":"1","operation":"candidate minus fixed CLASS control"}}
    meta={"backend_id":BACKEND,"theory_id":THEORY,"model_id":rec["model_id"],"identity":identity,"observable":OBSERVABLE,"scope":SCOPE,
          "frame":"NATIVE_V172_EINSTEIN_FIXED_MP","gauge":"NOT_APPLICABLE_BACKGROUND","coordinate":"redshift, source N=ln(a)",
          "units":{"E":"1","H":"km/s/Mpc","D_A":"Mpc","D_L":"Mpc","distance_identity":"1"},
          "normalization":"input-anchored Hstar; dimensionless D_M H/c cancels a common ruler; no ruler value used",
          "data_use":"INTERNAL_NUMERICAL_AUDIT_NO_OBSERVATIONS_NO_FIT","physical_provider_admitted":False,"physical_outputs_authorized":[],
          "admission_ready":False,"production_scoring_authorized":False,"empirical_validation":"NOT_ESTABLISHED","D_over_H_validation_weight":0,
          "AP_diagnostic_authorized":False,"AP_observational_authorized":False,"native_r_d_authorized":False,"scientific_authority_promoted":False,
          "distance_identity_column_metadata":column_metadata}
    candidate_sha=digest_bytes(files["receipt.json"])
    spec={"schema":SPEC_SCHEMA,**meta,"candidate_receipt_sha256":candidate_sha,"candidate_spec_sha256":rec["spec_sha256"],
          "candidate_output_hashes":rec["output_files"],"control":control_meta,"tolerances":{"state":STATE_TOL,"geometry":GEOMETRY_TOL,"identity":IDENTITY_TOL},
          "redshift_grid":"original 301 nodes i*0.01","source_thermal_policy":"unchanged pinned input shared with B2"}
    audit={**meta,"original_gate_ledger":rec["gate_ledger"],"candidate_reexecution_in_this_run":"PASS_B2_NUMERICAL_ONLY",
           "new_independent_formulation_replay":"PASS_SCOPED_NUMERICAL_ONLY","original_independent_R4_replay":"NOT_RECOVERED_NOT_RUN",
           "new_authority_identity":"BLOCKED","new_output_preauthorization":"BLOCKED","numerical":numeric,"candidate_geometry_comparison":comparison,
           "distance_identity":{"scope":"INTERNAL_MATHEMATICAL_IDENTITY_NOT_AUTHORIZED_AP_OBSERVABLE","candidate_vs_independent_max_scaled":max_error,
                                "control_DA_DL_identity_max_scaled":control_distance_identity,"candidate_vs_control_max_abs":max_control_difference,
                                "observed_covariance_used":False,"native_ruler_used":False},"class_reference":control_meta}
    out={"run_spec.json":canonical_json(spec),"audit.json":canonical_json(audit),"candidate_receipt.json":files["receipt.json"],
         "distance_identity_DIAGNOSTIC.csv":fresh._csv(("z","candidate_internal_DM_H_over_c","independent_integral_identity","CLASS_control_internal_identity","difference"),rows)}
    require(source_tree_digest()==code,"qualification package changed during execution")
    # Graph/archive authority checked by B2, recheck after alternate evaluation.
    lock=approved_lock()
    require(GraphSnapshot.load(graph_dir,REF_DIR/"graph_snapshot.lock.json").graph_sha256==lock["graph_sha256"],
            "prior sealed graph changed")
    archive._read_provider(provider_archive,checkpoint)
    _,size,sha,_,_=fresh.CONTROLS[instance]
    require(digest_bytes(archive._read(class_archive,size))==sha,"CLASS control archive changed")
    spec_sha=digest_bytes(out["run_spec.json"]);env=rec["environment"]
    run_id="background-formulation-audit-"+digest_bytes(canonical_json({"spec_sha256":spec_sha,"code_sha256":code,"environment":env}))
    receipt={"schema":SCHEMA,**meta,"run_id":run_id,"spec_sha256":spec_sha,"code_sha256":code,"environment":env,
             "candidate_receipt_sha256":candidate_sha,"output_files":{n:digest_bytes(b) for n,b in out.items()},"status":"PASS_INDEPENDENT_NUMERICAL_FORMULATION_AUDIT_ADMISSION_BLOCKED"}
    raw=canonical_json(receipt)
    return receipt,{**out,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}


def run_qualification(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive,output_root):
    root=Path(output_root)
    require(not root.is_symlink() and not root.resolve().is_relative_to(Path(graph_dir).resolve())
            and (successor_root is None or not root.resolve().is_relative_to(Path(successor_root).resolve())),"unsafe qualification output root")
    rec,files=_generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive)
    require(set(files)==ARTIFACTS,"qualification artifact inventory")
    folder=root/rec["run_id"];folder.mkdir(parents=True,exist_ok=False)
    try:
        for n,b in files.items():write_immutable(folder/n,b)
    except BaseException:
        for n in files:(folder/n).unlink(missing_ok=True)
        folder.rmdir();raise
    return {"status":rec["status"],"scope":SCOPE,"run_id":rec["run_id"],"output_dir":str(folder),"receipt_sha256":digest_bytes(files["receipt.json"]),
            "physical_provider_admitted":False,"admission_ready":False}


def verify_qualification(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive,receipt_path,*,expected_sha256):
    p=Path(receipt_path)
    require(p.name=="receipt.json" and p.parent.is_dir() and not p.parent.is_symlink(),"invalid qualification receipt location")
    require({q.name for q in p.parent.iterdir()}==ARTIFACTS,"qualification receipt inventory mismatch")
    actual={n:archive._read(resolve_regular_file(p.parent,n),500_000) for n in ARTIFACTS}
    require(require_sha256(expected_sha256)==digest_bytes(actual["receipt.json"]),"external qualification receipt digest mismatch")
    require(actual["receipt.sha256"]==(expected_sha256+"\n").encode("ascii"),"qualification sidecar mismatch")
    rec=strict_loads(actual["receipt.json"])
    require(rec["schema"]==SCHEMA and rec["scope"]==SCOPE and rec["physical_provider_admitted"] is False
            and rec["physical_outputs_authorized"]==[] and rec["AP_diagnostic_authorized"] is False and rec["admission_ready"] is False
            and rec["code_sha256"]==source_tree_digest(),"qualification receipt claim/package mismatch")
    expected,files=_generate(source_archive,instance,successor_root,provider_archive,checkpoint,graph_dir,class_archive)
    require(p.parent.name==expected["run_id"] and actual==files,"qualification receipt differs from fresh replay")
    return {"status":"VERIFIED_FRESH_NUMERICAL_FORMULATION_AUDIT_ONLY","scope":SCOPE,"receipt_sha256":expected_sha256,
            "external_digest_matched":True,"physical_provider_admitted":False,"admission_ready":False,"AP_diagnostic_authorized":False}
