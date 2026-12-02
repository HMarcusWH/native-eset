"""Pinned unmodified CLASS GR controls. Never a Native ESET provider.

Only an externally supplied git archive of the approved upstream tree is executed.
No network acquisition, parameter fitting, or substitution of synthetic spectra.
"""
from __future__ import annotations

import bisect
import hashlib
import io
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
from types import MappingProxyType

from native_eset.capabilities import require_capability
from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.serialization import require_relative_path, require_sha256, resolve_regular_file, strict_loads

BACKEND = "external-class-v3.3.4-reference"
THEORY = "GR_LCDM_REFERENCE"
OBSERVABLE = "class_gr_reference_background_thermodynamics_spectra"
CLAIM = "EXTERNAL_CLASS_GR_REFERENCE_ONLY_NOT_ESET_PROVIDER"
CONTROL_SCOPE = "EXTERNAL_REFERENCE_CONTROL_ONLY"
SCHEMA = "NATIVE_ESET_CLASS_REFERENCE_RECEIPT_V2"
SPEC_SCHEMA = "NATIVE_ESET_CLASS_REFERENCE_RUN_SPEC_V2"
UPSTREAM = "https://github.com/lesgourg/class_public"
COMMIT = "e85808324f51fc694d12e3ed7439552a3c3f9540"
TREE = "7b82d7154267ff90d5208e3f49915086d27ce642"
SOURCE_COUNT, SOURCE_BYTES = 284, 20531481
MAX_TAR_BYTES = 32_000_000
MAX_FILE_BYTES = 32_000_000
# Constants as used in pinned CLASS include/background.h and source/input.c.
C = 2.99792458e8
G = 6.67428e-11
MPC_M = 3.085677581282e22
KB = 1.3806504e-23
HP = 6.62606896e-34
H0 = 70.3367952334475
TCMB, NUR, YHE = 2.7255, 3.046, .245
OMEGA_CDM = .25
PRESETS = MappingProxyType({"parent-density": .05, "successor-density": .13264757549/3})
LMAX = 600
# New finite engineering checks; not historical or experimental tolerances.
H_TOL, DIST_TOL, VIS_TOL, SPECTRA_TOL = 1e-6, 3e-5, .02, .05
SUFFIXES = ("background.dat", "thermodynamics.dat", "cl.dat", "cl_lensed.dat", "z1_pk.dat", "z2_pk.dat", "parameters.ini", "unused_parameters")
OUTPUTS = frozenset(f"{p}_{n}" for p in ("primary", "refined") for n in SUFFIXES)
ARTIFACTS = OUTPUTS | {"run_spec.json", "source_inventory.json", "primary_input.ini", "refined_input.ini", "audit.json", "receipt.json", "receipt.sha256"}
COL_HEADER = re.compile(r"(?<!\S)(\d+):\s*")


class ClassReferenceIntegrityError(ValueError):
    """The independent reference input, build, output or receipt failed a gate."""


def require(condition, message):
    if not condition:
        raise ClassReferenceIntegrityError(message)


