"""CTRL-001 source and receipt contracts. Synthetic arrays are not CLASS outputs."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

import pytest

from native_eset.backends import class_reference as c
from native_eset.capabilities import require_capability, UnsupportedCapability
from native_eset.evidence.receipts import source_tree_digest, digest_bytes


def _tar(entries):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode="w",format=tarfile.PAX_FORMAT) as f:
        for name,value,kind,mode in entries:
            info=tarfile.TarInfo(name);info.mode=mode;info.type=kind
            if kind==tarfile.REGTYPE:
                info.size=len(value);f.addfile(info,io.BytesIO(value))
            else:
                info.linkname="target" if kind==tarfile.SYMTYPE else ""
                f.addfile(info)
    return out.getvalue()


def test_scope_and_fixed_presets():
    assert require_capability(c.BACKEND,c.THEORY,c.OBSERVABLE).model_role==c.CLAIM
    with pytest.raises(UnsupportedCapability):require_capability(c.BACKEND,"NATIVE_ESET_V172",c.OBSERVABLE)
    with pytest.raises(UnsupportedCapability):require_capability(c.BACKEND,c.THEORY,"CMB_TT")
    with pytest.raises(c.ClassReferenceIntegrityError):c.input_bytes("arbitrary","primary")
    with pytest.raises(c.ClassReferenceIntegrityError):c.class_reference_run({"H0":70})
    assert b"Omega_b = 0.05\n" in c.input_bytes("parent-density","primary")
    assert c.input_bytes("parent-density","primary")!=c.input_bytes("successor-density","primary")


def test_git_tree_actual_known_identity():
    files={"a.txt":(b"hello\n","100644"),"dir/b":(b"world\n","100755")}
    # Independently calculated with `git add` and `git write-tree` on these two exact blobs.
    assert c.git_tree_sha(files)=="b61927b8d83b6a8d3607f2ab84eefaabe203c7fe"
    assert c.git_tree_sha({**files,"dir/b":(b"world\n","100644")})!=c.git_tree_sha(files)
    assert c.git_tree_sha({**files,"a.txt":(b"hello!\n","100644")})!=c.git_tree_sha(files)


@pytest.mark.parametrize("name",["../evil","/evil","a\\b","C:/a","a//b","a/./b",".git/config"])
def test_unsafe_tar_names(name):
    with pytest.raises(ValueError):c._tar_members(_tar([(name,b"x",tarfile.REGTYPE,0o644)]))


def test_tar_rejects_symlink_duplicate_and_wrong_tree(tmp_path,monkeypatch):
    with pytest.raises(c.ClassReferenceIntegrityError,match="regular files"):
        c._tar_members(_tar([("a",b"",tarfile.SYMTYPE,0o777)]))
    e=("a",b"x",tarfile.REGTYPE,0o644)
    with pytest.raises(c.ClassReferenceIntegrityError,match="duplicate"):
        c._tar_members(_tar([e,e]))
    f=tmp_path/"source.tar";f.write_bytes(_tar([e]))
    with pytest.raises(c.ClassReferenceIntegrityError,match="inventory"):
        c.read_sources(f)
    monkeypatch.setattr(c,"SOURCE_COUNT",1);monkeypatch.setattr(c,"SOURCE_BYTES",1)
    with pytest.raises(c.ClassReferenceIntegrityError,match="tree mismatch"):
        c.read_sources(f)


def test_tar_valid_modes_and_directory():
    raw=_tar([("dir",b"",tarfile.DIRTYPE,0o755),("dir/a",b"x",tarfile.REGTYPE,0o775)])
    assert c._tar_members(raw)=={"dir/a":(b"x","100755")}


def _raw(titles,rows,header=""):
    return (header+"# "+"  ".join(f"{i}:{v}" for i,v in enumerate(titles,1))+"\n"+"".join(" ".join(format(v,".17g") for v in row)+"\n" for row in rows)).encode("ascii")


@pytest.mark.parametrize("raw",[b"1 2\n3 4\n",b"# 1:x 3:y\n1 2\n3 4\n",b"# 1:x 2:y\n1 nan\n3 4\n",b"# 1:x 2:y\n1 2 3\n3 4\n"])
def test_malformed_table(raw):
    with pytest.raises(ValueError):c._table(raw,("x","y"))


def _synthetic_outputs(preset):
    """Finite analytic fixture only; exercises the output checker, not solver code."""
    g,u,m,l=c.analytic_omegas(preset);h0=c.H0*1000/c.C
    z=(10000.,9.,5.,2.,1.,.5,.1,0.)
    background=[]
    for q in z:
        h=c._H(q,preset);dc=1e4 if q>10 else c._distance(q,preset)
        background.append((q,h,dc,dc/(1+q),dc*(1+q),h0*h0*g*(1+q)**4,h0*h0*c.PRESETS[preset]*(1+q)**3,h0*h0*c.OMEGA_CDM*(1+q)**3,h0*h0*u*(1+q)**4,h0*h0*l,h*h,h*h,1/(1+q),.5))
    bg=_raw(("z","H [1/Mpc]","comov. dist.","ang.diam.dist.","lum. dist.","(.)rho_g","(.)rho_b","(.)rho_cdm","(.)rho_ur","(.)rho_lambda","(.)rho_crit","(.)rho_tot","gr.fac. D","gr.fac. f"),background)
    th=_raw(("scale factor a","z","conf. time [Mpc]","x_e","kappa' [Mpc^-1]","exp(-kappa)","g [Mpc^-1]","Tb [K]"),[(1/(1+q),q,ct,.1,kap,ek,kap*ek,10.) for q,ct,kap,ek in ((0,2000,0,1),(500,1500,0,.99),(1100,1000,.02,.1),(1500,500,0,0),(2000,0,0,0))])
    cl=_raw(("l","TT","EE","TE","BB","phiphi"),[(i,1e-10,1e-12,1e-12,0,1e-9) for i in range(2,c.LMAX+1)],"# dimensionless total [l(l+1)/2pi] C_l's\n")
    out={}
    for label in ("primary","refined"):
        out.update({label+"_background.dat":bg,label+"_thermodynamics.dat":th,label+"_cl.dat":cl,label+"_cl_lensed.dat":cl,label+"_parameters.ini":b"# Obtained with CLASS v3.3.4\n",label+"_unused_parameters":b"# none\n"})
        for i in (0,1):
            out[f"{label}_z{i+1}_pk.dat"]=_raw(("k (h/Mpc)","P (Mpc/h)^3"),[(10**(-4+j/20),10**(-4+j/20)*(2-i)) for j in range(81)],f"# Matter power spectrum P(k) at redshift z={i}\n")
    return out


def test_analytic_output_gates_and_nonfinite_rejection():
    out=_synthetic_outputs("parent-density")
    a=c._audit_outputs(out,"primary","parent-density")
    assert all(a["gates"].values()) and a["visibility_peak_z"]==1100
    assert max(v for d in c._precision(out).values() for v in d.values())<1e-12
    assert not c._audit_outputs(out,"primary","successor-density")["gates"]["ANALYTIC_FLRW_H"]


def cli(*args):
    return subprocess.run([sys.executable,"-m","native_eset",*args],capture_output=True,text=True)


def test_cli_missing_source_and_other_receipt_options(tmp_path):
    r=cli("class-reference","--class-source-tar",str(tmp_path/"absent.tar"),"--class-preset","parent-density","--strict","--out",str(tmp_path/"out"))
    assert r.returncode==2 and json.loads(r.stdout)["status"]=="FAIL_CLOSED" and not (tmp_path/"out").exists()
    f=tmp_path/"receipt.json";f.write_text('{"schema":"NATIVE_ESET_RUN_RECEIPT_V2"}')
    r=cli("verify","--receipt",str(f),"--class-preset","parent-density")
    assert r.returncode==2 and "only for CLASS" in json.loads(r.stdout)["message"]


@pytest.fixture
def fake_replay(monkeypatch):
    def run(source,preset):
        metadata = c.reference_metadata(preset)
        files = {n:b"synthetic\n" for n in c.ARTIFACTS-{"run_spec.json","receipt.json","receipt.sha256"}}
        files["audit.json"] = c.canonical_json(metadata)
        return {"schema":c.SPEC_SCHEMA,**metadata}, files, {"fixture":"synthetic"}, "FAIL_EXTERNAL_CLASS_REFERENCE_GATE"
    monkeypatch.setattr(c,"replay_class",run)


def test_receipt_requires_external_digest_and_retains_failure(tmp_path,fake_replay):
    r=c.run_class(None,"parent-density",tmp_path);f=Path(r["output_dir"])/"receipt.json"
    assert r["status"].startswith("FAIL_")
    with pytest.raises(c.ClassReferenceIntegrityError,match="external CLASS"):
        c.verify_class_receipt(None,"parent-density",f)
    v=c.verify_class_receipt(None,"parent-density",f,expected_sha256=r["receipt_sha256"])
    assert v["campaign_status"]==r["status"] and v["physical_provider_admitted"] is False
    assert json.loads(f.read_bytes())["code_sha256"]==source_tree_digest()
    with pytest.raises(FileExistsError):c.run_class(None,"parent-density",tmp_path)
    with pytest.raises(c.ClassReferenceIntegrityError,match="differ from fresh fixed reference metadata"):
        c.verify_class_receipt(None,"successor-density",f,expected_sha256=r["receipt_sha256"])


def test_resealed_forgery_rejected(tmp_path,fake_replay):
    r=c.run_class(None,"parent-density",tmp_path);f=Path(r["output_dir"])/"receipt.json"
    rec=json.loads(f.read_bytes());rec["physical_provider_admitted"]=True
    raw=c.canonical_json(rec);h=digest_bytes(raw);f.write_bytes(raw);f.with_name("receipt.sha256").write_bytes((h+"\n").encode())
    with pytest.raises(c.ClassReferenceIntegrityError,match="claim firewall"):
        c.verify_class_receipt(None,"parent-density",f,expected_sha256=h)
