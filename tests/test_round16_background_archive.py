"""Synthetic contracts plus optional exact external archive/graph integration."""
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from native_eset.backends import round16_background as b
from native_eset.capabilities import require_capability, UnsupportedCapability
from native_eset.evidence.receipts import digest_bytes


def table(columns, rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return out.getvalue().encode("ascii")


@pytest.fixture
def synthetic():
    z = [i*.01 for i in range(301)]
    n = [-22+i*.01 for i in range(2201)]
    nz = [(x, 2200-i) for i,x in enumerate(n)]
    rows = ([(x,1+x/2) for x in z], [(x,70*(1+x/2)) for x in z],
            [(x,100*x) for x in z], [(x,100*x*(1+x)**2) for x in z],
            [(a,x,1+x) for a,x in nz], [(a,x,0.,0.) for a,x in nz])
    return {filename:table(cols,r) for (filename,cols,_),r in zip(b.PRODUCTS.values(),rows)}


def test_scope_and_no_cross_model_dispatch():
    assert require_capability(b.BACKEND,b.THEORY,b.OBSERVABLE).model_role==b.SCOPE
    for theory,observable in (("GR_LCDM_REFERENCE",b.OBSERVABLE),(b.THEORY,"native_sound_horizon"),(b.THEORY,"E_z_background_table")):
        with pytest.raises(UnsupportedCapability):
            require_capability(b.BACKEND,theory,observable)


def test_exact_grid_and_identities(synthetic):
    t, a = b._audit_tables(synthetic)
    assert len(t)==6 and a["E_H_over_H0_max_abs"] < 1e-12
    assert a["MEM_null_exact_zero"] is True
    assert a["source_numeric_reexecution"].startswith("NOT_RUN")


@pytest.mark.parametrize("key,row,field,value",[
    ("E_z_background_table",35,0,.35),
    ("H_z_background_table",1,1,-1),
    ("D_A_z_background_table",1,1,float("nan")),
    ("D_L_z_background_table",1,1,1e6),
    ("Pi_MEM_null_toggle_table",1,2,1),
    ("GR_off_state_recovery_table",1,0,0),
])
def test_tampered_tables_fail(synthetic,key,row,field,value):
    name,cols,_=b.PRODUCTS[key]
    rows=list(b._rows(synthetic[name],cols,b.PRODUCTS[key][2]))
    changed=list(rows[row]); changed[field]=value; rows[row]=changed
    synthetic[name]=table(cols,rows)
    with pytest.raises(b.BackgroundArchiveError):
        b._audit_tables(synthetic)


def test_missing_or_changed_fixed_inputs(tmp_path):
    f=tmp_path/"source.zip";f.write_bytes(b"not the pinned archive")
    with pytest.raises(b.BackgroundArchiveError):
        b._read_provider(f,f)
    with pytest.raises(b.BackgroundArchiveError):
        b._control(f)
    with pytest.raises(b.BackgroundArchiveError):
        b._read(tmp_path/"absent",100)


def test_zip_inventory_and_resource_bounds(tmp_path):
    p=tmp_path/"x.zip"
    with zipfile.ZipFile(p,"w") as z:
        z.writestr("one",b"abc")
    raw=p.read_bytes(); args=(p,len(raw),digest_bytes(raw))
    assert b._archive(*args,{"one"},3,3)=={"one":b"abc"}
    for names,member,total in (({"two"},3,3),({"one"},2,3),({"one"},3,2)):
        with pytest.raises(b.BackgroundArchiveError):
            b._archive(*args,names,member,total)
    with pytest.raises(b.BackgroundArchiveError):
        b._archive(p,len(raw),"0"*64,{"one"},3,3)


def test_no_write_to_sealed_graph(tmp_path,monkeypatch):
    def forbidden(*args):
        pytest.fail("output inside graph reached execution")
    monkeypatch.setattr(b,"_generate",forbidden)
    with pytest.raises(b.BackgroundArchiveError,match="inside the sealed"):
        b.run_archive(None,None,tmp_path,None,tmp_path/"out")


def test_metadata_no_mutable_alias():
    m=b._metadata();m["units"]["E"]="forged"
    assert b._metadata()["units"]["E"]=="1"
    assert b._metadata()["model_identity"]["finite_identity_equivalence_to_VC1_or_successor"]=="NOT_ASSERTED"


def test_cli_fails_closed_before_output(tmp_path):
    p=subprocess.run([sys.executable,"-m","native_eset","obs-background","run",
        "--provider-archive",str(tmp_path/"absent.zip"),"--provider-checkpoint",str(tmp_path/"absent.json"),
        "--graph-dir",str(tmp_path/"graph"),"--class-reference-archive",str(tmp_path/"absent-class.zip"),
        "--out",str(tmp_path/"out")],capture_output=True,text=True)
    assert p.returncode==2 and json.loads(p.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"out").exists()


def test_exact_sources_and_fresh_receipt(tmp_path):
    keys=("ESET_ROUND16_PROVIDER_ARCHIVE","ESET_ROUND16_CHECKPOINT","ESET_SNAPSHOT_DIR","ESET_ROUND16_CLASS_ARCHIVE")
    sources=[os.environ.get(k) for k in keys]
    if not all(sources):
        pytest.skip("exact external source archive/checkpoint/graph/CLASS artifact required")
    result=b.run_archive(*sources,tmp_path)
    folder=Path(result["output_dir"])
    receipt=folder/"receipt.json"
    records=[result]+[json.loads((folder/n).read_bytes()) for n in ("run_spec.json","audit.json","receipt.json")]
    for r in records:
        assert all(r[k]==v for k,v in b._metadata().items())
    raw=b._read_provider(*sources[:2])
    assert all((folder/v[0]).read_bytes()==raw[v[0]] for v in b.PRODUCTS.values())
    audit=json.loads((folder/"audit.json").read_bytes())
    assert audit["native_successor_physical_outputs_authorized"]==[] and audit["AP_diagnostic_authorized"] is False
    assert audit["comparison"]["class_numeric_audit"]=="RECOMPUTED_15_GATES_PASS"
    assert len((folder/"class_comparison_DIAGNOSTIC.csv").read_text().splitlines())==302
    verified=b.verify_archive(*sources,receipt,expected_sha256=result["receipt_sha256"])
    assert verified["external_digest_matched"] is True
    with pytest.raises(b.BackgroundArchiveError,match="external archive receipt"):
        b.verify_archive(*sources,receipt,expected_sha256="0"*64)
    record=json.loads(receipt.read_bytes());record["new_physical_provider_admitted"]=True
    forged=b.canonical_json(record);receipt.write_bytes(forged)
    (folder/"receipt.sha256").write_bytes((digest_bytes(forged)+"\n").encode("ascii"))
    with pytest.raises(b.BackgroundArchiveError,match="differs from fresh"):
        b.verify_archive(*sources,receipt,expected_sha256=digest_bytes(forged))