def reference_metadata(preset):
    """Fixed, source-native conventions for the audited CLASS output products."""
    require(preset in PRESETS, "unknown fixed CLASS reference preset")
    return {
        "scope": CONTROL_SCOPE, "claim_boundary": CLAIM,
        "backend_id": BACKEND, "theory_id": THEORY, "observable": OBSERVABLE,
        "model_id": "control:class-v3.3.4:" + preset, "preset": preset,
        "upstream": UPSTREAM, "commit": COMMIT, "tree": TREE,
        "frame": "GR_REFERENCE_FLRW",
        "gauge": {"background": "NOT_APPLICABLE_BACKGROUND", "thermodynamics": "NOT_APPLICABLE_BACKGROUND",
                  "perturbation_evolution": "SYNCHRONOUS",
                  "cmb_spectra": "GAUGE_INVARIANT_OBSERVABLES",
                  "linear_matter_power": "GAUGE_INVARIANT_COMOVING_MATTER_DENSITY"},
        "coordinate": {"background": "redshift", "thermodynamics": "redshift",
                       "cmb_spectra": "multipole_ell", "linear_matter_power": "comoving_wavenumber_at_z_0_or_1"},
        "units": {"redshift": "1", "scale_factor": "1", "background_H": "1/Mpc (H/c)",
                  "proper_time": "Gyr", "conformal_time": "Mpc (c times conformal time)",
                  "distances": "Mpc", "densities": "8piG/3 scaled Mpc^-2",
                  "thermodynamics_opacity_rate": "Mpc^-1", "thermodynamics_visibility": "per conformal Mpc",
                  "electron_fraction": "1", "exp_minus_optical_depth": "1", "temperature": "K",
                  "matter_k": "h/Mpc", "matter_power": "(Mpc/h)^3", "multipole_ell": "1",
                  "CMB": "dimensionless ell(ell+1)C_ell/(2pi) in CLASS format including phiphi"},
        "convention_authority": {"source_paths": ["source/input.c", "source/perturbations.c", "explanatory.ini", "cl_permille.pre"],
                                 "gauge_default": "synchronous", "matter_source_in_current_gauge_default": False,
                                 "precision_file_does_not_override_gauge": True,
                                 "extra_raw_columns": "SOURCE_NATIVE_ARCHIVE_ONLY_UNLESS_SEPARATELY_CONTRACTED"},
    }


def _check_reference_metadata(record, preset):
    expected = reference_metadata(preset)
    require(type(record) is dict and all(record.get(k) == v for k, v in expected.items()),
            "CLASS control scope/conventions differ from fresh fixed reference metadata")


def _git_object(kind, raw):
    # Git's pinned SHA-1 object identity, not a modern collision-resistance claim.
    return hashlib.sha1(f"{kind} {len(raw)}\0".encode("ascii") + raw, usedforsecurity=False).digest()


def git_tree_sha(files):
    """Compute the actual Git tree ID from every byte and executable mode."""
    root = {}
    for name, (raw, mode) in files.items():
        parts = require_relative_path(name).split("/")
        d = root
        for part in parts[:-1]:
            child = d.setdefault(part, {})
            require(isinstance(child, dict), "CLASS file/directory collision")
            d = child
        require(parts[-1] not in d and mode in ("100644", "100755"), "CLASS duplicate/invalid mode")
        d[parts[-1]] = (raw, mode)

    def tree(d):
        out = bytearray()
        for name, value in sorted(d.items(), key=lambda x: (x[0] + ("/" if isinstance(x[1], dict) else "")).encode("utf-8")):
            if isinstance(value, dict):
                mode, obj = "40000", tree(value)
            else:
                raw, mode = value
                obj = _git_object("blob", raw)
            out.extend(mode.encode("ascii") + b" " + name.encode("utf-8") + b"\0" + obj)
        return _git_object("tree", out)
    return tree(root).hex()


def _tar_members(raw):
    require(len(raw) <= MAX_TAR_BYTES, "CLASS source archive size limit")
    files, directories, seen = {}, set(), set()
    total = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
            for i, member in enumerate(archive):
                require(i < 1000, "CLASS source member count limit")
                name = require_relative_path(member.name)
                require(name not in seen and ".git" not in name.split("/"), "CLASS duplicate or Git metadata path")
                seen.add(name)
                if member.isdir():
                    directories.add(name)
                    continue
                require(member.type == tarfile.REGTYPE or member.type == tarfile.AREGTYPE, "CLASS source must contain regular files only")
                require(member.size >= 0 and not member.mode & 0o7000, "CLASS invalid member size/mode")
                total += member.size
                require(total <= SOURCE_BYTES, "CLASS expanded source budget")
                f = archive.extractfile(member)
                require(f is not None, "CLASS absent tar member")
                with f:
                    data = f.read(member.size + 1)
                require(len(data) == member.size, "CLASS truncated member")
                files[name] = (data, "100755" if member.mode & 0o111 else "100644")
    except tarfile.TarError as exc:
        raise ClassReferenceIntegrityError("invalid CLASS git tar archive") from exc
    prefixes = {"/".join(n.split("/")[:i]) for n in files for i in range(1, len(n.split("/")))}
    require(directories <= prefixes and not prefixes.intersection(files), "CLASS unexpected directory inventory")
    return files


