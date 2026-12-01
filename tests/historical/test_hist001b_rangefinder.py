"""HIST-001B narrow regression tests; nothing here grants physical admission."""
from __future__ import annotations

from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import runpy
import sys
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "research/legacy/hist001"
MODULE_FILE = ROOT / "tools/hist001b_rangefinder.py"
def _load_worker():
    old_bytecode = sys.dont_write_bytecode
    try:
        spec = importlib.util.spec_from_file_location("_hist001b_rangefinder_test_worker", MODULE_FILE)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = old_bytecode


hist = _load_worker()


def _solver_modules():
    return {name: module for name, module in sys.modules.copy().items()
            if name == "solv" or name.startswith("solv.")}


@contextmanager
def _isolated_solver_imports():
    # The archived worker owns a standalone interpreter. Within pytest, keep
    # its solver namespace, path additions and bytecode policy strictly scoped.
    saved_path = list(sys.path)
    saved_bytecode = sys.dont_write_bytecode
    saved_modules = _solver_modules()
    try:
        for name in saved_modules:
            del sys.modules[name]
        sys.dont_write_bytecode = True
        yield
    finally:
        for name in _solver_modules():
            del sys.modules[name]
        sys.modules.update(saved_modules)
        sys.path[:] = saved_path
        sys.dont_write_bytecode = saved_bytecode


@pytest.fixture(scope="module", autouse=True)
def _solver_import_scope():
    with _isolated_solver_imports():
        yield


@pytest.fixture(scope="module")
def prepared():
    from native_eset.historical.hist001_source import verify_hist001_source

    source = verify_hist001_source(SOURCE)
    assert source["frozen_files"] == 46
    assert source["archived_negative_records"] == 3
    pack = SOURCE / "swells_pack_v2"
    sys.path.insert(0, str(pack))
    return pack, hist.prepare(pack)


def test_central_source_numeric_and_exact_lens_ids(prepared):
    pack, state = prepared
    result = hist.evaluate(state, state[1].copy())
    assert tuple(state[1]["lens_id"]) == hist.LENS_IDS
    assert result["n_both_pass"] == 6
    assert result["mean_abs_radius_pull_sigma"] == pytest.approx(
        0.975973270592819, abs=1e-8
    )
    assert result["mean_abs_mass_pull_sigma"] == pytest.approx(
        0.5980326367412955, abs=1e-8
    )
    hist.check_against_original(state, state[1].copy(), pack, result)


@pytest.mark.parametrize("width", hist.WIDTHS)
def test_frozen_rng_trial_port_matches_untouched_solver(prepared, width):
    pack, state = prepared
    for trial in (0, 1):
        altered = hist.perturb(state[1], width, trial)
        fast = hist.evaluate(state, altered)
        hist.check_against_original(state, altered, pack, fast)
        assert fast["n_both_pass"] in range(7)
        assert fast["n_radius_pass"] in range(7)
        assert fast["n_mass_pass"] in range(7)


def test_known_negative_half_circularization(prepared):
    pack, state = prepared
    result = hist.check_half_projection(pack, state)
    assert result["n_both_pass"] == 2
    assert result["n_radius_pass"] == 2
    assert result["n_mass_pass"] == 5
    assert result["mean_abs_radius_pull_sigma"] == pytest.approx(
        5.582136435311303, abs=1e-8
    )


def test_smoke_is_explicitly_not_an_independent_full_replay(tmp_path):
    result = hist.replay(
        SOURCE, tmp_path / "smoke", trials=3, smoke=True,
    )
    assert result["status"] == "HIST001B_SMOKE_ONLY_NOT_REEXECUTED"
    assert result["empirical_validation"] == "NOT_ESTABLISHED"
    assert result["physical_provider_admitted"] is False
    assert result["archived_reference_is_new_output"] is False
    assert [x["n_trials"] for x in result["results"]] == [3]
    assert (tmp_path / "smoke/audit.json").exists()
    assert json.loads((tmp_path / "smoke/audit.json").read_text()) == result


