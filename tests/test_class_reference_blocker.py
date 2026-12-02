"""The implemented CLASS reference still rejects unlocked inputs before replay."""
import pytest
from native_eset.backends import class_reference as c


@pytest.mark.parametrize(("parameters", "supply_source"), [
    ({"h": 0.7}, False),
    ({"h": 0.7}, True),
    ({"preset": "parent-density"}, False),
    ({"preset": "successor-density"}, False),
    ({"preset": "parent-density", "h": 0.7}, True),
])
def test_class_reference_rejects_unlocked_inputs(parameters, supply_source, tmp_path, monkeypatch):
    def forbidden_replay(*args, **kwargs):
        pytest.fail("unlocked CLASS input reached replay")

    monkeypatch.setattr(c, "replay_class", forbidden_replay)
    source_tar = tmp_path / "unverified.tar" if supply_source else None
    if source_tar is not None:
        source_tar.write_bytes(b"not a verified source archive")
    with pytest.raises(c.ClassReferenceIntegrityError, match="explicit fixed preset and pinned external CLASS source tar required"):
        c.class_reference_run(parameters, source_tar=source_tar)


def test_class_reference_rejects_unknown_preset(tmp_path):
    with pytest.raises(c.ClassReferenceIntegrityError, match="unknown fixed CLASS reference preset"):
        c.class_reference_run({"preset": "unapproved"}, source_tar=tmp_path / "absent.tar")
