"""BG8 source pinning, identity/claim boundaries and receipt mechanics."""
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from native_eset.backends import bg8_primat as bg8, v172 as parent, v172_successor as successor
from native_eset.capabilities import CAPABILITIES, UnsupportedCapability, require_capability
from native_eset.evidence.receipts import source_tree_digest


def test_scope_and_parent_capabilities_unchanged():
    cap=require_capability(bg8.BACKEND,bg8.THEORY,bg8.OBSERVABLE)
    assert cap.observables==(bg8.OBSERVABLE,) and cap.model_role==bg8.CLAIM
    assert CAPABILITIES[parent.BACKEND].observables==(parent.OBSERVABLE,)
    assert CAPABILITIES[successor.BACKEND].observables==(successor.OBSERVABLE,)
    for theory,observable in ((bg8.THEORY,"physical_Y_p"),(bg8.THEORY,"E_of_z"),(bg8.THEORY,"CMB_TT"),
                              ("GR_LCDM_REFERENCE",bg8.OBSERVABLE),(bg8.THEORY,parent.OBSERVABLE)):
        with pytest.raises(UnsupportedCapability):
            require_capability(bg8.BACKEND,theory,observable)


def test_missing_source_and_unknown_instance(tmp_path):
    with pytest.raises(bg8.BG8IntegrityError,match="unknown fixed"):
        bg8.read_sources(tmp_path,"unapproved")
    with pytest.raises(bg8.BG8IntegrityError,match="explicit BG8"):
        bg8.read_sources(tmp_path/"absent","parent")


def test_same_size_wrong_hash(tmp_path):
    n=bg8.STEP14;pin=bg8.PINS[n]
    (tmp_path/n).write_bytes(b"0"*pin[0])
    with pytest.raises(bg8.BG8IntegrityError,match="SHA mismatch"):
        bg8._pinned(tmp_path,n,pin)


def _literal_zip_name(name):
    """Place exact ASCII bytes in both ZIP filename headers on every host."""
    literal = name.encode("ascii")
    placeholder = b"q" * len(literal)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(placeholder.decode("ascii"), b"x")
    raw = b.getvalue()
    assert raw.count(placeholder) == 2  # local and central directory filenames
    raw = raw.replace(placeholder, literal)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.infolist()[0].orig_filename == name
    return raw


@pytest.mark.parametrize("name", ["../escape.py", "a/../../escape", "/absolute.py", "a\\b.py",
                                   "a\x00b.py", "a//b.py", "dir//", "C:/absolute.py"])
def test_unsafe_zip_path(name):
    raw = _literal_zip_name(name)
    with pytest.raises(ValueError):
        bg8._zip_members(raw)


def test_original_zip_name_validated_before_windows_normalization(monkeypatch):
    # Exercise the Windows ZipInfo normalization on Linux as well as Windows.
    raw = _literal_zip_name("a\\b.py")
    with monkeypatch.context() as m:
        m.setattr(zipfile.os, "sep", "\\")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            info = z.infolist()[0]
            assert info.orig_filename == "a\\b.py"
            assert info.filename == "a/b.py"
        with pytest.raises(ValueError, match="invalid relative artifact path"):
            bg8._zip_members(raw)


def test_valid_zip_names_and_directory_entries():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("a/", b"")
        z.writestr("a/b.py", b"x")
    assert bg8._zip_members(b.getvalue()) == {"a/b.py": b"x"}


def test_manifest_mismatch():
    files={"SOURCE_MEMBER_HASHES.json":b'{"a":"'+b"0"*64+b'"}',"a":b"x"}
    with pytest.raises(bg8.BG8IntegrityError,match="member SHA"):
        bg8._manifest(files,1)


def test_gradient_complete_inventory_and_fixed_zeros():
    names=["active","fixed"]
    rows=[{"reaction":"active","steps":{str(h):{"plus":{"abundances":{o:math.exp(.25*h) for o in bg8.OBS}},
                                                  "minus":{"abundances":{o:math.exp(-.25*h) for o in bg8.OBS}}} for h in bg8.STEPS}}]
    d=bg8._gradient(rows,names,["active"],bg8.STEPS)
    prod=bg8._richardson(d,names,.16,.32);coarse=bg8._richardson(d,names,.32,.64)
    for o in bg8.OBS:
        assert prod[o]["active"]==pytest.approx(.25)
        assert prod[o]["fixed"]==0
    assert all(v["pass"] for v in bg8._summary(prod,coarse,names).values())
    with pytest.raises(bg8.BG8IntegrityError,match="incomplete nuisance"):
        bg8._gradient([],names,["active"],bg8.STEPS)
    del rows[0]["steps"]["0.16"]
    with pytest.raises(bg8.BG8IntegrityError,match="incomplete finite-difference"):
        bg8._gradient(rows,names,["active"],bg8.STEPS)


def _cli(*args):
    return subprocess.run([sys.executable,"-m","native_eset",*args],capture_output=True,text=True)


def test_cli_missing_sources_fails_closed(tmp_path):
    r=_cli("native","bg8","--source-archive","missing.zip","--bg8-source-root",str(tmp_path/"absent"),
           "--instance","parent","--strict","--out",str(tmp_path/"runs"))
    assert r.returncode==2 and json.loads(r.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"runs").exists()


def test_cli_no_arbitrary_nuisance_or_parameter_override(tmp_path):
    r=_cli("native","bg8","--source-archive","missing.zip","--bg8-source-root",str(tmp_path),
           "--instance","parent","--strict","--rho-b","0.1")
    assert r.returncode!=0


