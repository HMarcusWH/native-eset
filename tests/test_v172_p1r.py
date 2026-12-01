from dataclasses import replace
import json
import os
import subprocess
import sys
from pathlib import Path
import pytest
from native_eset.backends import v172 as p1r
from native_eset.capabilities import CAPABILITIES, UnsupportedCapability, require_capability
from native_eset.evidence.receipts import source_tree_digest


def source():
    raw=os.environ.get('ESET_VC1_SOURCE_ARCHIVE')
    if not raw:pytest.skip('protected original VC1 archive not supplied; NOT_RUN')
    return Path(raw)


def test_missing_source(tmp_path):
    with pytest.raises(p1r.P1RIntegrityError):p1r.read_sources(tmp_path/'missing.zip')


def test_same_size_wrong_source(tmp_path):
    f=tmp_path/'wrong.zip';f.write_bytes(b'0'*p1r.ARCHIVE_BYTES)
    with pytest.raises(p1r.P1RIntegrityError,match='SHA mismatch'):p1r.read_sources(f)


def test_symlink_source(tmp_path):
    f=tmp_path/'f';f.write_bytes(b'x');s=tmp_path/'s'
    try:
        s.symlink_to(f)
    except OSError:
        pytest.skip('symlink creation unavailable on this platform')
    with pytest.raises(p1r.P1RIntegrityError,match='regular'):p1r.read_sources(s)


@pytest.mark.parametrize('bad',[b'wrong\n',(','.join(p1r.COLUMNS)+'\n1\n').encode(),(','.join(p1r.COLUMNS)+'\n'+','.join(['nan']*48)+'\n').encode()])
def test_table_fail_closed(bad):
    with pytest.raises(p1r.P1RIntegrityError):p1r._table(bad)


def test_comparison_rejects_bad_data():
    rows=[tuple(float(j) for j in range(48))]*2201
    assert p1r.compare_rows(rows,rows)['binary64_hex_equal_cells']==105648
    a=list(rows);a[-1]=a[-1][:-1]+(100.,)
    with pytest.raises(p1r.P1RIntegrityError):p1r.compare_rows(a,rows)


@pytest.mark.parametrize('changed',[{'theory_id':'HISTORICAL_VARIABLE_F'},{'enabled_modules':('BASE','MEM','DM-A')},{'parameters':{'rho_b_0':'0.13264757549'}},{'equation_source_sha256':'0'*64}])
def test_wrong_scientific_identity(changed):
    archive=source();identity=p1r.frozen_identity(archive)
    with pytest.raises(p1r.P1RIntegrityError,match='identity'):p1r.replay_frozen(archive,replace(identity,**changed))


def test_native_backend_full_replay():
    archive=source();identity=p1r.frozen_identity(archive);r=p1r.replay_frozen(archive,identity)
    assert r.comparison['cells_compared']==105648
    assert r.comparison['max_scaled_difference']<=1
    assert r.independent_residuals['entropy_current_correction_fraction_max']<0.05
    assert r.independent_residuals['constraint_derivative_h']<1e-10
    assert r.independent_residuals['total_continuity_from_constraint']<1e-10
    out=p1r.NativeV172Backend().solve(identity,source_archive=archive)
    assert out.internal_only and out.source_identity==p1r.CANDIDATE and len(out.normalized_hubble)==2201
    assert out.metadata['physical_provider_admitted']=='false' and out.metadata['full_original_acceptance_in_this_call']=='NOT_RUN'


def test_receipt_replay_and_self_rehashed_claim(tmp_path):
    archive=source();identity=p1r.frozen_identity(archive);run=p1r.run_frozen(archive,identity,tmp_path)
    path=Path(run['output_dir'])/'receipt.json';orig=path.read_bytes()
    assert p1r.verify_p1r_receipt(archive,identity,path,expected_sha256=run['receipt_sha256'])['external_digest_matched']
    obj=json.loads(orig)
    assert obj['code_sha256']==source_tree_digest()
    assert obj['output_files']['run_spec.json']==p1r.sha(path.with_name('run_spec.json').read_bytes())
    assert obj['full_original_acceptance_in_this_call']=='NOT_RUN'
    with pytest.raises(FileExistsError):p1r.run_frozen(archive,identity,tmp_path)
    obj=json.loads(orig);obj['physical_provider_admitted']=True;raw=p1r.canonical(obj)
    path.write_bytes(raw);path.with_name('receipt.sha256').write_bytes((p1r.sha(raw)+'\n').encode())
    with pytest.raises(p1r.P1RIntegrityError,match='receipt identity'):p1r.verify_p1r_receipt(archive,identity,path)


def test_scope_and_explicit_source():
    cap=require_capability(p1r.BACKEND,p1r.THEORY,p1r.OBSERVABLE)
    assert cap.observables==(p1r.OBSERVABLE,)
    assert not CAPABILITIES['legacy-june-eset3-4'].executable
    for theory,observable in ((p1r.THEORY,'E_of_z'),(p1r.THEORY,'full_cosmology'),('HISTORICAL_VARIABLE_F',p1r.OBSERVABLE)):
        with pytest.raises(UnsupportedCapability):require_capability(p1r.BACKEND,theory,observable)
    with pytest.raises(p1r.P1RIntegrityError,match='explicit exact external'):
        p1r.NativeV172Backend().solve(None)


def test_cli_missing_source_fail_closed(tmp_path):
    out=tmp_path/'runs'
    result=subprocess.run([sys.executable,'-m','native_eset','native','p1r','--strict',
        '--source-archive',str(tmp_path/'missing.zip'),'--out',str(out)],capture_output=True,text=True)
    assert result.returncode==2 and not out.exists()
    r=json.loads(result.stdout)
    assert r['status']=='FAIL_CLOSED' and r['failure_category']=='INTEGRITY_FAILURE'


def test_off_state_recovery_controls():
    r=p1r.audit_off_controls(source())
    assert set(r['controls'])=={'MEM_OFF','SHEAR_OFF','SCALAR_OFF','MATERIAL_OFF','GR_OFF'}
    assert all(v['status']=='PASS' and v['rows']==2201 for v in r['controls'].values())
    assert r['scope']=='HOMOGENEOUS_FIXED_OFF_CONTROLS_ONLY_NOT_PHYSICAL_PROVIDER'


def test_generic_reference_runner_cannot_dispatch_native():
    from native_eset.runner import RunSpec, InvalidRunSpec
    obj={"schema":"NATIVE_ESET_RUN_SPEC_V1","backend_id":p1r.BACKEND,"theory_id":p1r.THEORY,
         "model_id":"control:invalid-native","equation_id":"control:invalid-native","equation_source_sha256":"0"*64,
         "frame":"GR_REFERENCE_FLRW","gauge":"HOMOGENEOUS_BACKGROUND","coordinate":"z","observable":p1r.OBSERVABLE,
         "redshifts":["0"],"parameters":{},"data_use":"INTERNAL_TEST","claim_intent":"CONTROL_ONLY",
         "numerical_method":"ANALYTIC","absolute_tolerance":"1e-8"}
    with pytest.raises(InvalidRunSpec,match="cannot execute a dedicated"):
        RunSpec(obj)
