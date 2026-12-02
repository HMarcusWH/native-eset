"""P2 internal source/identity/receipt contracts; no synthetic scientific promotion."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from native_eset.backends import p2_hyrec as p2, bg8_primat as bg8, v172 as parent, v172_successor as successor
from native_eset.capabilities import require_capability, UnsupportedCapability
from native_eset.evidence.receipts import source_tree_digest


def _cli(*args):
    return subprocess.run([sys.executable,"-m","native_eset",*args],capture_output=True,text=True)


def test_scope_and_other_capabilities():
    assert require_capability(p2.BACKEND,p2.THEORY,p2.OBSERVABLE).model_role==p2.CLAIM
    for backend in (parent,successor,bg8):
        assert require_capability(backend.BACKEND,backend.THEORY,backend.OBSERVABLE).observables==(backend.OBSERVABLE,)
        with pytest.raises(UnsupportedCapability):require_capability(p2.BACKEND,p2.THEORY,backend.OBSERVABLE)
    for name in ("physical_x_e","CMB_TT","r_d","growth","E_of_z"):
        with pytest.raises(UnsupportedCapability):require_capability(p2.BACKEND,p2.THEORY,name)


def test_missing_sources(tmp_path):
    with pytest.raises(p2.P2IntegrityError,match="unknown fixed"):
        p2.read_sources(tmp_path,"unknown")
    with pytest.raises(p2.P2IntegrityError,match="explicit P2"):
        p2.read_sources(tmp_path/"absent","parent")
    r=_cli("native","p2","--source-archive","missing.zip","--bg8-source-root",str(tmp_path),
           "--p2-source-root",str(tmp_path/"absent"),"--instance","parent","--strict","--out",str(tmp_path/"runs"))
    assert r.returncode==2 and json.loads(r.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"runs").exists()


def test_same_size_wrong_r34_hash(tmp_path):
    (tmp_path/p2.R34).write_bytes(b"0"*p2.PINS[p2.R34][0])
    with pytest.raises(bg8.BG8IntegrityError,match="SHA mismatch"):p2.read_sources(tmp_path,"parent")


def test_p2_cannot_consume_failed_or_wrong_instance_campaign():
    c={"status":"FAIL_INTERNAL_NUMERICAL_OR_ARCHIVED_COMPARISON_GATE"}
    with pytest.raises(p2.P2IntegrityError,match="passed internal BG8"):p2._bind_background(None,None,"parent",c,{})
    c={"status":"PASS_INTERNAL_NUMERICAL_CAMPAIGN","scope":bg8.CLAIM,"numerical_gates_pass":True,"archived_comparison_pass":True,
       "physical_provider_admitted":False,"downstream_authority_inherited":False,"D_over_H_validation_weight":0,"background":{"instance":"parent"}}
    with pytest.raises(p2.P2IntegrityError,match="instance mismatch"):p2._bind_background(None,None,"successor",c,{})


@pytest.mark.parametrize("schema",[parent.RECEIPT_SCHEMA,successor.SCHEMA,bg8.SCHEMA,"NATIVE_ESET_RUN_RECEIPT_V2"])
def test_cli_rejects_p2_authority_for_other_receipts(tmp_path,schema):
    f=tmp_path/"receipt.json";f.write_text(json.dumps({"schema":schema}),encoding="utf-8")
    r=_cli("verify","--receipt",str(f),"--p2-source-root",str(tmp_path))
    assert r.returncode==2 and "only for P2 receipts" in json.loads(r.stdout)["message"]


def test_p2_receipt_requires_complete_sources(tmp_path):
    f=tmp_path/"receipt.json";f.write_text(json.dumps({"schema":p2.SCHEMA}),encoding="utf-8")
    r=_cli("verify","--receipt",str(f),"--source-archive","missing.zip","--bg8-source-root",str(tmp_path),"--instance","parent")
    assert r.returncode==2 and "--p2-source-root" in json.loads(r.stdout)["message"]


def test_cli_no_composition_override(tmp_path):
    r=_cli("native","p2","--source-archive","missing.zip","--bg8-source-root",str(tmp_path),"--p2-source-root",str(tmp_path),
           "--instance","parent","--strict","--Yp","0.24")
    assert r.returncode!=0


def test_status_scope():
    s=json.loads(_cli("status").stdout);d=json.loads(_cli("doctor").stdout)
    assert s["physical_outputs_authorized"]==[] and s["backend_capabilities"][p2.BACKEND]["role"]==p2.CLAIM
    assert d["p2_internal_executable_registered"] is True and d["p2_physical_provider_admitted"] is False


def test_generic_control_cannot_dispatch_p2():
    from native_eset.runner import RunSpec,InvalidRunSpec
    obj={"schema":"NATIVE_ESET_RUN_SPEC_V1","backend_id":p2.BACKEND,"theory_id":p2.THEORY,
         "model_id":"control:invalid-p2","equation_id":"control:invalid-p2","equation_source_sha256":"0"*64,
         "frame":"GR_REFERENCE_FLRW","gauge":"HOMOGENEOUS_BACKGROUND","coordinate":"z","observable":p2.OBSERVABLE,
         "redshifts":["0"],"parameters":{},"data_use":"INTERNAL_TEST","claim_intent":"CONTROL_ONLY",
         "numerical_method":"ANALYTIC","absolute_tolerance":"1e-8"}
    with pytest.raises(InvalidRunSpec,match="cannot execute a dedicated"):RunSpec(obj)


@pytest.fixture
def fake_replay(monkeypatch):
    # Synthetic mechanics only; deliberately a failed campaign.
    def run(*args,**kwargs):
        inst=args[3]
        spec={"instance":inst,"scope":p2.CLAIM,"physical_provider_admitted":False}
        return spec,{n:b"synthetic\n" for n in p2.ARTIFACTS-{"run_spec.json","receipt.json","receipt.sha256"}}, {"fixture":"synthetic"},"FAIL_INTERNAL_P2_CAMPAIGN_GATE"
    monkeypatch.setattr(p2,"replay_p2",run)


def test_immutable_failure_and_wrong_instance(tmp_path,fake_replay):
    r=p2.run_p2(None,None,None,"parent",tmp_path);f=Path(r["output_dir"])/"receipt.json"
    assert r["status"].startswith("FAIL_") and r["physical_provider_admitted"] is False
    v=p2.verify_p2_receipt(None,None,None,"parent",f,expected_sha256=r["receipt_sha256"])
    assert v["campaign_status"]==r["status"] and v["external_digest_matched"] is True
    assert json.loads(f.read_bytes())["code_sha256"]==source_tree_digest()
    with pytest.raises(FileExistsError):p2.run_p2(None,None,None,"parent",tmp_path)
    with pytest.raises(p2.P2IntegrityError,match="differs from fresh"):p2.verify_p2_receipt(None,None,None,"successor",f)


def test_claim_and_rehashed_artifact_tampering(tmp_path,fake_replay):
    r=p2.run_p2(None,None,None,"parent",tmp_path);f=Path(r["output_dir"])/"receipt.json";old=f.read_bytes()
    record=json.loads(old);record["physical_provider_admitted"]=True
    raw=p2.canonical_json(record);f.write_bytes(raw);f.with_name("receipt.sha256").write_bytes((parent.sha(raw)+"\n").encode())
    with pytest.raises(p2.P2IntegrityError,match="claim firewall"):p2.verify_p2_receipt(None,None,None,"parent",f)
    record=json.loads(old);data=b"forged\n";f.with_name("table.csv").write_bytes(data);record["output_files"]["table.csv"]=parent.sha(data)
    raw=p2.canonical_json(record);f.write_bytes(raw);f.with_name("receipt.sha256").write_bytes((parent.sha(raw)+"\n").encode())
    with pytest.raises(p2.P2IntegrityError,match="differs from fresh"):p2.verify_p2_receipt(None,None,None,"parent",f)


def test_failed_write_never_finalizes(tmp_path,fake_replay,monkeypatch):
    real=p2.write_immutable
    def fail(path,data):
        if path.name=="table.csv":raise OSError("synthetic failure")
        real(path,data)
    monkeypatch.setattr(p2,"write_immutable",fail)
    with pytest.raises(OSError):p2.run_p2(None,None,None,"parent",tmp_path)
    assert not list(tmp_path.iterdir())


def test_real_source_inventory():
    root=os.environ.get("ESET_P2_SOURCE_ROOT")
    if not root:pytest.skip("protected external R34 source not supplied; NOT_RUN")
    p=p2.read_sources(root,"parent")
    s=p2.read_sources(root,"successor")
    assert len(p["manifest"])==48 and len(p["runtime"])==16 and p["runtime"]==s["runtime"]