def test_invalid_mode_fails_before_output_directory(tmp_path):
    with pytest.raises(ValueError, match="exactly 1000"):
        hist.replay(SOURCE, tmp_path / "not-created", trials=2)
    assert not (tmp_path / "not-created").exists()
    with pytest.raises(ValueError, match="smoke limit"):
        hist.replay(SOURCE, tmp_path / "not-created", trials=100, smoke=True)
    assert not (tmp_path / "not-created").exists()


def test_refuse_output_overlap_and_overwrite(prepared, tmp_path):
    with pytest.raises(ValueError, match="new and disjoint"):
        hist.replay(SOURCE, SOURCE / "subdir", trials=2, smoke=True)
    (tmp_path / "exists").mkdir()
    with pytest.raises(ValueError, match="new and disjoint"):
        hist.replay(SOURCE, tmp_path / "exists", trials=2, smoke=True)


def test_duplicate_or_reordered_lens_identity_rejected(prepared):
    _, state = prepared
    altered = state[1].copy()
    altered.loc[0, "lens_id"] = altered.loc[1, "lens_id"]
    with pytest.raises(ValueError, match="wrong Set A"):
        hist.evaluate(state, altered)


def test_physical_outputs_and_current_native_remain_blocked():
    from native_eset.capabilities import CAPABILITIES, UnsupportedCapability, require_capability
    cap = CAPABILITIES["native-v1.7.2-one-map"]
    assert cap.executable is True
    assert cap.theory_id == "NATIVE_ESET_V172"
    assert cap.observables == ("p1r_frozen_internal_background_regression",)
    assert cap.model_role == "P1R_INTERNAL_BACKGROUND_REGRESSION_ONLY_NOT_PHYSICAL_PROVIDER"
    assert require_capability(cap.backend_id, cap.theory_id, cap.observables[0]) is cap
    for observable in ("E_of_z", "CMB_TT", "growth", "lensing", "Weyl", "ISW", "rd"):
        with pytest.raises(UnsupportedCapability):
            require_capability(cap.backend_id, cap.theory_id, observable)
    with pytest.raises(UnsupportedCapability):
        require_capability(cap.backend_id, "HISTORICAL_ESET3_4", cap.observables[0])
    assert "CMB_TT" not in CAPABILITIES[
        "legacy-hist001-j2141-seta"
    ].observables


@pytest.mark.parametrize("poison_cache", [False, True], ids=["clean-cache", "poisoned-cache"])
def test_rangefinder_import_scope_preserves_state(monkeypatch, poison_cache):
    from native_eset.historical.hist001_source import verify_hist001_source

    if poison_cache:
        for name in ("solv", "solv.run_setA_port_cand", "hist001b_rangefinder",
                     "_hist001b_rangefinder_test_worker"):
            fake = ModuleType(name)
            fake.__file__ = str(ROOT / "unrelated_solver.py")
            monkeypatch.setitem(sys.modules, name, fake)
    names = ("hist001b_rangefinder", "_hist001b_rangefinder_test_worker")
    missing = object()
    cached = {name: sys.modules.get(name, missing) for name in names}
    saved_modules = _solver_modules()
    saved_path = list(sys.path)
    saved_bytecode = sys.dont_write_bytecode

    ns = runpy.run_path(str(Path(__file__).resolve()), run_name="_hist001b_collection_probe")
    assert Path(ns["hist"].__file__).resolve() == MODULE_FILE.resolve()
    assert sys.path == saved_path
    assert sys.dont_write_bytecode is saved_bytecode
    assert all(sys.modules.get(name, missing) is value for name, value in cached.items())

    with _isolated_solver_imports():
        assert not _solver_modules()
        verified = verify_hist001_source(SOURCE)
        assert verified["frozen_files"] == 46
        pack = SOURCE / "swells_pack_v2"
        sys.path.insert(0, str(pack))
        state = ns["hist"].prepare(pack)
        assert Path(state[0].__file__).resolve() == (
            pack / "solv/run_setA_port_cand.py"
        ).resolve()
        assert tuple(state[1]["lens_id"]) == hist.LENS_IDS

    assert sys.path == saved_path
    assert sys.dont_write_bytecode is saved_bytecode
    assert set(_solver_modules()) == set(saved_modules)
    assert all(sys.modules[name] is value for name, value in saved_modules.items())
    assert all(sys.modules.get(name, missing) is value for name, value in cached.items())
    verify_hist001_source(SOURCE)
