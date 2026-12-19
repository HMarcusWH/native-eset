"""Independent numerical formulation, analytic distance identity and receipt firewall."""
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest
from native_eset.backends import background_qualification as q
from native_eset.backends import background_fresh as f
from native_eset.capabilities import require_capability, UnsupportedCapability
from native_eset.evidence.receipts import digest_bytes


def test_constant_expansion_distance_identity():
    rows,_=f.geometry(lambda z:1.,70.)
    for z,(_,h,da,_) in zip(f.GRID,rows):
        assert q.distance_identity(z,h,da)==pytest.approx(z,rel=1e-13,abs=1e-13)


def test_eds_distance_identity_and_common_scale():
    for hstar in (40.,70.,100.):
        rows,_=f.geometry(lambda z:(1+z)**1.5,hstar)
        for z,(_,h,da,_) in zip(f.GRID,rows):
            analytic=2*((1+z)**1.5-(1+z))
            assert q.distance_identity(z,h,da)==pytest.approx(analytic,rel=1e-12,abs=1e-12)
            assert q.distance_identity(z,3*h,da/3)==pytest.approx(analytic,rel=1e-12,abs=1e-12)


@pytest.mark.parametrize("z,h,da",[(float('nan'),70.,1.),(-.1,70.,1.),(3.1,70.,1.),(1.,0.,1.),(1.,-1.,1.),(1.,float('inf'),1.),(0.,70.,1.),(1.,70.,0.),(1.,70.,-1.),(1.,70.,float('nan'))])
def test_distance_identity_fails_closed(z,h,da):
    with pytest.raises(q.BackgroundQualificationError):q.distance_identity(z,h,da)


def test_full_MEM_transport_and_dust_recovery():
    p=SimpleNamespace(material_mass_0=.015,c_b2=.01,cT2=1e-6,cMEM2_late=3e-5,tau0=.2,activation_power=4.,z_activation=10.)
    species={"rho_gamma":.01,"rho_electron_positron":.001,"p_electron_positron":.0002,"rho_nu_massless":.004,"rho_b":.1,"rho_cdm":.5}
    for n in (-22.,-2.,-.3,0.):
        for r in (-1e-4,0.,1e-5):
            state=(3.,-.3,.007,r,1.);H,h,a=q._expansion(n,state,p,.28,species)
            rhs=q._rhs(n,state,p,.28,species)
            simplified=-r/(p.tau0*H)-3*p.cMEM2_late*a+1.5*p.activation_power*(1-a)*r
            assert rhs[3]==pytest.approx(simplified,rel=2e-13,abs=1e-17)
            assert rhs[2]==-3*(1+p.c_b2)*r and rhs[1]==pytest.approx(-(3+h)*state[1]-.28*state[0]/H**2)
    p.material_mass_0=p.cMEM2_late=0.
    species={k:0. for k in species};species["rho_cdm"]=3.
    H,h,_=q._expansion(0.,(0.,0.,.005,0.,0.),p,0.,species)
    assert H==1 and h==-1.5
    assert q._rhs(0.,(0.,0.,.005,0.,0.),p,0.,species)==(0.,0.,0.,0.,1.)


def test_nonphysical_constraint_fails():
    p=SimpleNamespace(material_mass_0=0.,c_b2=0.,activation_power=4.,z_activation=10.)
    sp={k:0. for k in ("rho_gamma","rho_electron_positron","p_electron_positron","rho_nu_massless","rho_b","rho_cdm")}
    with pytest.raises(q.BackgroundQualificationError,match="denominator"):
        q._expansion(0.,(0.,3.,0.,0.,0.),p,0.,sp)
    with pytest.raises(q.BackgroundQualificationError,match="positive expansion"):
        q._expansion(0.,(0.,0.,0.,0.,0.),p,0.,sp)


def test_capability_is_numeric_audit_only():
    assert require_capability(q.BACKEND,q.THEORY,q.OBSERVABLE).model_role==q.SCOPE
    for theory,observable in (("GR_LCDM_REFERENCE",q.OBSERVABLE),(q.THEORY,"AP"),(q.THEORY,"F_AP"),(q.THEORY,"native_r_d"),(q.THEORY,"H_z_background_table")):
        with pytest.raises(UnsupportedCapability):require_capability(q.BACKEND,theory,observable)


def _fake_artifacts(monkeypatch):
    run_id="background-formulation-audit-test";out={n:b"original\n" for n in q.ARTIFACTS if n not in ("receipt.json","receipt.sha256")}
    rec={"schema":q.SCHEMA,"scope":q.SCOPE,"run_id":run_id,"physical_provider_admitted":False,"physical_outputs_authorized":[],
         "AP_diagnostic_authorized":False,"admission_ready":False,"code_sha256":q.source_tree_digest(),
         "output_files":{n:digest_bytes(v) for n,v in out.items()},"status":"PASS_INDEPENDENT_NUMERICAL_FORMULATION_AUDIT_ADMISSION_BLOCKED"}
    raw=q.canonical_json(rec);files={**out,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}
    monkeypatch.setattr(q,"_generate",lambda *args:(rec,files))
    return rec,files


