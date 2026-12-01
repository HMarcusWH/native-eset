"""Successor source gates, identity separation, receipt integrity; no promotion."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from native_eset.backends import v172 as parent, v172_successor as s
from native_eset.capabilities import CAPABILITIES, UnsupportedCapability, require_capability
from native_eset.evidence.receipts import source_tree_digest
from native_eset.identity import ScientificIdentity


def _sources():
    archive, root = os.environ.get("ESET_VC1_SOURCE_ARCHIVE"), os.environ.get("ESET_SUCCESSOR_SOURCE_ROOT")
    if not archive or not root:
        pytest.skip("exact external VC1 archive and STEP11/graph source not supplied; NOT_RUN")
    return Path(archive), Path(root)


def test_scope_and_parent_preserved():
    cap = require_capability(s.BACKEND, s.THEORY, s.OBSERVABLE)
    assert cap.observables == (s.OBSERVABLE,)
    assert cap.model_role == s.CLAIM
    assert CAPABILITIES[parent.BACKEND].observables == (parent.OBSERVABLE,)
    for theory, observable in ((s.THEORY, "E_of_z"), (s.THEORY, "CMB_TT"), (s.THEORY, parent.OBSERVABLE),
                               ("HISTORICAL_VARIABLE_F", s.OBSERVABLE)):
        with pytest.raises(UnsupportedCapability):
            require_capability(s.BACKEND, theory, observable)
    with pytest.raises(UnsupportedCapability):
        require_capability(parent.BACKEND, s.THEORY, s.OBSERVABLE)


def test_missing_sources(tmp_path):
    with pytest.raises(s.SuccessorIntegrityError):
        s.read_authority(tmp_path / "absent")
    with pytest.raises(s.SuccessorIntegrityError, match="explicit exact external"):
        s.NativeV172SuccessorBackend().solve(None)


@pytest.mark.parametrize("name,pin", [(s.BRANCHES, s.BRANCHES_PIN), (s.STEP11, s.STEP11_PIN)])
def test_wrong_source_same_size(tmp_path, name, pin):
    (tmp_path / name).write_bytes(b"0" * pin[0])
    with pytest.raises(s.SuccessorIntegrityError, match="SHA mismatch"):
        s._pinned(tmp_path, name, pin)


def test_symlink_source(tmp_path):
    f = tmp_path / "f"
    f.write_bytes(b"test")
    link = tmp_path / s.BRANCHES
    try:
        link.symlink_to(f)
    except OSError:
        pytest.skip("symlink creation unavailable on this platform")
    with pytest.raises(ValueError, match="symlink"):
        s._pinned(tmp_path, s.BRANCHES, s.BRANCHES_PIN)


def _cli(*args):
    return subprocess.run([sys.executable, "-m", "native_eset", *args], capture_output=True, text=True)


def test_cli_missing_authority_fail_closed(tmp_path):
    out = tmp_path / "runs"
    result = _cli("native", "p1r-successor", "--source-archive", str(tmp_path / "missing.zip"),
                  "--successor-source-root", str(tmp_path / "missing"), "--out", str(out), "--strict")
    assert result.returncode == 2 and not out.exists()
    record = json.loads(result.stdout)
    assert record["status"] == "FAIL_CLOSED" and record["failure_category"] == "INTEGRITY_FAILURE"


def test_cli_no_arbitrary_parameter_override(tmp_path):
    result = _cli("native", "p1r-successor", "--source-archive", "missing.zip", "--successor-source-root", "missing",
                  "--out", str(tmp_path / "runs"), "--strict", "--rho-b", "0.1")
    assert result.returncode != 0 and not (tmp_path / "runs").exists()


@pytest.mark.parametrize("schema", ["NATIVE_ESET_P1R_RECEIPT_V1", "NATIVE_ESET_RUN_RECEIPT_V2",
                                  "NATIVE_ESET_HIST002_GD_RECEIPT_V1"])
def test_cli_rejects_successor_authority_for_other_receipts(tmp_path, schema):
    f = tmp_path / "receipt.json"
    f.write_text(json.dumps({"schema": schema}), encoding="utf-8")
    r = _cli("verify", "--receipt", str(f), "--successor-source-root", str(tmp_path))
    assert r.returncode == 2
    assert "only for successor receipts" in json.loads(r.stdout)["message"]


def test_successor_receipt_requires_both_sources(tmp_path):
    f = tmp_path / "receipt.json"
    f.write_text(json.dumps({"schema": s.SCHEMA}), encoding="utf-8")
    r = _cli("verify", "--receipt", str(f), "--source-archive", "missing.zip")
    assert r.returncode == 2
    assert "--successor-source-root" in json.loads(r.stdout)["message"]


def test_generic_reference_runner_cannot_dispatch_successor():
    from native_eset.runner import RunSpec, InvalidRunSpec
    obj = {"schema": "NATIVE_ESET_RUN_SPEC_V1", "backend_id": s.BACKEND, "theory_id": s.THEORY,
           "model_id": "control:invalid-successor", "equation_id": "control:invalid-successor",
           "equation_source_sha256": "0" * 64, "frame": "GR_REFERENCE_FLRW", "gauge": "HOMOGENEOUS_BACKGROUND",
           "coordinate": "z", "observable": s.OBSERVABLE, "redshifts": ["0"], "parameters": {},
           "data_use": "INTERNAL_TEST", "claim_intent": "CONTROL_ONLY", "numerical_method": "ANALYTIC",
           "absolute_tolerance": "1e-8"}
    with pytest.raises(InvalidRunSpec, match="cannot execute a dedicated"):
        RunSpec(obj)


def test_status_scopes_distinct():
    status = json.loads(_cli("status").stdout)
    assert status["physical_outputs_authorized"] == []
    assert status["backend_capabilities"][s.BACKEND]["observables"] == [s.OBSERVABLE]
    assert status["backend_capabilities"][parent.BACKEND]["observables"] == [parent.OBSERVABLE]
    assert status["native_successor_scope"] == "SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_HISTORICAL_ORACLE_REPLAY"
    doctor = json.loads(_cli("doctor").stdout)
    assert doctor["native_p1r_successor_executable_registered"] is True
    assert doctor["native_p1r_successor_oracle_recovered"] is False


@pytest.fixture
def synthetic_replay(monkeypatch):
    # Synthetic receipt mechanics ONLY. No scientific source or numerical claim.
    identity = ScientificIdentity(s.THEORY, "0" * 64, "synthetic-family", "synthetic-species", "synthetic-core")
    rows = (tuple(float(j) for j in range(len(parent.COLUMNS))),) * parent.NROWS
    replay = s.SuccessorReplay(rows, {"core_contract_sha256": "a" * 64, "family_contract_sha256": "b" * 64},
                              {"test_fixture": True, "physical_provider_admitted": False}, {"fixture": "synthetic"})
    monkeypatch.setattr(s, "replay_successor", lambda *_: replay)
    return identity


def test_immutable_receipt_and_forged_claim(tmp_path, synthetic_replay):
    identity = synthetic_replay
    run = s.run_successor(None, None, identity, tmp_path)
    path = Path(run["output_dir"]) / "receipt.json"
    original = path.read_bytes()
    assert s.verify_successor_receipt(None, None, identity, path,
                                      expected_sha256=run["receipt_sha256"])["external_digest_matched"]
    with pytest.raises(FileExistsError):
        s.run_successor(None, None, identity, tmp_path)
    assert path.read_bytes() == original
    obj = json.loads(original)
    assert obj["code_sha256"] == source_tree_digest()
    obj["physical_provider_admitted"] = True
    raw = s.canonical_json(obj)
    path.write_bytes(raw)
    path.with_name("receipt.sha256").write_bytes((parent.sha(raw)+"\n").encode())
    with pytest.raises(s.SuccessorIntegrityError, match="claim firewall"):
        s.verify_successor_receipt(None, None, identity, path)


def test_rehashed_artifact_tamper_rejected(tmp_path, synthetic_replay):
    identity = synthetic_replay
    run = s.run_successor(None, None, identity, tmp_path)
    path = Path(run["output_dir"]) / "receipt.json"
    obj = json.loads(path.read_bytes())
    data = b'{"test_fixture":false}\n'
    path.with_name("acceptance.json").write_bytes(data)
    obj["output_files"]["acceptance.json"] = parent.sha(data)
    raw = s.canonical_json(obj)
    path.write_bytes(raw)
    path.with_name("receipt.sha256").write_bytes((parent.sha(raw)+"\n").encode())
    with pytest.raises(s.SuccessorIntegrityError, match="differs from fresh execution"):
        s.verify_successor_receipt(None, None, identity, path)


def test_failed_write_never_finalizes(tmp_path, synthetic_replay, monkeypatch):
    real = s.write_immutable
    def fail(path, data):
        if path.name == "acceptance.json":
            raise OSError("synthetic write failure")
        real(path, data)
    monkeypatch.setattr(s, "write_immutable", fail)
    with pytest.raises(OSError, match="synthetic write failure"):
        s.run_successor(None, None, synthetic_replay, tmp_path)
    assert not list(tmp_path.iterdir())


def test_real_identity_and_parent_substitution():
    archive, root = _sources()
    identity = s.successor_identity(archive, root)
    old = parent.frozen_identity(archive)
    assert identity != old and identity.constitutive_id != old.constitutive_id
    assert identity.content_sha256() != s.RECORDED_IDENTITY
    assert identity.parameters["rho_b_0"] == str(s.RHO_B)
    assert identity.parameters["m_chi2"] == str(s.M2)
    with pytest.raises(s.SuccessorIntegrityError, match="wrong successor scientific identity"):
        s.replay_successor(archive, root, old)
    with pytest.raises(parent.P1RIntegrityError, match="wrong frozen VC1 scientific identity"):
        parent.replay_frozen(archive, identity)
    wrong = replace(identity, parameters={**identity.parameters, "m_chi2": "0.2759152798910502"})
    with pytest.raises(s.SuccessorIntegrityError, match="wrong successor scientific identity"):
        s.replay_successor(archive, root, wrong)


def test_real_full_campaign_and_fresh_receipt(tmp_path):
    archive, root = _sources()
    identity = s.successor_identity(archive, root)
    run = s.run_successor(archive, root, identity, tmp_path)
    path = Path(run["output_dir"]) / "receipt.json"
    acceptance = json.loads(path.with_name("acceptance.json").read_bytes())
    assert len(acceptance["original_gates"]) == 31 and all(acceptance["original_gates"].values())
    assert len(acceptance["off_controls"]) == 5
    assert acceptance["rows"] == 2201 and acceptance["columns"] == 48
    assert acceptance["original_successor_oracle_comparison"] == "NOT_RUN_ORACLE_NOT_RECOVERED"
    assert acceptance["D_over_H_validation_weight"] == 0
    assert acceptance["physical_provider_admitted"] is False
    assert acceptance["downstream_authority_inherited"] is False
    verified = s.verify_successor_receipt(archive, root, identity, path, expected_sha256=run["receipt_sha256"])
    assert verified["status"] == "VERIFIED_SUCCESSOR_FRESH_SOURCE_EXECUTION_ONLY"
    assert verified["external_digest_matched"]