@pytest.mark.parametrize("schema",[parent.RECEIPT_SCHEMA,successor.SCHEMA,"NATIVE_ESET_RUN_RECEIPT_V2"])
def test_bg8_cli_options_cannot_dispatch_other_receipts(tmp_path,schema):
    p=tmp_path/"receipt.json";p.write_text(json.dumps({"schema":schema}),encoding="utf-8")
    r=_cli("verify","--receipt",str(p),"--bg8-source-root",str(tmp_path),"--instance","parent")
    assert r.returncode==2 and "only for BG8" in json.loads(r.stdout)["message"]


def test_generic_control_cannot_dispatch_bg8():
    from native_eset.runner import RunSpec,InvalidRunSpec
    obj={"schema":"NATIVE_ESET_RUN_SPEC_V1","backend_id":bg8.BACKEND,"theory_id":bg8.THEORY,
         "model_id":"control:invalid-bg8","equation_id":"control:invalid-bg8","equation_source_sha256":"0"*64,
         "frame":"GR_REFERENCE_FLRW","gauge":"HOMOGENEOUS_BACKGROUND","coordinate":"z","observable":bg8.OBSERVABLE,
         "redshifts":["0"],"parameters":{},"data_use":"INTERNAL_TEST","claim_intent":"CONTROL_ONLY",
         "numerical_method":"ANALYTIC","absolute_tolerance":"1e-8"}
    with pytest.raises(InvalidRunSpec,match="cannot execute a dedicated"):
        RunSpec(obj)


def test_doctor_and_status_scope():
    s=json.loads(_cli("status").stdout);d=json.loads(_cli("doctor").stdout)
    assert s["physical_outputs_authorized"]==[] and s["backend_capabilities"][bg8.BACKEND]["role"]==bg8.CLAIM
    assert d["bg8_internal_executable_registered"] is True and d["bg8_physical_provider_admitted"] is False


@pytest.fixture
def fake_campaign(monkeypatch):
    # Synthetic receipt mechanics ONLY. Explicitly not scientific execution.
    result={"background":{"background_adapter_identity_sha256":"1"*64,"recorded_candidate_identity_sha256":"2"*64,
                           "core_sha256":"3"*64,"background_trajectory_sha256":"4"*64,"dense_history_sha256":"5"*64,
                           "rho_b_0":.15,"m_chi2":.2759152798910502},"environment":{"fixture":"synthetic"},
            "status":"FAIL_INTERNAL_NUMERICAL_OR_ARCHIVED_COMPARISON_GATE","numerical_gates_pass":False,
            "archived_comparison_pass":True,"scope":bg8.CLAIM,"physical_provider_admitted":False}
    monkeypatch.setattr(bg8,"replay_bg8",lambda *args,**kwargs:result)
    return result


def test_failure_receipt_preserved_not_promoted(tmp_path,fake_campaign):
    r=bg8.run_bg8(None,None,"parent",tmp_path);p=Path(r["output_dir"])/"receipt.json"
    assert r["status"].startswith("FAIL_") and r["physical_provider_admitted"] is False
    v=bg8.verify_bg8_receipt(None,None,"parent",p,expected_sha256=r["receipt_sha256"])
    assert v["campaign_status"]==r["status"] and v["external_digest_matched"] is True
    assert json.loads(p.read_bytes())["code_sha256"]==source_tree_digest()
    with pytest.raises(FileExistsError):bg8.run_bg8(None,None,"parent",tmp_path)
    with pytest.raises(bg8.BG8IntegrityError,match="differs from fresh"):
        bg8.verify_bg8_receipt(None,None,"successor",p)


def test_rehashed_claim_and_artifact_substitution_rejected(tmp_path,fake_campaign):
    r=bg8.run_bg8(None,None,"parent",tmp_path);p=Path(r["output_dir"])/"receipt.json";original=p.read_bytes()
    record=json.loads(original);record["physical_provider_admitted"]=True
    raw=bg8.canonical_json(record);p.write_bytes(raw);p.with_name("receipt.sha256").write_bytes((parent.sha(raw)+"\n").encode())
    with pytest.raises(bg8.BG8IntegrityError,match="claim firewall"):
        bg8.verify_bg8_receipt(None,None,"parent",p)
    record=json.loads(original);data=b'{"forged":true}\n';p.with_name("campaign.json").write_bytes(data)
    record["output_files"]["campaign.json"]=parent.sha(data)
    raw=bg8.canonical_json(record);p.write_bytes(raw);p.with_name("receipt.sha256").write_bytes((parent.sha(raw)+"\n").encode())
    with pytest.raises(bg8.BG8IntegrityError,match="differs from fresh"):
        bg8.verify_bg8_receipt(None,None,"parent",p)


def test_failed_write_no_finalized_receipt(tmp_path,fake_campaign,monkeypatch):
    real=bg8.write_immutable
    def fail(p,b):
        if p.name=="campaign.json":raise OSError("synthetic write failure")
        real(p,b)
    monkeypatch.setattr(bg8,"write_immutable",fail)
    with pytest.raises(OSError,match="synthetic write failure"):
        bg8.run_bg8(None,None,"parent",tmp_path)
    assert not list(tmp_path.iterdir())


def test_real_source_inventory():
    root=os.environ.get("ESET_BG8_SOURCE_ROOT")
    if not root:pytest.skip("protected external BG8 sources not supplied; NOT_RUN")
    d=bg8.read_sources(root,"parent")
    assert d["manifest_counts"]=={"R31":17,"R32":16,"R14":23,"R6":6}
    assert len(d["oracle"]["active"])==61 and len(d["oracle"]["fixed"])==6
    assert len(d["wheel"])==471
