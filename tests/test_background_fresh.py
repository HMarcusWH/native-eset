"""Synthetic geometry contracts and optional exact-source two-instance campaigns."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import pytest
from native_eset.backends import background_fresh as b
from native_eset.capabilities import require_capability, UnsupportedCapability
from native_eset.evidence.receipts import digest_bytes


def test_constant_expansion_geometry():
    rows,q=b.geometry(lambda z: 1.,70.)
    assert len(rows)==301 and q<1e-12
    for z,(e,h,da,dl) in zip(b.GRID,rows):
        d=b.C_KM_S*z/70
        assert e==1 and h==70
        assert da==pytest.approx(d/(1+z),rel=1e-13,abs=1e-12)
        assert dl==pytest.approx(d*(1+z),rel=1e-13,abs=1e-12)


def test_matter_geometry_analytic():
    rows,q=b.geometry(lambda z:(1+z)**1.5,70.)
    assert q<1e-9
    for z,(_,_,da,dl) in zip(b.GRID,rows):
        d=2*b.C_KM_S/70*(1-1/math.sqrt(1+z))
        assert da==pytest.approx(d/(1+z),rel=1e-11,abs=1e-10)
        assert dl==pytest.approx(d*(1+z),rel=1e-11,abs=1e-10)


@pytest.mark.parametrize("value",[0.,-1.,float("nan"),float("inf")])
def test_invalid_expansion(value):
    with pytest.raises(b.FreshBackgroundError):b.geometry(lambda z:value,70.)


@pytest.mark.parametrize("value",[0.,-1.,float("nan"),float("inf")])
def test_invalid_anchor(value):
    with pytest.raises(b.FreshBackgroundError):b.geometry(lambda z:1.,value)


def test_capability_is_diagnostic_only():
    assert require_capability(b.BACKEND,b.THEORY,b.OBSERVABLE).model_role==b.SCOPE
    for theory,observable in (("GR_LCDM_REFERENCE",b.OBSERVABLE),(b.THEORY,"native_sound_horizon"),(b.THEORY,"E_z_background_table"),(b.THEORY,"AP")):
        with pytest.raises(UnsupportedCapability):require_capability(b.BACKEND,theory,observable)


def test_bad_grid_and_nonfinite():
    rows,_=b.geometry(lambda z:1.,70.)
    assert all(v["max_abs"]==v["max_scaled"]==0 for v in b._compare(rows,rows).values())
    with pytest.raises(b.FreshBackgroundError):b._compare(rows,rows[:-1])
    with pytest.raises(b.FreshBackgroundError):b._compare(rows,rows[:-1]+((1,2,3,float("nan")),))


def test_missing_sources_and_output_guard(tmp_path,monkeypatch):
    with pytest.raises(b.FreshBackgroundError):b._sources(tmp_path/"absent","arbitrary",None)
    def forbidden(*args):pytest.fail("unsafe output reached execution")
    monkeypatch.setattr(b,"_generate",forbidden)
    with pytest.raises(b.FreshBackgroundError,match="unsafe"):
        b.run_fresh(None,"successor",tmp_path,None,None,None,tmp_path/"out")


def test_cli_missing_inputs_fail_closed(tmp_path):
    missing=str(tmp_path/"missing")
    result=subprocess.run([sys.executable,"-m","native_eset","obs-background","fresh","--instance","parent","--source-archive",missing,
                           "--provider-archive",missing,"--provider-checkpoint",missing,"--class-reference-archive",missing,"--out",str(tmp_path/"out")],capture_output=True,text=True)
    assert result.returncode==2 and json.loads(result.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"out").exists()


@pytest.mark.parametrize("instance",["parent","successor"])
def test_exact_sources_and_fresh_receipt(tmp_path,instance):
    keys=["ESET_VC1_ARCHIVE","ESET_ROUND16_PROVIDER_ARCHIVE","ESET_ROUND16_CHECKPOINT","ESET_PR77_CLASS_"+instance.upper()]
    if instance=="successor":keys.append("ESET_SUCCESSOR_ROOT")
    if not all(os.environ.get(k) for k in keys):pytest.skip("exact external source archives required")
    vc1,provider,checkpoint,control=(os.environ[k] for k in keys[:4]);root=os.environ[keys[4]] if instance=="successor" else None
    args=(vc1,instance,root,provider,checkpoint,control)
    r=b.run_fresh(*args,tmp_path); folder=Path(r["output_dir"]);rec=folder/"receipt.json";audit=json.loads((folder/"audit.json").read_bytes())
    assert audit["physical_outputs_authorized"]==[] and audit["AP_diagnostic_authorized"] is False and audit["native_r_d_authorized"] is False
    assert audit["identity"]["instance"]==instance and audit["class_reference"]["recomputed_numeric_gates"]==15
    assert audit["round16_posthoc_forensic"]["endpoint_clamped_redshifts"]==[2.98,2.99,3.]
    assert audit["round16_posthoc_forensic"]["binary64_equal_counts"]["H_km_s_Mpc"]==301
    assert audit["round16_posthoc_forensic"]["finite_identity_equivalence_proved"] is False
    assert len((folder/"comparison_DIAGNOSTIC.csv").read_text().splitlines())==302
    verified=b.verify_fresh(*args,rec,expected_sha256=r["receipt_sha256"])
    assert verified["external_digest_matched"] is True
    with pytest.raises(b.FreshBackgroundError,match="external fresh"):b.verify_fresh(*args,rec,expected_sha256="0"*64)
    record=json.loads(rec.read_bytes());record["physical_provider_admitted"]=True;raw=b.canonical_json(record);rec.write_bytes(raw)
    (folder/"receipt.sha256").write_bytes((digest_bytes(raw)+"\n").encode("ascii"))
    with pytest.raises(b.FreshBackgroundError,match="claim/package"):b.verify_fresh(*args,rec,expected_sha256=digest_bytes(raw))