def read_sources(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_TAR_BYTES, "explicit bounded CLASS source tar required")
    with path.open("rb") as f:
        raw = f.read(MAX_TAR_BYTES+1)
    files = _tar_members(raw)
    require(len(files) == SOURCE_COUNT and sum(len(b) for b, _ in files.values()) == SOURCE_BYTES, "CLASS source inventory mismatch")
    require(git_tree_sha(files) == TREE, "CLASS upstream tree mismatch")
    readme = files["README.md"][0]
    require(b"You can use CLASS freely" in readme and b"1104.2933" in readme, "CLASS use/citation notice mismatch")
    require(b'"v3.3.4"' in files["include/common.h"][0], "CLASS version mismatch")
    inventory = {n: {"sha256": digest_bytes(b), "git_blob_sha1": _git_object("blob", b).hex(), "mode": m, "size": len(b)} for n, (b, m) in sorted(files.items())}
    return files, {"archive_sha256": digest_bytes(raw), "commit": COMMIT, "git_tree_sha1": TREE, "source_files": inventory}


def input_bytes(preset, label):
    require(preset in PRESETS and label in ("primary", "refined"), "unknown fixed CLASS reference preset")
    values = {"H0": H0, "T_cmb": TCMB, "Omega_b": PRESETS[preset], "Omega_cdm": OMEGA_CDM,
              "Omega_k": 0, "N_ur": NUR, "N_ncdm": 0, "YHe": YHE, "recombination": "HyRec",
              "reio_parametrization": "reio_none", "A_s": 2.1e-9, "n_s": .965, "k_pivot": .05,
              "output": "tCl,pCl,lCl,mPk", "modes": "s", "ic": "ad", "lensing": "yes", "l_max_scalars": LMAX,
              "P_k_max_h/Mpc": 1., "z_pk": "0,1", "root": label, "overwrite_root": "yes", "headers": "yes",
              "format": "class", "write_background": "yes", "write_thermodynamics": "yes", "write_parameters": "yes",
              "write_warnings": "yes"}
    return "".join(f"{k} = {v}\n" for k, v in values.items()).encode("ascii")


def _table(raw, required):
    require(0 < len(raw) <= MAX_FILE_BYTES, "CLASS table byte limit")
    header, rows = None, []
    for line in raw.decode("ascii").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            matches = list(COL_HEADER.finditer(line[1:]))
            if matches and matches[0].group(1) == "1":
                content = line[1:]
                require(header is None and [int(x.group(1)) for x in matches] == list(range(1, len(matches)+1)), "CLASS indexed header mismatch")
                header = tuple(content[m.end():matches[i+1].start() if i+1<len(matches) else len(content)].strip() for i,m in enumerate(matches))
            continue
        require(header is not None and len(rows) < 100_000, "CLASS missing header or table row budget")
        row = tuple(float(x) for x in line.split())
        require(len(row) == len(header) and all(math.isfinite(x) for x in row), "CLASS nonfinite/ragged table")
        rows.append(row)
    require(header is not None and len(set(header)) == len(header) and set(required) <= set(header) and len(rows) >= 2, "CLASS required output columns missing")
    return {n: tuple(row[i] for row in rows) for i,n in enumerate(header)}


def _relative(a, b):
    return abs(a-b)/max(abs(a),abs(b),1e-300)


