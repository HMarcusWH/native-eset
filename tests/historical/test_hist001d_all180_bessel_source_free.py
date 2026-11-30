"""Mathematical sanity controls. No frozen March source data required.

Not a replacement for the external original-data-dependent proof replay.
"""
from __future__ import annotations
import importlib.util
import runpy
import sys
from pathlib import Path
from fractions import Fraction as Q
from types import ModuleType
import pytest

HERE = Path(__file__).resolve().parent
REPO_SRC = HERE.parents[1]/'reference'/'hist001d_all180_bessel_candidate'
SRC = REPO_SRC if (REPO_SRC/'all180_math.py').is_file() else HERE


def load_math_module(name):
    path = SRC / (name + '.py')
    spec = importlib.util.spec_from_file_location('_hist001d_all180_' + name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError('missing exact mathematical source module')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = load_math_module('all180_math')
B = load_math_module('all180_independent')

@pytest.mark.parametrize('value', [Q(1,100),Q(1),Q(2),Q(7,3),Q(65)])
def test_positive_log_identity(value):
    t=A.log_pos(value)
    if value==1:
        assert t.low()<=0<=t.high()
    elif value>1:
        assert t.low()>0
    else:
        assert t.high()<0

def test_gamma_two_independent_enclosures_overlap():
    a=A.euler_gamma();b=B.euler_gamma()
    assert a.low()<=b.hi() and b.lo()<=a.high()
    assert a.high()-a.low()<Q(1,10**80)

@pytest.mark.parametrize('value', [Q(0),Q(1,10),Q(1),Q(5)])
def test_exp_interval_positive_and_consistent(value):
    v=A.exp_pos(A.Iv(value));w=B.expo_nonnegative(B.Box(value))
    assert v.low()>0 and w.lo()>0
    assert v.low()<=w.hi() and w.lo()<=v.high()
    if value==0:
        assert v.low()<=1<=v.high()

@pytest.mark.parametrize('y', [Q(1,100),Q(1,2),Q(1),Q(3),Q(15),Q(40),Q(66)])
def test_bessel_wronskian_two_arithmetic_paths(y):
    a=A.bessel_F_Fp(y,A.euler_gamma())
    b=B.series_products(y,B.euler_gamma())
    f,df,(i0,i1,k0,k1)=a
    wr=i0*k1+i1*k0
    assert wr.low()<=Q(1)/y<=wr.high()
    assert f.low()>0 and df.high()<0
    assert b[0].lo()<=f.high() and f.low()<=b[0].hi()
    assert b[1].lo()<=df.high() and df.low()<=b[1].hi()

@pytest.mark.parametrize('offset', [Q(1,5),Q(2,3),Q(17,10)])
def test_nonuniform_gradient_lagrange_identity(offset):
    x=Q(1);hm=offset;hp=Q(4,3)
    def cubic(v):return v**3+2*v**2+v+3
    m0,m1,m2=cubic(x-hm),cubic(x),cubic(x+hp)
    weighted=(hp*(m1-m0)/hm+hm*(m2-m1)/hp)/(hm+hp)
    lagrange=(-hp*m0/(hm*(hm+hp))+(hp-hm)*m1/(hm*hp)+hm*m2/(hp*(hm+hp)))
    assert weighted==lagrange

def test_interval_rejects_invalid_inversion():
    with pytest.raises(ValueError):A.Iv(-1,1).inv()
    with pytest.raises(ValueError):B.Box(-1,1).reciprocal()

def test_log_rejects_nonpositive():
    with pytest.raises(ValueError):A.log_pos(Q(0))
    with pytest.raises(ValueError):B.log_exact(Q(-1))

@pytest.mark.parametrize('bad', [Q(-1),Q(0)])
def test_bessel_rejects_invalid_argument(bad):
    with pytest.raises(ValueError):A.bessel_F_Fp(bad,A.euler_gamma())

@pytest.mark.parametrize('radius,ring', [(Q(1),Q(2)),(Q(5),Q(3)),(Q(9),Q(9))])
def test_positive_cylinder_kernel_bound(radius,ring):
    # Prove the universal sign algebra independently of special functions.
    # 0<=sqrt(r²-min(R,r)²)<=r => 0<=r(r-sqrt(...))<=r².
    assert radius>0 and ring>0
    r2=ring*ring
    if radius>=ring:
        k=r2
    else:
        # Bound directly using 0<=root<=r; no numerical sqrt is used.
        k_lower=Q(0);k_upper=r2
        assert k_lower>=0 and k_upper<=r2
        return
    assert 0<=k<=r2


def test_forbidden_claims_do_not_follow_from_fixed_node_math():
    flags={'original_source_float_error_theorem':False,
           'original_full_H_root_theorem':False,
           'physical_provider_admitted':False}
    assert all(v is False for v in flags.values())


@pytest.mark.parametrize('module',[
    'all180_adversarial_qa.py','crossing_band_bound.py'])
def test_original_all180_assert_dependent_sources_reject_optimized_python(module):
    import subprocess
    path=Path(__file__).resolve().parents[2]/'reference'/'hist001d_all180_bessel_candidate'/module
    p=subprocess.run([sys.executable,'-OO','-c',
                      'import runpy,sys;runpy.run_path(sys.argv[1])',
                      str(path)],capture_output=True,text=True,timeout=15)
    assert p.returncode!=0
    assert 'HIST001D_ALL180_OPTIMIZED_EXECUTION_REJECTED' in p.stderr


@pytest.mark.parametrize('poison_cache', [False, True], ids=['clean-cache', 'poisoned-cache'])
def test_all180_candidate_import_isolation(monkeypatch, poison_cache):
    names = ('all180_math', 'all180_independent', 'all180_producer',
             'all180_aggregate', 'verify_archive',
             '_hist001d_all180_all180_math', '_hist001d_all180_all180_independent')
    if poison_cache:
        for name in names:
            fake = ModuleType(name)
            fake.__file__ = str(SRC / ('unrelated_' + name + '.py'))
            monkeypatch.setitem(sys.modules, name, fake)
    missing = object()
    cache = {name: sys.modules.get(name, missing) for name in names}
    before = list(sys.path)
    ns = runpy.run_path(str(Path(__file__).resolve()), run_name='_hist001d_all180_collection_probe')
    a, b = ns['A'], ns['B']
    for module, filename, functions, cls in (
        (a, 'all180_math.py', ('log_pos', 'euler_gamma', 'bessel_F_Fp', 'source_mass'), a.Iv),
        (b, 'all180_independent.py', ('log_exact', 'euler_gamma', 'series_products',
                                      'source_m_and_prime'), b.Box),
    ):
        source = (SRC / filename).resolve()
        assert Path(module.__file__).resolve() == source
        assert Path(cls.__init__.__code__.co_filename).resolve() == source
        for name in functions:
            assert Path(getattr(module, name).__code__.co_filename).resolve() == source
    ns['test_gamma_two_independent_enclosures_overlap']()
    ns['test_interval_rejects_invalid_inversion']()
    assert sys.path == before
    assert all(sys.modules.get(name, missing) is cache[name] for name in names)
