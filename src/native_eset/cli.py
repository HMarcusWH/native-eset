"""Native ESET command-line control plane. Every graph and verification action is read-only."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from native_eset.controls import FlatGRLambdaCDM
from native_eset.capabilities import CAPABILITIES


def _root() -> Path:
    """Editable repository checkout root; no hidden network or Drive access."""
    return Path(__file__).resolve().parents[2]


def emit(data: object) -> None:
    print(json.dumps(data,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False))


def _parser() -> argparse.ArgumentParser:
    p=argparse.ArgumentParser(prog="eset")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("status")
    doctor=sub.add_parser("doctor")
    doctor.add_argument("--historical-source-root", default=None,
                        help="Optional separately verified HIST-001 source pack for read-only preflight")
    co=sub.add_parser("control",help="Independent GR-LambdaCDM comparison only")
    co.add_argument("--z",nargs="+",type=float,default=[0.0,1.0,3.0])
    cref=sub.add_parser("class-reference",help="Pinned independent CLASS GR reference only")
    cref.add_argument("--class-source-tar",required=True)
    cref.add_argument("--class-preset",required=True,choices=("parent-density","successor-density"))
    cref.add_argument("--out",default="runs")
    cref.add_argument("--strict",action="store_true",required=True)
    obs=sub.add_parser("obs-background",help="Exact admitted Round16 archive and CLASS diagnostic only")
    obs_sub=obs.add_subparsers(dest="obs_command",required=True)
    for mode in ("run", "verify"):
        ob=obs_sub.add_parser(mode)
        ob.add_argument("--provider-archive",required=True)
        ob.add_argument("--provider-checkpoint",required=True)
        ob.add_argument("--graph-dir",required=True)
        ob.add_argument("--class-reference-archive",required=True)
        if mode=="run":
            ob.add_argument("--out",required=True)
        else:
            ob.add_argument("--receipt",required=True)
            ob.add_argument("--expected-sha256",required=True)
    for mode in ("fresh", "verify-fresh"):
        ob=obs_sub.add_parser(mode,help="Fixed native background diagnostic; not provider admission")
        ob.add_argument("--instance",required=True,choices=("parent","successor"))
        ob.add_argument("--source-archive",required=True)
        ob.add_argument("--successor-source-root",default=None)
        ob.add_argument("--provider-archive",required=True)
        ob.add_argument("--provider-checkpoint",required=True)
        ob.add_argument("--class-reference-archive",required=True)
        if mode=="fresh":
            ob.add_argument("--out",required=True)
        else:
            ob.add_argument("--receipt",required=True)
            ob.add_argument("--expected-sha256",required=True)
    for mode in ("correction-candidate", "verify-correction-candidate", "qualification-audit", "verify-qualification-audit"):
        ob=obs_sub.add_parser(mode,help="Replacement background candidate, physical admission blocked")
        ob.add_argument("--instance",required=True,choices=("parent","successor"))
        ob.add_argument("--source-archive",required=True)
        ob.add_argument("--successor-source-root",default=None)
        ob.add_argument("--provider-archive",required=True)
        ob.add_argument("--provider-checkpoint",required=True)
        ob.add_argument("--graph-dir",required=True)
        ob.add_argument("--class-reference-archive",required=True)
        if mode in {"correction-candidate", "qualification-audit"}:
            ob.add_argument("--out",required=True)
        else:
            ob.add_argument("--receipt",required=True)
            ob.add_argument("--expected-sha256",required=True)
    run=sub.add_parser("run",help="Execute source-locked control RunSpec")
    run.add_argument("--spec",required=True)
    run.add_argument("--out",default="runs")
    vr=sub.add_parser("verify",help="Verify locally stored run receipt/artifact hashes")
    vr.add_argument("--receipt",required=True)
    vr.add_argument("--expected-sha256", default=None)
    vr.add_argument("--class-source-tar",default=None)
    vr.add_argument("--class-preset",choices=("parent-density","successor-density"),default=None)
    vr.add_argument("--source-root", default=None,
                    help="Required for historical receipts; forbidden for GR reference-control receipts")
    native=sub.add_parser("native",help="Source-locked current native internal background regression only")
    native_sub=native.add_subparsers(dest="native_command",required=True)
    p1r=native_sub.add_parser("p1r",help="Frozen VC1 P1R background, no physical outputs")
    p1r.add_argument("--source-archive",required=True,help="Exact external VC1 release archive")
    p1r.add_argument("--out",default="runs",help="New immutable run root")
    p1r.add_argument("--strict",action="store_true",required=True)
    off=native_sub.add_parser("p1r-off-controls",help="Fixed homogeneous off-state diagnostic controls")
    off.add_argument("--source-archive",required=True)
    off.add_argument("--strict",action="store_true",required=True)
    successor=native_sub.add_parser("p1r-successor",help="Fixed lower-baryon successor, internal execution only")
    successor.add_argument("--source-archive",required=True)
    successor.add_argument("--successor-source-root",required=True,help="Exact sealed branches partition and STEP11 report")
    successor.add_argument("--out",default="runs")
    successor.add_argument("--strict",action="store_true",required=True)
    bg8=native_sub.add_parser("bg8",help="Pinned R31 PRIMAT internal composition/response campaign")
    bg8.add_argument("--source-archive",required=True,help="Exact VC1 archive")
    bg8.add_argument("--bg8-source-root",required=True,help="Exact R31/R32/R6 archives and successor reports")
    bg8.add_argument("--instance",required=True,choices=("parent","successor"))
    bg8.add_argument("--successor-source-root",default=None)
    bg8.add_argument("--out",default="runs")
    bg8.add_argument("--strict",action="store_true",required=True)
    p2=native_sub.add_parser("p2",help="Pinned R34 HYREC-2 internal recombination with fresh same-instance BG8")
    p2.add_argument("--source-archive",required=True)
    p2.add_argument("--bg8-source-root",required=True)
    p2.add_argument("--p2-source-root",required=True)
    p2.add_argument("--instance",required=True,choices=("parent","successor"))
    p2.add_argument("--successor-source-root",default=None)
    p2.add_argument("--out",default="runs")
    p2.add_argument("--strict",action="store_true",required=True)
    vr.add_argument("--p2-source-root",default=None,help="Exact external R34 sources for P2 receipts only")
    vr.add_argument("--bg8-source-root",default=None,help="Exact BG8 external sources for BG8/P2 receipts only")
    vr.add_argument("--instance",choices=("parent","successor"),default=None,help="Required for BG8/P2 receipts")
    vr.add_argument("--source-archive",default=None,help="Exact VC1 archive for P1R or BG8 receipts")
    vr.add_argument("--successor-source-root",default=None,help="Exact successor authority files for successor receipts only")
    hist=sub.add_parser("historical",help="Source-locked historical regressions, NOT Native ESET physical predictions")
    hist_sub=hist.add_subparsers(dest="historical_command",required=True)
    j2141=hist_sub.add_parser("j2141",help="Frozen March 2026 J2141 and six-lens Set A regression")
    j2141.add_argument("--source-root",required=True,help="Verified external HIST-001 pack with SOURCE_LOCK.json")
    j2141.add_argument("--out",default="runs",help="New content-addressed output root; never overwrites a run")
    j2141.add_argument("--strict",action="store_true",required=True,help="Required frozen no-refit regression")
    j2141.add_argument("--ablation",choices=("spherical",),default=None,
                       help="Optional fixed no-refit spherical negative; never recalibrates")
    gd=hist_sub.add_parser("gd",help="Frozen June 27 historical variable-F G-D background regression")
    gd.add_argument("--source-root", required=True, help="Six exact external G-D source/oracle files")
    gd.add_argument("--out", default="runs", help="New immutable run root outside frozen source")
    gd.add_argument("--strict", action="store_true", required=True, help="Required frozen no-refit regression")
    graph=sub.add_parser("graph",help="Read-only sealed ESET graph")
    g=graph.add_subparsers(dest="graph_command",required=True)
    for cmd in ("status","validate","node","neighbors","path","impact","blockers","explain","diff","prepare"):
        q=g.add_parser(cmd)
        q.add_argument("--graph-dir", default=None)
        if cmd in {"status","validate","node","neighbors","path","impact","blockers","explain","diff","prepare"}:
            q.add_argument("--lock",default="config/graph_snapshot.lock.json")
        if cmd in {"node","neighbors","impact","blockers","explain"}:
            q.add_argument("id")
        if cmd=="path":
            q.add_argument("start");q.add_argument("target")
        if cmd == "neighbors":
            predicate_group = q.add_mutually_exclusive_group(required=True)
            predicate_group.add_argument("--predicates", default=None)
            predicate_group.add_argument("--predicate", default=None)
        if cmd in {"path", "impact"}:
            q.add_argument("--predicates", required=cmd == "path", default="DEPENDS_ON,REQUIRES,REQUIRES_DOMAIN")
        if cmd in {"neighbors","path"}:
            q.add_argument("--direction",choices=["in","out"],default="out")
        if cmd=="explain":
            q.add_argument("--axis",default=None);q.add_argument("--scope",default=None)
        if cmd=="diff":
            q.add_argument("--other",required=True)
            q.add_argument("--other-lock",required=True)
        if cmd=="prepare":
            q.add_argument("--destination",required=True)
    return p


def _graph(args: argparse.Namespace) -> int:
    from native_eset.graph.snapshot import GraphSnapshot
    from native_eset.graph.query import GraphQuery
    from native_eset.graph.resolver_adapter import run_pinned_resolver
    from native_eset.sources.acquire import prepare_verified_snapshot
    lock=Path(args.lock)
    if not lock.is_file() and str(lock)=="config/graph_snapshot.lock.json":
        lock=Path(__file__).resolve().parent/"graph/graph_snapshot.lock.json"
    if args.graph_command=="status" and not getattr(args,"graph_dir",None):
        info=json.loads(lock.read_text(encoding="utf-8"))
        emit({"status":"SEALED_SOURCE_LOCK_AVAILABLE_SNAPSHOT_NOT_EMBEDDED",
              "release":info["release_version"],"expected_sha256":info["graph_sha256"],
              "graph_files_required":info["file_count"],"physical_provider":"NOT_ADMITTED_BY_BOOTSTRAP"})
        return 0
    if args.graph_command=="prepare":
        if not args.graph_dir:
            raise ValueError("--graph-dir source files required for prepare")
        emit(prepare_verified_snapshot(Path(args.graph_dir),lock,Path(args.destination)))
        return 0
    if not getattr(args,"graph_dir",None):
        raise ValueError("--graph-dir is required for verified local graph queries")
    snapshot=GraphSnapshot.load(args.graph_dir,lock,
        vocabulary_file=Path(__file__).resolve().parent/"graph/vocabulary_v0_7_2.json")
    q=GraphQuery(snapshot)
    if args.graph_command in {"status","validate"}:
        result=snapshot.statistics()
        if args.graph_command=="validate":
            v=run_pinned_resolver(snapshot)
            result["resolver_status"]=v.audit["resolver_execution_status"]
            result["resolver_partitions"]=len(v.partitions)
            result["resolver_summaries"]=len(v.summaries)
        emit(result)
    elif args.graph_command=="node":emit({"graph_sha256": snapshot.graph_sha256, "record": q.node(args.id)})
    elif args.graph_command=="neighbors":
        preds=args.predicate or args.predicates
        emit({"graph_sha256":snapshot.graph_sha256,"neighbors":q.neighbors(args.id,preds.split(','),direction=args.direction)})
    elif args.graph_command=="path":emit(q.shortest_path(args.start,args.target,args.predicates.split(','),direction=args.direction))
    elif args.graph_command=="impact":emit(q.impact(args.id, args.predicates.split(",")))
    elif args.graph_command=="blockers":emit(q.blockers(args.id))
    elif args.graph_command=="explain":emit(run_pinned_resolver(snapshot).explain(args.id,args.axis,args.scope))
    elif args.graph_command=="diff":
        other=GraphSnapshot.load(args.other,args.other_lock,
                vocabulary_file=Path(__file__).resolve().parent/"graph/vocabulary_v0_7_2.json")
        emit(q.diff(other))
    return 0


def _verified_historical_source(root: str) -> dict:
    from native_eset.historical.hist001_source import verify_hist001_source
    return verify_hist001_source(Path(root))


def _run_historical(args: argparse.Namespace) -> None:
    if args.historical_command == "gd" and args.strict:
        from native_eset.historical.hist002_gd import LegacyGDBackend
        emit(LegacyGDBackend().run(source_root=Path(args.source_root), output_root=Path(args.out)))
        return
    from native_eset.capabilities import require_capability
    from native_eset.historical.hist001_backend import LegacyHistJ2141Backend
    from native_eset.historical.hist001_spec import (
        CENTRAL, CENTRAL_SPHERE, HIST001_OUTPUTS, HistoricalRunSpec,
    )
    if args.historical_command != "j2141" or not args.strict:
        raise ValueError("only exact strict J2141/Set A historical regression is supported")
    mode = CENTRAL_SPHERE if args.ablation == "spherical" else CENTRAL
    spec = HistoricalRunSpec.from_mode(mode)
    raw = spec.raw
    for observable in HIST001_OUTPUTS:
        require_capability(raw["backend_id"], raw["theory_id"], observable)
    emit(LegacyHistJ2141Backend().run(spec, source_root=Path(args.source_root),
                                    output_root=Path(args.out)))


def _verify_receipt(args: argparse.Namespace) -> None:
    from native_eset.serialization import read_json
    receipt = Path(args.receipt)
    # This first read is ONLY a bounded schema selector. The selected verifier
    # performs its own complete re-read and independent semantic/hash checks.
    record = read_json(receipt, max_bytes=150_000)
    if not isinstance(record, dict):
        raise ValueError("receipt must be a JSON object with a supported exact schema")
    schema = record.get("schema")
    bg8_schema = "NATIVE_ESET_BG8_R31_INTERNAL_RECEIPT_V1"
    p2_schema = "NATIVE_ESET_P2_R34_INTERNAL_RECEIPT_V1"
    class_schema = "NATIVE_ESET_CLASS_REFERENCE_RECEIPT_V2"
    if schema == class_schema:
        if not args.class_source_tar or not args.class_preset or not args.expected_sha256 or any(
            x is not None for x in (args.source_root,args.source_archive,args.successor_source_root,args.bg8_source_root,args.p2_source_root,args.instance)
        ):
            raise ValueError("CLASS verify requires explicit --class-source-tar, --class-preset and --expected-sha256 only")
        from native_eset.backends.class_reference import verify_class_receipt
        emit(verify_class_receipt(args.class_source_tar,args.class_preset,receipt,expected_sha256=args.expected_sha256))
        return
    if args.class_source_tar is not None or args.class_preset is not None:
        raise ValueError("CLASS options only for CLASS reference receipts")
    if schema != p2_schema and args.p2_source_root is not None:
        raise ValueError("--p2-source-root is only for P2 receipts")
    if schema not in {bg8_schema,p2_schema} and (args.bg8_source_root is not None or args.instance is not None):
        raise ValueError("--bg8-source-root and --instance are only for BG8/P2 receipts")
    if schema not in {"NATIVE_ESET_P1R_RECEIPT_V1", "NATIVE_ESET_P1R_SUCCESSOR_RECEIPT_V1", bg8_schema, p2_schema} and args.source_archive is not None:
        raise ValueError("--source-archive is only for P1R receipts or BG8 receipts")
    if schema not in {"NATIVE_ESET_P1R_SUCCESSOR_RECEIPT_V1", bg8_schema, p2_schema} and args.successor_source_root is not None:
        raise ValueError("--successor-source-root is only for successor receipts or BG8 receipts")
    if schema == p2_schema:
        if not args.source_archive or not args.bg8_source_root or not args.p2_source_root or not args.instance or args.source_root is not None:
            raise ValueError("P2 receipt requires --source-archive, --bg8-source-root, --p2-source-root, --instance; forbids --source-root")
        from native_eset.backends.p2_hyrec import verify_p2_receipt
        emit(verify_p2_receipt(args.source_archive,args.bg8_source_root,args.p2_source_root,args.instance,receipt,
                               successor_source_root=args.successor_source_root,expected_sha256=args.expected_sha256))
    elif schema == bg8_schema:
        if not args.source_archive or not args.bg8_source_root or not args.instance or args.source_root is not None:
            raise ValueError("BG8 receipt requires --source-archive, --bg8-source-root, --instance; forbids --source-root")
        from native_eset.backends.bg8_primat import verify_bg8_receipt
        emit(verify_bg8_receipt(args.source_archive,args.bg8_source_root,args.instance,receipt,
                                successor_source_root=args.successor_source_root,expected_sha256=args.expected_sha256))
    elif schema == "NATIVE_ESET_P1R_SUCCESSOR_RECEIPT_V1":
        if not args.source_archive or not args.successor_source_root or args.source_root is not None:
            raise ValueError("successor receipt requires exact --source-archive and --successor-source-root; forbids --source-root")
        from native_eset.backends.v172_successor import successor_identity, verify_successor_receipt
        archive=Path(args.source_archive)
        root=Path(args.successor_source_root)
        emit(verify_successor_receipt(archive,root,successor_identity(archive,root),receipt,
                                      expected_sha256=args.expected_sha256))
    elif schema == "NATIVE_ESET_P1R_RECEIPT_V1":
        if not args.source_archive or args.source_root is not None:
            raise ValueError("P1R receipt requires exact --source-archive and forbids --source-root")
        from native_eset.backends.v172 import frozen_identity, verify_p1r_receipt
        archive=Path(args.source_archive)
        emit(verify_p1r_receipt(archive,frozen_identity(archive),receipt,expected_sha256=args.expected_sha256))
    elif schema == "NATIVE_ESET_HIST001_RUN_RECEIPT_V1":
        if not args.source_root:
            raise ValueError("historical receipt requires an independently verified --source-root")
        from native_eset.historical.hist001_receipt import verify_hist001_receipt
        emit(verify_hist001_receipt(receipt, source_root=Path(args.source_root),
                                   expected_sha256=args.expected_sha256))
    elif schema == "NATIVE_ESET_HIST002_GD_RECEIPT_V1":
        if not args.source_root:
            raise ValueError("G-D receipt requires an independently verified --source-root")
        from native_eset.historical.hist002_gd import verify_gd_receipt
        emit(verify_gd_receipt(receipt, source_root=args.source_root, expected_sha256=args.expected_sha256))
    elif schema == "NATIVE_ESET_RUN_RECEIPT_V2":
        if args.source_root is not None:
            raise ValueError("GR reference-control receipt forbids a historical --source-root")
        from native_eset.evidence.receipts import verify_run_receipt
        emit(verify_run_receipt(receipt, expected_sha256=args.expected_sha256))
    else:
        raise ValueError("unknown receipt schema; never infer a scientific provider or select a fallback verifier")


def main() -> int:
    args=_parser().parse_args()
    try:
        if args.command=="status":
            emit({"repo":"Native ESET bootstrap infrastructure v0.1.0",
                  "science_status":"HISTORICAL_AND_FROZEN_P1R_INTERNAL_BACKGROUND_REGRESSIONS_ONLY",
                  "backend_capabilities":{k:{"executable":v.executable,"observables":list(v.observables),
                                             "role":v.model_role} for k,v in sorted(CAPABILITIES.items())},
                  "native_successor_scope":"SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_HISTORICAL_ORACLE_REPLAY",
                  "bg8_scope":"PINNED_R31_INTERNAL_COMPOSITION_RESPONSE_NOT_PROVIDER",
                  "p2_scope":"PINNED_R34_INTERNAL_RECOMBINATION_VISIBILITY_NOT_PROVIDER",
                  "class_reference_scope":"PINNED_EXTERNAL_GR_REFERENCE_ONLY_NOT_ESET",
                  "physical_outputs_authorized":[]})
        elif args.command=="doctor":
            from native_eset.graph.resolver_adapter import approved_lock
            from native_eset.evidence.receipts import source_tree_digest
            from native_eset import __version__
            lock = approved_lock()
            emit({"status": "LOCAL_PACKAGE_INTEGRITY_PASS_NOT_DEPLOYMENT_APPROVAL", "version": __version__,
                  "graph_lock_available": True, "graph_source_files_embedded": False,
                  "resolver_script_source_verified": True, "resolver_policy_bytes_verified": True,
                  "approved_graph_sha256": lock["graph_sha256"], "package_sha256": source_tree_digest(),
                  "historical_ESET_backends": "HIST001_AND_HIST002_GD_HISTORICAL_REGRESSION_ONLY_OTHER_BACKENDS_BLOCKED",
                  "hist002_gd_executable_registered": CAPABILITIES["legacy-june-gd-variable-f"].executable,
                  "hist001_executable_registered": CAPABILITIES["legacy-hist001-j2141-seta"].executable,
                  "hist001_external_source": (
                      "NOT_CHECKED_SOURCE_ROOT_NOT_SUPPLIED" if args.historical_source_root is None
                      else _verified_historical_source(args.historical_source_root)
                  ),
                  "native_ESET_physics": "P1R_INTERNAL_BACKGROUND_REGRESSION_EXTERNAL_SOURCE_ONLY",
                  "native_p1r_executable_registered": CAPABILITIES["native-v1.7.2-one-map"].executable,
                  "native_p1r_successor_executable_registered": CAPABILITIES["native-v1.7.2-one-map-lower-baryon-successor"].executable,
                  "native_p1r_successor_oracle_recovered": False,
                  "bg8_internal_executable_registered": CAPABILITIES["native-bg8-primat-r31-internal"].executable,
                  "bg8_physical_provider_admitted": False,
                  "p2_internal_executable_registered": CAPABILITIES["native-p2-hyrec2-r34-internal"].executable,
                  "class_reference_adapter_registered": CAPABILITIES["external-class-v3.3.4-reference"].executable,
                  "class_reference_execution": "REQUIRES_PINNED_EXTERNAL_SOURCE_AND_ACTUAL_RUN",
                  "p2_physical_provider_admitted": False,
                  "GitHub_CI": "NOT_VERIFIED_BY_LOCAL_DOCTOR"})
        elif args.command=="obs-background":
            from native_eset.backends.round16_background import run_archive, verify_archive
            if args.obs_command in {"qualification-audit","verify-qualification-audit"}:
                from native_eset.backends.background_qualification import run_qualification,verify_qualification
                sources=(args.source_archive,args.instance,args.successor_source_root,args.provider_archive,
                         args.provider_checkpoint,args.graph_dir,args.class_reference_archive)
                if args.obs_command=="qualification-audit":
                    emit(run_qualification(*sources,args.out))
                else:
                    emit(verify_qualification(*sources,args.receipt,expected_sha256=args.expected_sha256))
            elif args.obs_command in {"correction-candidate","verify-correction-candidate"}:
                from native_eset.backends.background_provider import run_candidate,verify_candidate
                sources=(args.source_archive,args.instance,args.successor_source_root,args.provider_archive,
                         args.provider_checkpoint,args.graph_dir,args.class_reference_archive)
                if args.obs_command=="correction-candidate":
                    emit(run_candidate(*sources,args.out))
                else:
                    emit(verify_candidate(*sources,args.receipt,expected_sha256=args.expected_sha256))
            elif args.obs_command in {"fresh","verify-fresh"}:
                from native_eset.backends.background_fresh import run_fresh,verify_fresh
                sources=(args.source_archive,args.instance,args.successor_source_root,args.provider_archive,args.provider_checkpoint,args.class_reference_archive)
                if args.obs_command=="fresh":
                    emit(run_fresh(*sources,args.out))
                else:
                    emit(verify_fresh(*sources,args.receipt,expected_sha256=args.expected_sha256))
            else:
                sources=(args.provider_archive,args.provider_checkpoint,args.graph_dir,args.class_reference_archive)
                if args.obs_command=="run":
                    emit(run_archive(*sources,args.out))
                else:
                    emit(verify_archive(*sources,args.receipt,expected_sha256=args.expected_sha256))
        elif args.command=="class-reference":
            from native_eset.backends.class_reference import run_class
            result=run_class(args.class_source_tar,args.class_preset,args.out)
            emit(result)
            if result["status"]!="PASS_EXTERNAL_CLASS_GR_REFERENCE":
                return 2
        elif args.command=="control":
            ctl=FlatGRLambdaCDM()
            emit({"control":"EXTERNAL_GR_LAMBDA_CDM_NOT_NATIVE_ESET",
                  "E_of_z":[{"z":z,"E":ctl.E(z)} for z in args.z]})
        elif args.command=="run":
            from native_eset.runner import RunSpec,run_control
            emit(run_control(RunSpec.read(args.spec),Path(args.out)))
        elif args.command=="verify":
            _verify_receipt(args)
        elif args.command=="historical":
            _run_historical(args)
        elif args.command=="native":
            from native_eset.backends.v172 import frozen_identity, run_frozen, audit_off_controls
            archive=Path(args.source_archive)
            if args.native_command=="p1r":
                emit(run_frozen(archive,frozen_identity(archive),Path(args.out)))
            elif args.native_command=="p1r-off-controls":
                emit(audit_off_controls(archive))
            elif args.native_command=="p1r-successor":
                from native_eset.backends.v172_successor import successor_identity, run_successor
                root=Path(args.successor_source_root)
                emit(run_successor(archive,root,successor_identity(archive,root),Path(args.out)))
            elif args.native_command=="bg8":
                from native_eset.backends.bg8_primat import run_bg8
                result=run_bg8(archive,args.bg8_source_root,args.instance,args.out,successor_source_root=args.successor_source_root)
                emit(result)
                if not result["numerical_gates_pass"] or not result["archived_comparison_pass"]:
                    return 2
            elif args.native_command=="p2":
                from native_eset.backends.p2_hyrec import run_p2
                result=run_p2(archive,args.bg8_source_root,args.p2_source_root,args.instance,args.out,
                              successor_source_root=args.successor_source_root)
                emit(result)
                if result["status"]!="PASS_INTERNAL_P2_CAMPAIGN":
                    return 2
            else:
                raise ValueError("unsupported native command")
        elif args.command=="graph":return _graph(args)
        return 0
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, ArithmeticError, PermissionError) as exc:
        category = "INPUT_OR_INFRASTRUCTURE_ERROR_NOT_THEORY_FALSIFICATION"
        if type(exc).__name__ in {"UnsupportedCapability", "NotImplementedError"}:
            category = "BLOCKED_NOT_IMPLEMENTED"
        elif type(exc).__name__ == "NumericalNonconvergence":
            category = "NUMERICAL_NONCONVERGENCE"
        elif type(exc).__name__ in {"GraphIntegrityError", "ReceiptIntegrityError",
                                    "HistoricalReceiptIntegrityError", "HistoricalSourceIntegrityError", "HistoricalGDIntegrityError",
                                    "P1RIntegrityError", "SuccessorIntegrityError", "BG8IntegrityError", "P2IntegrityError", "ClassReferenceIntegrityError", "BackgroundArchiveError", "FreshBackgroundError", "BackgroundCorrectionError", "BackgroundQualificationError"}:
            category = "INTEGRITY_FAILURE"
        elif type(exc).__name__ == "InvalidHistoricalRunSpec":
            category = "INVALID_HISTORICAL_SPEC"
        elif type(exc).__name__ == "HistoricalExecutionError":
            category = "HISTORICAL_NUMERICAL_EXECUTION_ERROR_NOT_THEORY_FALSIFICATION"
        emit({"status": "FAIL_CLOSED", "failure_category": category,
              "error_type": type(exc).__name__, "message": str(exc)})
        return 2