def analytic_omegas(preset):
    require(preset in PRESETS, "unknown GR reference preset")
    sigma = 2*math.pi**5*KB**4/(15*HP**3*C**2)
    hc = H0*1000/MPC_M
    og = (4*sigma*TCMB**4/C)/(3*C*C*hc*hc/(8*math.pi*G))
    our = NUR*7/8*(4/11)**(4/3)*og
    om = PRESETS[preset]+OMEGA_CDM
    return og,our,om,1-om-og-our


def _H(z, preset):
    g,u,m,l = analytic_omegas(preset)
    return H0*1000/C*math.sqrt((g+u)*(1+z)**4+m*(1+z)**3+l)


def _distance(z,preset):
    # Independent Simpson quadrature in z, restricted to z<=10.
    steps = 2048
    h = z/steps
    return h/3*math.fsum((1 if j in (0,steps) else 4 if j%2 else 2)/_H(j*h,preset) for j in range(steps+1))


def _trapezoid(x,y):
    return math.fsum((x[i+1]-x[i])*(y[i+1]+y[i])/2 for i in range(len(x)-1))


def _interpolate(x,y,target):
    i = bisect.bisect_left(x,target)
    require(0 <= i < len(x) and target >= x[0], "CLASS interpolation outside output domain")
    if x[i] == target:
        return y[i]
    require(i > 0, "CLASS interpolation outside output domain")
    return y[i-1]+(y[i]-y[i-1])*(target-x[i-1])/(x[i]-x[i-1])


