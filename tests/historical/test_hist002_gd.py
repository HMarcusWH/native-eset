"""Public contracts plus an optional exact external-source replay (not public CI evidence)."""
from pathlib import Path
import builtins
import csv
import io
import os
import shutil

import pytest

from native_eset.capabilities import CAPABILITIES, UnsupportedCapability, require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes
from native_eset.historical import hist002_gd as gd
from native_eset.serialization import strict_loads


def toy_rows():
    return [tuple(float(i + j) for j in range(len(gd.COLUMNS))) for i in range(gd.ROWS)]


def test_scope_and_fixed_spec():
    cap = require_capability(gd.BACKEND, gd.THEORY, gd.OBSERVABLE)
    assert cap.observables == (gd.OBSERVABLE,)
    assert CAPABILITIES["native-v1.7.2-one-map"].observables == ("p1r_frozen_internal_background_regression",)
    assert not CAPABILITIES["legacy-june-eset3-4"].executable
    spec = gd.run_spec()
    spec["parameters"]["K0"] = "2"
    spec["source_lock"].clear()
    assert gd.run_spec()["parameters"]["K0"] == "1.0"
    assert len(gd.source_lock()) == 6
    assert gd.run_spec()["data_use"] == "REGRESSION"
    assert gd.run_spec()["claim_intent"] == "REGRESSION_ONLY"
    with pytest.raises(TypeError):
        gd.SOURCE_PINS["forged"] = (1, "a"*64)


@pytest.mark.parametrize("theory,observable", [("NATIVE_ESET_V172", gd.OBSERVABLE),
    (gd.THEORY, "E_of_z"), (gd.THEORY, "Weyl"), (gd.THEORY, "full_cosmology")])
def test_cross_model_claim_rejected(theory, observable):
    with pytest.raises(UnsupportedCapability):
        require_capability(gd.BACKEND, theory, observable)


def test_missing_or_changed_notebook_is_not_executed(tmp_path):
    with pytest.raises(ValueError):
        gd.load_sources(tmp_path)
    raw = b"x" * gd.SOURCE_PINS[gd.STEM + ".ipynb"][0]
    (tmp_path / (gd.STEM + ".ipynb")).write_bytes(raw)
    with pytest.raises(ValueError, match="unapproved G-D source bytes"):
        gd.load_sources(tmp_path)
    with pytest.raises(ValueError, match="unapproved executable notebook"):
        gd.execute_original({gd.STEM + ".ipynb": b'{"cells": []}'})


@pytest.mark.parametrize("defect", ["header", "truncated", "extra_row", "extra_column", "nonfinite"])
def test_strict_csv(defect):
    rows = toy_rows()
    cols = list(gd.COLUMNS)
    if defect == "header":
        cols[1] = cols[0]
    elif defect == "truncated":
        rows.pop()
    elif defect == "extra_row":
        rows.append(rows[-1])
    elif defect == "extra_column":
        rows[0] += (0.0,)
    elif defect == "nonfinite":
        rows[0] = (float("nan"),) + rows[0][1:]
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(cols)
    writer.writerows(rows)
    with pytest.raises(ValueError):
        gd.parse_table(out.getvalue().encode())


def test_full_row_comparison_and_independent_gate():
    rows = toy_rows()
    copy = gd.parse_table(gd.table_bytes(rows))
    assert gd.compare_rows(rows, copy)["binary64_hex_equal_cells"] == 12020
    copy[-1] = copy[-1][:-1] + (copy[-1][-1] + 1.0,)
    with pytest.raises(ValueError, match="600:abs_R_z"):
        gd.compare_rows(rows, copy)
    with pytest.raises(ValueError, match="wrong frozen N grid"):
        gd.audit_rows(rows)


def test_output_inside_source_refused(tmp_path):
    with pytest.raises(ValueError, match="output must not be inside"):
        gd.LegacyGDBackend().run(source_root=tmp_path, output_root=tmp_path / "out")
    assert list(tmp_path.iterdir()) == []


def test_original_source_optional(tmp_path):
    source = os.environ.get("ESET_HIST002_GD_SOURCE_ROOT")
    if not source:
        pytest.skip("exact external HIST-002-GD source/oracle not supplied; original replay NOT_RUN")
    sources = gd.load_sources(source)
    real_import = builtins.__import__

    def without_pandas(name, *args, **kwargs):
        if name == "pandas":
            raise ModuleNotFoundError("test dependency unavailable")
        return real_import(name, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(builtins, "__import__", without_pandas)
        with pytest.raises(ValueError, match="numerical dependencies unavailable"):
            gd.LegacyGDBackend().run(source_root=source, output_root=tmp_path / "missing_dependency")
    assert not (tmp_path / "missing_dependency").exists()
    run = gd.LegacyGDBackend().run(source_root=source, output_root=tmp_path / "out")
    folder = Path(run["output_dir"])
    path = folder / "receipt.json"
    verified = gd.verify_gd_receipt(path, source_root=source, expected_sha256=run["receipt_sha256"])
    assert verified["replay_comparison"]["cells_compared"] == 12020
    assert not verified["physical_provider_admitted"]
    with pytest.raises(FileExistsError):
        gd.LegacyGDBackend().run(source_root=source, output_root=tmp_path / "out")
    original = path.read_bytes()
    side = folder / "receipt.sha256"
    trajectory = folder / "trajectory.csv"
    table = trajectory.read_bytes()
    for key, value in (("physical_provider_admitted", True), ("physical_outputs_authorized", ["Weyl"]),
                       ("empirical_validation", "ESTABLISHED"), ("native_v172_equivalence_proved", True),
                       ("scientific_authority_promoted", True), ("code_sha256", "a"*64)):
        record = strict_loads(original)
        record[key] = value
        raw = canonical_json(record)
        path.write_bytes(raw)
        side.write_text(digest_bytes(raw) + "\n", encoding="ascii")
        with pytest.raises(ValueError):
            gd.verify_gd_receipt(path, source_root=source)
    # Self-rehash a changed output (including its receipt inventory digest).
    rows = gd.parse_table(table)
    rows[300] = rows[300][:-1] + (1.0,)
    changed = gd.table_bytes(rows)
    trajectory.write_bytes(changed)
    record = strict_loads(original)
    record["output_files"]["trajectory.csv"] = digest_bytes(changed)
    raw = canonical_json(record)
    path.write_bytes(raw)
    side.write_text(digest_bytes(raw) + "\n", encoding="ascii")
    with pytest.raises(ValueError):
        gd.verify_gd_receipt(path, source_root=source)
    trajectory.write_bytes(table)
    path.write_bytes(original)
    side.write_bytes((run["receipt_sha256"] + "\n").encode("ascii"))
    # Missing or modified source cannot be replaced by a self-consistent run receipt.
    copy = tmp_path / "source"
    copy.mkdir()
    for name in gd.SOURCE_PINS:
        shutil.copyfile(Path(source) / name, copy / name)
    target = copy / (gd.STEM + ".csv")
    data = target.read_bytes()
    target.write_bytes(data[:-1] + b" ")
    with pytest.raises(ValueError):
        gd.verify_gd_receipt(path, source_root=copy)
    assert gd.load_sources(source) == sources
    assert path.read_bytes() == original