def test_receipt_rejects_resealed_authority_before_replay(tmp_path,monkeypatch):
    rec,files=_fake_artifacts(monkeypatch);root=tmp_path/rec["run_id"];root.mkdir()
    for n,v in files.items():(root/n).write_bytes(v)
    rec["AP_diagnostic_authorized"]=True;raw=q.canonical_json(rec);p=root/"receipt.json";p.write_bytes(raw)
    (root/"receipt.sha256").write_bytes((digest_bytes(raw)+"\n").encode("ascii"))
    def forbidden(*args):pytest.fail("forged AP scope reached replay")
    monkeypatch.setattr(q,"_generate",forbidden)
    with pytest.raises(q.BackgroundQualificationError,match="claim/package"):
        q.verify_qualification(None,"parent",None,None,None,tmp_path/"graph",None,p,expected_sha256=digest_bytes(raw))


def test_receipt_rejects_resealed_numeric_payload(tmp_path,monkeypatch):
    rec,files=_fake_artifacts(monkeypatch);root=tmp_path/rec["run_id"];root.mkdir()
    for n,v in files.items():(root/n).write_bytes(v)
    name="distance_identity_DIAGNOSTIC.csv";bad=b"forged\n";(root/name).write_bytes(bad)
    rec["output_files"][name]=digest_bytes(bad);raw=q.canonical_json(rec);p=root/"receipt.json";p.write_bytes(raw)
    (root/"receipt.sha256").write_bytes((digest_bytes(raw)+"\n").encode("ascii"))
    with pytest.raises(q.BackgroundQualificationError,match="differs from fresh"):
        q.verify_qualification(None,"parent",None,None,None,tmp_path/"graph",None,p,expected_sha256=digest_bytes(raw))


def test_no_write_to_sources_or_existing_receipt(tmp_path,monkeypatch):
    _,files=_fake_artifacts(monkeypatch);args=(None,"parent",None,None,None,tmp_path/"graph",None)
    with pytest.raises(q.BackgroundQualificationError,match="unsafe"):
        q.run_qualification(*args,tmp_path/"graph"/"out")
    r=q.run_qualification(*args,tmp_path/"runs");folder=Path(r["output_dir"])
    with pytest.raises(FileExistsError):q.run_qualification(*args,tmp_path/"runs")
    assert {p.name:p.read_bytes() for p in folder.iterdir()}==files


def test_cli_missing_inputs_fails_closed(tmp_path):
    missing=str(tmp_path/"missing")
    r=subprocess.run([sys.executable,"-m","native_eset","obs-background","qualification-audit","--instance","parent","--source-archive",missing,
        "--provider-archive",missing,"--provider-checkpoint",missing,"--graph-dir",missing,"--class-reference-archive",missing,"--out",str(tmp_path/"out")],capture_output=True,text=True)
    assert r.returncode==2 and json.loads(r.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"out").exists()


@pytest.mark.parametrize("instance",["parent","successor"])
def test_exact_qualification_and_fresh_receipt(tmp_path,instance):
    keys=["ESET_VC1_ARCHIVE","ESET_ROUND16_PROVIDER_ARCHIVE","ESET_ROUND16_CHECKPOINT","ESET_SNAPSHOT_DIR","ESET_PR77_CLASS_"+instance.upper()]
    if instance=="successor":keys.append("ESET_SUCCESSOR_ROOT")
    if not all(os.environ.get(k) for k in keys):pytest.skip("exact external source archive/checkpoint/graph/CLASS artifact required")
    vc1,provider,checkpoint,graph,control=(os.environ[k] for k in keys[:5]);root=os.environ[keys[5]] if instance=="successor" else None
    args=(vc1,instance,root,provider,checkpoint,graph,control)
    result=q.run_qualification(*args,tmp_path);folder=Path(result["output_dir"]);rec=folder/"receipt.json"
    audit=json.loads((folder/"audit.json").read_bytes());spec=json.loads((folder/"run_spec.json").read_bytes())
    assert audit["new_independent_formulation_replay"]=="PASS_SCOPED_NUMERICAL_ONLY"
    assert audit["original_independent_R4_replay"]=="NOT_RECOVERED_NOT_RUN"
    assert audit["physical_outputs_authorized"]==[] and audit["AP_diagnostic_authorized"] is False
    assert audit["numerical"]["full_grid_rows"]==2201 and audit["numerical"]["shared_thermal_and_species_provider"] is True
    assert digest_bytes((folder/"candidate_receipt.json").read_bytes())==spec["candidate_receipt_sha256"]
    for record in (audit,spec,json.loads(rec.read_bytes())):
        col=record["distance_identity_column_metadata"]["CLASS_control_internal_identity"]
        assert col["scope"]=="EXTERNAL_REFERENCE_CONTROL_ONLY" and col["model_id"].startswith("control:class-v3.3.4:")
    assert len((folder/"distance_identity_DIAGNOSTIC.csv").read_text().splitlines())==302
    verified=q.verify_qualification(*args,rec,expected_sha256=result["receipt_sha256"])
    assert verified["external_digest_matched"] is True and verified["admission_ready"] is False
