"""Receipt-bound source-native metadata; fixture bytes are not CLASS outputs."""
import json
from pathlib import Path

import pytest

from native_eset.backends import class_reference as c
from native_eset.evidence.receipts import digest_bytes


@pytest.fixture
def fake_replay(monkeypatch):
    def replay(source, preset):
        metadata = c.reference_metadata(preset)
        files = {n: b"synthetic\n" for n in c.ARTIFACTS - {"run_spec.json", "receipt.json", "receipt.sha256"}}
        files["audit.json"] = c.canonical_json(metadata)
        return {"schema": c.SPEC_SCHEMA, **metadata}, files, {"fixture": "synthetic"}, "FAIL_EXTERNAL_CLASS_REFERENCE_GATE"
    monkeypatch.setattr(c, "replay_class", replay)


@pytest.mark.parametrize("preset", ["parent-density", "successor-density"])
def test_fixed_metadata_in_every_generated_record(tmp_path, fake_replay, preset):
    result = c.run_class(None, preset, tmp_path)
    folder = Path(result["output_dir"])
    verified = c.verify_class_receipt(None, preset, folder / "receipt.json", expected_sha256=result["receipt_sha256"])
    records = [result, verified] + [json.loads((folder / n).read_bytes()) for n in ("run_spec.json", "audit.json", "receipt.json")]
    for record in records:
        assert record["scope"] == "EXTERNAL_REFERENCE_CONTROL_ONLY"
        assert record["claim_boundary"] == "EXTERNAL_CLASS_GR_REFERENCE_ONLY_NOT_ESET_PROVIDER"
        assert record["frame"] == "GR_REFERENCE_FLRW"
        assert record["model_id"] == "control:class-v3.3.4:" + preset
        assert record["theory_id"] == "GR_LCDM_REFERENCE"
        assert record["gauge"]["background"] == "NOT_APPLICABLE_BACKGROUND"
        assert record["gauge"]["perturbation_evolution"] == "SYNCHRONOUS"
        assert record["gauge"]["linear_matter_power"] == "GAUGE_INVARIANT_COMOVING_MATTER_DENSITY"
        assert record["coordinate"]["background"] == "redshift"
        assert record["coordinate"]["cmb_spectra"] == "multipole_ell"
        assert record["units"]["background_H"] == "1/Mpc (H/c)"
        assert record["units"]["matter_power"] == "(Mpc/h)^3"
        assert record["units"]["thermodynamics_visibility"] == "per conformal Mpc"
        assert record["commit"] == c.COMMIT and record["tree"] == c.TREE
    assert result["status"].startswith("FAIL_")
    assert verified["physical_provider_admitted"] is False


@pytest.mark.parametrize("name", ["run_spec.json", "audit.json", "receipt.json"])
@pytest.mark.parametrize("field", ["scope", "frame", "gauge", "coordinate", "units", "model_id"])
def test_resealed_missing_or_forged_metadata_fails_before_replay(tmp_path, fake_replay, monkeypatch, name, field):
    result = c.run_class(None, "parent-density", tmp_path)
    folder = Path(result["output_dir"])
    path = folder / name
    data = json.loads(path.read_bytes())
    data.pop(field)
    raw = c.canonical_json(data)
    path.write_bytes(raw)
    receipt_path = folder / "receipt.json"
    receipt = json.loads(receipt_path.read_bytes())
    if name != "receipt.json":
        receipt["output_files"][name] = digest_bytes(raw)
        if name == "run_spec.json":
            receipt["spec_sha256"] = digest_bytes(raw)
    receipt_raw = c.canonical_json(receipt)
    digest = digest_bytes(receipt_raw)
    receipt_path.write_bytes(receipt_raw)
    (folder / "receipt.sha256").write_bytes((digest + "\n").encode("ascii"))

    def forbidden(*args, **kwargs):
        pytest.fail("invalid metadata reached fresh numerical execution")

    monkeypatch.setattr(c, "replay_class", forbidden)
    with pytest.raises(c.ClassReferenceIntegrityError, match="control scope/conventions"):
        c.verify_class_receipt(None, "parent-density", receipt_path, expected_sha256=digest)


def test_invalid_preset_and_no_metadata_alias():
    with pytest.raises(c.ClassReferenceIntegrityError, match="unknown fixed"):
        c.reference_metadata("arbitrary")
    first = c.reference_metadata("parent-density")
    first["gauge"]["perturbation_evolution"] = "NEWTONIAN"
    second = c.reference_metadata("parent-density")
    assert second["gauge"]["perturbation_evolution"] == "SYNCHRONOUS"
    assert second["model_id"] != c.reference_metadata("successor-density")["model_id"]