def _audit_outputs(outputs, label, preset):
    b = _table(outputs[label+"_background.dat"], ("z","H [1/Mpc]","comov. dist.","ang.diam.dist.","lum. dist.","(.)rho_g","(.)rho_b","(.)rho_cdm","(.)rho_ur","(.)rho_lambda","(.)rho_crit","(.)rho_tot","gr.fac. D","gr.fac. f"))
    z,h = b["z"], b["H [1/Mpc]"]
    require(z[0]>8000 and abs(z[-1])<1e-10 and all(a>b0 for a,b0 in zip(z,z[1:])) and all(v>0 for v in h), "CLASS background domain/order mismatch")
    h_err=max(_relative(v,_H(n,preset)) for n,v in zip(z,h))
    d_err=max(abs(dl-dc*(1+n))/max(1.,abs(dl)) for n,dc,dl in zip(z,b["comov. dist."],b["lum. dist."]))
    da_err=max(abs(da*(1+n)-dc)/max(1.,abs(dc)) for n,dc,da in zip(z,b["comov. dist."],b["ang.diam.dist."]))
    indices=sorted({min(range(len(z)),key=lambda i:abs(z[i]-q)) for q in (.1,.5,1.,2.,5.,9.)})
    dist=max(_relative(b["comov. dist."][i],_distance(z[i],preset)) for i in indices)
    species=analytic_omegas(preset)
    present=h[-1]**2
    density=max(_relative(b[name][-1]/present,w) for name,w in (("(.)rho_g",species[0]),("(.)rho_ur",species[1]),("(.)rho_b",PRESETS[preset]),("(.)rho_cdm",OMEGA_CDM),("(.)rho_lambda",species[3])))
    closure=max(_relative(v*v,r) for v,r in zip(h,b["(.)rho_tot"]))
    t=_table(outputs[label+"_thermodynamics.dat"], ("scale factor a","z","conf. time [Mpc]","x_e","kappa' [Mpc^-1]","exp(-kappa)","g [Mpc^-1]","Tb [K]"))
    tz=t["z"];ct=t["conf. time [Mpc]"];vis=t["g [Mpc^-1]"];kap=t["kappa' [Mpc^-1]"];ek=t["exp(-kappa)"]
    require(abs(tz[0])<1e-10 and tz[-1]>1500 and all(a<b0 for a,b0 in zip(tz,tz[1:])) and all(a>b0 for a,b0 in zip(ct,ct[1:])), "CLASS thermodynamics grid order")
    require(all(x>0 for x in t["x_e"]+t["Tb [K]"]) and all(x>=0 for x in kap) and min(vis)>=-1e-14 and min(ek)>=-1e-12 and max(ek)<=1+1e-12, "CLASS thermodynamics state domain")
    visibility_error=max(abs(g-k*e) for g,k,e in zip(vis,kap,ek))/max(vis)
    norm=-_trapezoid(ct,vis); peak=tz[max(range(len(tz)),key=lambda i:vis[i])]
    spectra={}
    for name in ("cl.dat","cl_lensed.dat"):
        cl=_table(outputs[label+"_"+name],("l","TT","EE","TE","BB","phiphi"))
        ell=cl["l"]
        require(ell==tuple(range(2,2+len(ell))) and ell[-1]>=LMAX and (name!="cl_lensed.dat" or ell[-1]==LMAX), "CLASS multipole coverage")
        require(min(cl["TT"])>0 and min(cl["EE"])>0 and min(cl["phiphi"])>=0 and min(cl["BB"])>=-1e-20, "CLASS spectra positivity")
        psd=max(max(0.,te*te/(tt*ee)-1) for tt,ee,te in zip(cl["TT"],cl["EE"],cl["TE"]))
        spectra[name]={"rows":len(ell),"ell_max":int(ell[-1]),"TT_EE_TE_psd_excess_max":psd,"TT_Dell_at_200":cl["TT"][198]}
    powers=[]
    for i,redshift in ((1,0),(2,1)):
        raw=outputs[f"{label}_z{i}_pk.dat"]
        require(f"at redshift z={redshift}\n".encode() in raw, "CLASS matter-power redshift header mismatch")
        pk=_table(raw,("k (h/Mpc)","P (Mpc/h)^3")); k,p=pk["k (h/Mpc)"],pk["P (Mpc/h)^3"]
        require(k[0]>0 and k[0]<.001 and k[-1]>=.99 and all(a<b0 for a,b0 in zip(k,k[1:])) and min(p)>0, "CLASS matter-power domain")
        powers.append({"redshift":redshift,"rows":len(k),"k_min_h_Mpc":k[0],"k_max_h_Mpc":k[-1],"P_at_k_0_1_h_Mpc":math.exp(_interpolate(tuple(map(math.log,k)),tuple(map(math.log,p)),math.log(.1)))})
    used=outputs[label+"_parameters.ini"].decode("ascii")
    require("CLASS v3.3.4" in used, "CLASS actual runtime version mismatch")
    unused=outputs[label+"_unused_parameters"].decode("ascii")
    unused_names={s.split("=",1)[0].strip() for s in unused.splitlines() if s.strip() and not s.lstrip().startswith("#") and "=" in s}
    mandatory={"H0","T_cmb","Omega_b","Omega_cdm","Omega_k","N_ur","N_ncdm","YHe","A_s","n_s","output","recombination","reio_parametrization","lensing","l_max_scalars","P_k_max_h/Mpc","z_pk"}
    gates={"ANALYTIC_FLRW_H":h_err<H_TOL,"FRIEDMANN_DENSITIES":max(density,closure)<H_TOL,"DISTANCE_DUALITY_AND_INDEPENDENT_QUADRATURE":max(d_err,da_err,dist)<DIST_TOL,
           "THERMO_VISIBILITY":visibility_error<1e-7 and abs(norm-1)<VIS_TOL and 800<peak<1400,
           "SPECTRA_FINITE_PSD":all(x["TT_EE_TE_psd_excess_max"]<.01 for x in spectra.values()),"LINEAR_MATTER_POWER_GROWTH":powers[0]["P_at_k_0_1_h_Mpc"]>powers[1]["P_at_k_0_1_h_Mpc"],"FIXED_CORE_INPUTS_READ":not mandatory.intersection(unused_names)}
    return {"gates":gates,"background_rows":len(z),"thermodynamics_rows":len(tz),"H0_km_s_Mpc":h[-1]*C/1000,"analytic_H_relative_max":h_err,
            "density_relative_max":density,"friedmann_relative_max":closure,"distance_duality_scaled_max":max(d_err,da_err),"distance_quadrature_relative_max":dist,"visibility_peak_z":peak,"visibility_integral":norm,"visibility_identity_scaled_max":visibility_error,
            "spectra":spectra,"matter_power":powers,"unused_parameter_names":sorted(unused_names)}


