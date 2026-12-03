"""Correction candidate contracts: synthetic arithmetic plus protected-source replay."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import pytest
from native_eset.backends import background_provider as b, background_fresh as f
from native_eset.capabilities import require_capability, UnsupportedCapability
from native_eset.evidence.receipts import digest_bytes


@pytest.fixture
def clipped():
    np=pytest.importorskip("numpy")
    integrate=pytest.importorskip("scipy.integrate")
    z=np.array([0.,1.,2.,2.975,3.015,4.]);e=1+z
    q=np.array(f.GRID); mask=z<=3;old_e=np.interp(q,z[mask],e[mask]);old_h=70*old_e
    d=integrate.cumulative_trapezoid(f.C_KM_S/old_h,x=q,initial=0.)
    old=tuple(tuple(map(float,r)) for r in zip(old_e,old_h,d/(1+q),d*(1+q)))
    return z,e,old


def test_minimal_preserves_prefix_and_repairs_three_nodes(clipped):
    z,e,old=clipped
    rows,a=b.minimal_geometry(z,e,old,70.)
    assert a["affected_redshifts"]==[2.98,2.99,3.] and a["unchanged_E_H_rows"]==298
    assert rows[-1][:2]==(4.,280.) and a["dense_solver_convergence_claim"] is False
    assert all(r[:2]==s[:2] for r,s in zip(rows[:298],old[:298]))
    assert all(v<=b.TOLERANCES[k] for k,v in a["output_consistency"].items())
    assert rows[-1][3]<old[-1][3]
    assert a["legacy_trapezoid_vs_piecewise_linear_H_integral_max_abs_Mpc"]>0


@pytest.mark.parametrize("kind",["no_bracket","unordered","duplicate","nonfinite","nonpositive","missing_origin"])
def test_source_grid_fail_closed(clipped,kind):
    z,e,old=clipped;z=z.copy();e=e.copy()
    if kind=="no_bracket":z,e=z[:4],e[:4]
    elif kind=="unordered":z[2]=.5
    elif kind=="duplicate":z[2]=z[1]
    elif kind=="nonfinite":e[2]=math.nan
    elif kind=="nonpositive":e[2]=0.
    else:z[0]=.1
    with pytest.raises(b.BackgroundCorrectionError):b.minimal_geometry(z,e,old,70.)


def test_wrong_historical_reconstruction_fails(clipped):
    z,e,old=clipped;e=e.copy();e[2]+=.01
    with pytest.raises(b.BackgroundCorrectionError,match="clipped E/H"):b.minimal_geometry(z,e,old,70.)


def test_wrong_historical_distance_reconstruction_fails(clipped):
    z,e,old=clipped;r=list(old);x=f.GRID[3];a,h,da,dl=r[3];r[3]=(a,h,da+.001,dl+.001*(1+x)**2)
    with pytest.raises(b.BackgroundCorrectionError,match="distance reconstruction"):b.minimal_geometry(z,e,tuple(r),70.)


def test_consistency_analytic_and_bad_output():
    rows,_=f.geometry(lambda z:1+z,70.)
    assert all(v<=b.TOLERANCES[k] for k,v in b.consistency(rows).items())
    with pytest.raises(b.BackgroundCorrectionError):b.consistency(rows[:-1])
    a,h,da,dl=rows[1]
    with pytest.raises(b.BackgroundCorrectionError):b.consistency(rows[:1]+((a,h,da,dl+1),)+rows[2:])
    with pytest.raises(b.BackgroundCorrectionError):b.consistency(rows[:1]+((a,-h,da,dl),)+rows[2:])


def test_scoped_capability_and_exact_gate_inventory():
    assert require_capability(b.BACKEND,b.THEORY,b.OBSERVABLE).model_role==b.SCOPE
    for obs in ("E_z_background_table","AP","native_r_d"):
        with pytest.raises(UnsupportedCapability):require_capability(b.BACKEND,b.THEORY,obs)
    decision={"all_14_admission_gates":dict.fromkeys(b.GATES,"PASS")}
    for instance in ("parent","successor"):
        ledger=b._gate_ledger(decision,instance)
        assert len(ledger)==14 and sum(v["candidate_status"]=="PASS" for v in ledger.values())==10
        assert ledger["AUTHORITY_IDENTITY_EXACT"]["candidate_status"]=="BLOCKED"
        assert ledger["OUTPUT_SCHEMA_PREAUTHORIZED"]["candidate_status"]=="BLOCKED"
        assert ledger["INDEPENDENT_REPLAY_PASS"]["candidate_status"]=="NOT_RUN"
    with pytest.raises(b.BackgroundCorrectionError):b._gate_ledger({"all_14_admission_gates":{}},"parent")
    assert b.artifacts("parent")==b.artifacts("successor")|{b.MINIMAL}
    with pytest.raises(b.BackgroundCorrectionError):b.artifacts("bad")


def test_protected_output_root(tmp_path,monkeypatch):
    def forbidden(*args):pytest.fail("protected output reached execution")
    monkeypatch.setattr(b,"_generate",forbidden)
    with pytest.raises(b.BackgroundCorrectionError,match="unsafe"):
        b.run_candidate(None,"parent",None,None,None,tmp_path,None,tmp_path/"out")
    with pytest.raises(b.BackgroundCorrectionError,match="unsafe"):
        b.run_candidate(None,"successor",tmp_path,None,None,tmp_path/"graph",None,tmp_path/"out")


def test_cli_missing_sources_fails_closed(tmp_path):
    missing=str(tmp_path/"missing")
    r=subprocess.run([sys.executable,"-m","native_eset","obs-background","correction-candidate","--instance","parent",
        "--source-archive",missing,"--provider-archive",missing,"--provider-checkpoint",missing,
        "--graph-dir",missing,"--class-reference-archive",missing,"--out",str(tmp_path/"out")],capture_output=True,text=True)
    assert r.returncode==2 and json.loads(r.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"out").exists()


@pytest.mark.parametrize("instance",["parent","successor"])
def test_exact_candidate_and_fresh_receipt(tmp_path,instance):
    keys=["ESET_VC1_ARCHIVE","ESET_ROUND16_PROVIDER_ARCHIVE","ESET_ROUND16_CHECKPOINT","ESET_SNAPSHOT_DIR","ESET_PR77_CLASS_"+instance.upper()]
    if instance=="successor":keys.append("ESET_SUCCESSOR_ROOT")
    if not all(os.environ.get(k) for k in keys):pytest.skip("exact external source archive/checkpoint/graph/CLASS artifact required")
    vc1,provider,checkpoint,graph,control=(os.environ[k] for k in keys[:5]);root=os.environ[keys[5]] if instance=="successor" else None
    args=(vc1,instance,root,provider,checkpoint,graph,control)
    result=b.run_candidate(*args,tmp_path);folder=Path(result["output_dir"]);rec=folder/"receipt.json"
    audit=json.loads((folder/"audit.json").read_bytes());spec=json.loads((folder/"run_spec.json").read_bytes())
    for record in (result,audit,spec,json.loads(rec.read_bytes())):
        meta=record["control_product_metadata"]
        assert meta[b.GR_OFF]["scope"]=="EXTERNAL_REFERENCE_CONTROL_ONLY"
        assert meta[b.GR_OFF]["model_id"]!=spec["model_id"]
        assert meta[b.GR_OFF]["physical_outputs_authorized"]==[]
        assert meta[b.MEM_NULL]["scope"]=="INTERNAL_MEM_NULL_RECOVERY_AUDIT_ONLY"
    assert audit["off_controls"]["MEM_null_exact_zero"] is True and len(audit["off_controls"]["five_controls"])==5
    assert audit["physical_outputs_authorized"]==[] and audit["admission_ready"] is False and len(spec["prior_archive_authority_only"])==6
    assert audit["original_producer_recovered"] is False and audit["AP_diagnostic_authorized"] is False
    assert len((folder/b.DENSE).read_text().splitlines())==302 and len((folder/b.GR_OFF).read_text().splitlines())==2202
    assert len((folder/b.MEM_NULL).read_text().splitlines())==2202
    if instance=="parent":
        assert audit["minimal_repair"]["unchanged_E_H_rows"]==298 and (folder/b.MINIMAL).is_file()
    else:
        assert not (folder/b.MINIMAL).exists() and audit["minimal_repair"]["status"]=="NOT_APPLICABLE_TO_DISTINCT_SUCCESSOR"
    verify=b.verify_candidate(*args,rec,expected_sha256=result["receipt_sha256"])
    assert verify["same_code_receipt_reexecution"]=="PASS" and verify["admission_ready"] is False
    with pytest.raises(b.BackgroundCorrectionError,match="external candidate"):b.verify_candidate(*args,rec,expected_sha256="0"*64)
    record=json.loads(rec.read_bytes());record["admission_ready"]=True;raw=b.canonical_json(record);rec.write_bytes(raw)
    (folder/"receipt.sha256").write_bytes((digest_bytes(raw)+"\n").encode("ascii"))
    with pytest.raises(b.BackgroundCorrectionError,match="claim/package"):b.verify_candidate(*args,rec,expected_sha256=digest_bytes(raw))


def _fake_artifacts(tmp_path,monkeypatch):
    """Exercise the candidate verifier boundary without protected inputs."""
    code=b.source_tree_digest();run_id="background-correction-test"
    out={n:b"original\n" for n in b.artifacts("parent") if n not in {"receipt.json","receipt.sha256"}}
    rec={"schema":b.SCHEMA,"scope":b.SCOPE,"physical_provider_admitted":False,"physical_outputs_authorized":[],
         "admission_ready":False,"code_sha256":code,"run_id":run_id,"output_files":{n:digest_bytes(v) for n,v in out.items()},
         "status":"PASS_NUMERICAL_CANDIDATE_ADMISSION_BLOCKED"}
    rec["identity"]={"instance":"parent","adapter_identity_sha256":"a"*64}
    rec["control_product_metadata"]=b.control_product_metadata(rec["identity"])
    raw=b.canonical_json(rec);files={**out,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}
    monkeypatch.setattr(b,"_generate",lambda *args:(rec,files))
    return rec,files


def test_forged_numeric_payload_even_with_resealed_hashes(tmp_path,monkeypatch):
    rec,files=_fake_artifacts(tmp_path,monkeypatch)
    root=tmp_path/rec["run_id"];root.mkdir()
    for n,v in files.items():(root/n).write_bytes(v)
    path=root/"receipt.json";bad=b"forged numeric value\n";(root/b.DENSE).write_bytes(bad)
    record=json.loads(path.read_bytes());record["output_files"][b.DENSE]=digest_bytes(bad);raw=b.canonical_json(record)
    path.write_bytes(raw);(root/"receipt.sha256").write_bytes((digest_bytes(raw)+"\n").encode("ascii"))
    with pytest.raises(b.BackgroundCorrectionError,match="differs from fresh"):
        b.verify_candidate(None,"parent",None,None,None,tmp_path/"graph",None,path,expected_sha256=digest_bytes(raw))


def test_bad_sidecar_fails_before_replay(tmp_path,monkeypatch):
    rec,files=_fake_artifacts(tmp_path,monkeypatch);root=tmp_path/rec["run_id"];root.mkdir()
    for n,v in files.items():(root/n).write_bytes(v)
    (root/"receipt.sha256").write_text("0"*64+"\n")
    def forbidden(*args):pytest.fail("bad sidecar reached replay")
    monkeypatch.setattr(b,"_generate",forbidden)
    with pytest.raises(b.BackgroundCorrectionError,match="sidecar mismatch"):
        b.verify_candidate(None,"parent",None,None,None,tmp_path/"graph",None,root/"receipt.json",expected_sha256=digest_bytes(files["receipt.json"]))


def test_candidate_never_overwrites_existing_run(tmp_path,monkeypatch):
    rec,files=_fake_artifacts(tmp_path,monkeypatch)
    args=(None,"parent",None,None,None,tmp_path/"graph",None,tmp_path/"runs")
    result=b.run_candidate(*args);folder=Path(result["output_dir"])
    with pytest.raises(FileExistsError):b.run_candidate(*args)
    assert {q.name:q.read_bytes() for q in folder.iterdir()}==files


def test_gr_off_artifact_role_is_distinct_and_immutable():
    identity={"instance":"parent","adapter_identity_sha256":"a"*64}
    meta=b.control_product_metadata(identity)
    assert "EXTERNAL_REFERENCE_CONTROL_ONLY" in b.GR_OFF
    assert meta[b.GR_OFF]["scope"]=="EXTERNAL_REFERENCE_CONTROL_ONLY"
    assert meta[b.GR_OFF]["model_id"]=="control:p1r:homogeneous-full-off:"+"a"*64
    assert meta[b.GR_OFF]["overrides"]=={"material_mass_0":0.,"cMEM2_late":0.,"cT2":0.,"chi_i":0.,"v_i":0.}
    meta[b.GR_OFF]["scope"]="FORGED"
    assert b.control_product_metadata(identity)[b.GR_OFF]["scope"]=="EXTERNAL_REFERENCE_CONTROL_ONLY"
    assert b.control_product_metadata({**identity,"instance":"successor","adapter_identity_sha256":"b"*64})[b.GR_OFF]["model_id"]!=meta[b.GR_OFF]["model_id"]


def test_forged_gr_off_role_fails_before_replay(tmp_path,monkeypatch):
    rec,files=_fake_artifacts(tmp_path,monkeypatch);root=tmp_path/rec["run_id"];root.mkdir()
    for n,v in files.items():(root/n).write_bytes(v)
    rec["control_product_metadata"][b.GR_OFF]["scope"]=b.SCOPE
    raw=b.canonical_json(rec);p=root/"receipt.json";p.write_bytes(raw)
    (root/"receipt.sha256").write_bytes((digest_bytes(raw)+"\n").encode("ascii"))
    def forbidden(*args):pytest.fail("forged control metadata reached replay")
    monkeypatch.setattr(b,"_generate",forbidden)
    with pytest.raises(b.BackgroundCorrectionError,match="control product metadata"):
        b.verify_candidate(None,"parent",None,None,None,tmp_path/"graph",None,p,expected_sha256=digest_bytes(raw))