def _precision(outputs):
    diffs={}
    for n in ("cl.dat","cl_lensed.dat"):
        a,b=(_table(outputs[p+"_"+n],("l","TT","EE","TE","phiphi")) for p in ("primary","refined"))
        # Independent comparison on a common ell range; TE normalized by TT/EE rather than near-zero TE.
        indices=range(28,LMAX-1)
        diffs[n]={o:max(_relative(a[o][i],b[o][i]) for i in indices) for o in ("TT","EE","phiphi")}
        diffs[n]["TE_scaled"] = max(abs(a["TE"][i]-b["TE"][i])/math.sqrt(b["TT"][i]*b["EE"][i]) for i in indices)
    for n in ("z1_pk.dat","z2_pk.dat"):
        a,b=(_table(outputs[p+"_"+n],("k (h/Mpc)","P (Mpc/h)^3")) for p in ("primary","refined"))
        k,p=tuple(map(math.log,b["k (h/Mpc)"])),tuple(map(math.log,b["P (Mpc/h)^3"]))
        grid=[(ka,pa) for ka,pa in zip(a["k (h/Mpc)"],a["P (Mpc/h)^3"]) if .001<=ka<=.8]
        require(len(grid)>10,"CLASS insufficient common power grid")
        diffs[n]={"P":max(_relative(pa,math.exp(_interpolate(k,p,math.log(ka)))) for ka,pa in grid)}
    return diffs


def _command(args,cwd,env,timeout):
    try:
        result=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise ClassReferenceIntegrityError("CLASS build/runtime deadline exceeded") from exc
    require(result.returncode==0,"CLASS build/runtime failed: "+(result.stderr+result.stdout)[-1400:].decode("utf-8",errors="replace"))
    return result.stdout


def replay_class(source_tar,preset):
    require_capability(BACKEND,THEORY,OBSERVABLE)
    require(preset in PRESETS,"unknown fixed CLASS reference preset")
    require(platform.system()=="Linux" and platform.machine()=="x86_64","CLASS compiled reference currently Linux x86_64 only")
    code=source_tree_digest();files,inventory=read_sources(source_tar)
    tools={k:shutil.which(k,path=os.defpath) for k in ("make","gcc","g++","ar")}
    require(all(tools.values()),"CLASS required build tools missing")
    with tempfile.TemporaryDirectory(prefix="native-eset-class-") as temp:
        root=Path(temp);env={"PATH":os.defpath,"LC_ALL":"C","OMP_NUM_THREADS":"1","HOME":temp}
        tool_info={k:{"sha256":digest_bytes(Path(v).resolve().read_bytes()),"version":_command([v,"--version"],root,env,10).decode("utf-8",errors="replace").splitlines()[0]} for k,v in tools.items()}
        for n,(raw,mode) in files.items():
            dest=root/n;write_immutable(dest,raw);dest.chmod(0o755 if mode=="100755" else 0o644)
        _command([tools["make"],"-j2","class"],root,env,600)
        exe=root/"class";require(exe.is_file() and not exe.is_symlink(),"CLASS build emitted no executable")
        # Check all tracked files again after compilation; no in-place source patch.
        require(all((root/n).read_bytes()==raw for n,(raw,_) in files.items()),"CLASS upstream tracked bytes changed during compile")
        outputs={}; inputs={}
        for label in ("primary","refined"):
            raw=input_bytes(preset,label);inputs[label+"_input.ini"]=raw
            ini=root/(label+".ini");write_immutable(ini,raw)
            args=[exe,ini.name]+(["cl_permille.pre"] if label=="refined" else [])
            _command(args,root,env,600)
            for suffix in SUFFIXES:
                name=label+"_"+suffix;f=resolve_regular_file(root,name)
                require(f.stat().st_size<=MAX_FILE_BYTES,"CLASS output size limit")
                outputs[name]=f.read_bytes()
            require(all((root/n).read_bytes()==raw0 for n,(raw0,_) in files.items()),"CLASS upstream tracked bytes changed during execution")
        a,b=(_audit_outputs(outputs,label,preset) for label in ("primary","refined"))
        prec=_precision(outputs)
    require(read_sources(source_tar)[1]==inventory and source_tree_digest()==code,"CLASS source/package changed")
    all_pass=all(a["gates"].values()) and all(b["gates"].values()) and max(v for d in prec.values() for v in d.values())<SPECTRA_TOL
    status="PASS_EXTERNAL_CLASS_GR_REFERENCE" if all_pass else "FAIL_EXTERNAL_CLASS_REFERENCE_GATE"
    metadata=reference_metadata(preset)
    spec={"schema":SPEC_SCHEMA,**metadata,"source_inventory_sha256":digest_bytes(canonical_json(inventory)),"input_sha256s":{n:digest_bytes(v) for n,v in inputs.items()},
          "reference_only":True,"physical_provider_admitted":False,"data_role":"FIXED_SYNTHETIC_GR_CONTROL_NO_FIT_NO_HELD_OUT_SCORE","D_over_H_validation_weight":0}
    audit={"status":status,**metadata,"primary":a,"refined":b,"precision_differences":prec,"precision_gate":max(v for d in prec.values() for v in d.values())<SPECTRA_TOL,
           "thresholds":{"H_density":H_TOL,"distance":DIST_TOL,"visibility_integral":VIS_TOL,"spectra_precision":SPECTRA_TOL},
           "physical_provider_admitted":False,"physical_outputs_authorized":[],"empirical_validation":"NOT_ESTABLISHED","production_scoring_authorized":False}
    runtime={"python":platform.python_version(),"platform":platform.platform(),"machine":platform.machine(),"tools":tool_info,"build":["make","-j2","class"],"threads":1,"precision":"original cl_permille.pre"}
    return spec,{**outputs,**inputs,"source_inventory.json":canonical_json(inventory),"audit.json":canonical_json(audit)},runtime,status


def class_reference_run(parameters, *, source_tar=None):
    require(type(parameters) is dict and set(parameters)=={"preset"} and source_tar is not None,"explicit fixed preset and pinned external CLASS source tar required")
    return replay_class(source_tar,parameters["preset"])


def _artifacts(replay,code):
    spec,files,env,status=replay
    preset=spec.get("preset")
    require(spec.get("schema")==SPEC_SCHEMA,"CLASS RunSpec schema mismatch")
    _check_reference_metadata(spec,preset)
    _check_reference_metadata(strict_loads(files["audit.json"]),preset)
    files={**files,"run_spec.json":canonical_json(spec)}
    spec_hash=digest_bytes(files["run_spec.json"])
    run_id="class-ref-"+digest_bytes(canonical_json({"spec_sha256":spec_hash,"code_sha256":require_sha256(code),"environment":env}))
    rec={"schema":SCHEMA,"run_id":run_id,"spec_sha256":spec_hash,"code_sha256":code,"environment":env,"output_files":{n:digest_bytes(b) for n,b in files.items()},"campaign_status":status,**reference_metadata(preset),
         "physical_provider_admitted":False,"physical_outputs_authorized":[],"empirical_validation":"NOT_ESTABLISHED","production_scoring_authorized":False}
    raw=canonical_json(rec);return rec,{**files,"receipt.json":raw,"receipt.sha256":(digest_bytes(raw)+"\n").encode("ascii")}


def run_class(source_tar,preset,output_root):
    code=source_tree_digest();replay=replay_class(source_tar,preset)
    require(source_tree_digest()==code,"CLASS package changed")
    receipt,files=_artifacts(replay,code);root=Path(output_root)
    require(not root.is_symlink(),"CLASS symlink output root denied")
    folder=root/receipt["run_id"];folder.mkdir(parents=True,exist_ok=False)
    try:
        for n,b in files.items():write_immutable(folder/n,b)
    except BaseException:
        for n in files:(folder/n).unlink(missing_ok=True)
        folder.rmdir();raise
    return {"status":replay[3],"run_id":receipt["run_id"],"output_dir":str(folder),"receipt_sha256":digest_bytes(files["receipt.json"]),**reference_metadata(preset),"physical_provider_admitted":False}


def verify_class_receipt(source_tar,preset,path,*,expected_sha256=None):
    path=Path(path);folder=path.parent
    require(path.name=="receipt.json" and folder.is_dir() and not folder.is_symlink(),"invalid CLASS receipt location")
    require({p.name for p in folder.iterdir()}==ARTIFACTS,"wrong CLASS receipt artifact inventory")
    files={}
    for n in ARTIFACTS:
        p=resolve_regular_file(folder,n);require(p.stat().st_size<=MAX_FILE_BYTES,"CLASS receipt size limit")
        with p.open("rb") as f:raw=f.read(MAX_FILE_BYTES+1)
        require(len(raw)<=MAX_FILE_BYTES,"CLASS artifact grew beyond limit");files[n]=raw
    digest=digest_bytes(files["receipt.json"])
    require(expected_sha256 is not None and require_sha256(expected_sha256)==digest,"external CLASS receipt digest required/mismatch")
    require(files["receipt.sha256"]==(digest+"\n").encode("ascii"),"CLASS sidecar mismatch")
    rec=strict_loads(files["receipt.json"]);code=source_tree_digest()
    require(type(rec) is dict and canonical_json(rec)==files["receipt.json"] and rec.get("schema")==SCHEMA and rec.get("code_sha256")==code,"CLASS receipt schema/package mismatch")
    require(rec.get("claim_boundary")==CLAIM and rec.get("physical_provider_admitted") is False and rec.get("physical_outputs_authorized")==[]
            and rec.get("empirical_validation")=="NOT_ESTABLISHED" and rec.get("production_scoring_authorized") is False,"CLASS receipt claim firewall mismatch")
    _check_reference_metadata(rec,preset)
    spec=strict_loads(files["run_spec.json"]);audit=strict_loads(files["audit.json"])
    require(type(spec) is dict and spec.get("schema")==SPEC_SCHEMA,"CLASS RunSpec schema mismatch")
    _check_reference_metadata(spec,preset);_check_reference_metadata(audit,preset)
    require(rec.get("spec_sha256")==digest_bytes(files["run_spec.json"]) and
            rec.get("output_files")=={n:digest_bytes(b) for n,b in files.items() if n not in ("receipt.json","receipt.sha256")},
            "CLASS receipt output/spec digest mismatch")
    replay=replay_class(source_tar,preset);require(source_tree_digest()==code,"CLASS package changed during verify")
    expected,new=_artifacts(replay,code)
    require(folder.name==expected["run_id"] and files==new,"CLASS receipt differs from fresh execution")
    return {"status":"VERIFIED_FRESH_EXTERNAL_CLASS_REFERENCE_ONLY","campaign_status":replay[3],"receipt_sha256":digest,"external_digest_matched":True,**reference_metadata(preset),"physical_provider_admitted":False}
