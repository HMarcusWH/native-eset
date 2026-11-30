#!/usr/bin/env python3
"""Read-only, noncanonical development navigation. Never admits physics."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1]
PLAN = "registry/build_plan.json"
AUTHORITY = "NONCANONICAL_PLANNING_ONLY"
STATUSES = {
    "INTEGRATED", "RELEASE_PENDING", "INTEGRATION_PENDING",
    "READY_FOR_BOUNDED_IMPORT", "SOURCE_RECOVERY", "REVIEW_PENDING",
    "IMPLEMENTATION_PENDING", "RESEARCH_PENDING", "OWNER_REQUIRED",
    "SCIENCE_BLOCKED", "VALIDATION_BLOCKED",
}
RAW_OPEN = {"OPEN", "OPEN_BLOCKING", "BLOCKED"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_index(rows):
    require(isinstance(rows, list) and all(isinstance(r, dict) for r in rows),
            "expected object list")
    ids = [r.get("id") for r in rows]
    require(all(isinstance(x, str) and x for x in ids), "missing ID")
    require(len(ids) == len(set(ids)), "duplicate ID")
    return dict(zip(ids, rows))


def read_plan(root=ROOT):
    def no_duplicates(pairs):
        obj = {}
        for k, v in pairs:
            require(k not in obj, "duplicate JSON key")
            obj[k] = v
        return obj

    path = root / PLAN
    require(path.is_file() and path.stat().st_size <= 500_000, "missing or oversized plan")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)


def checked_path(root, name):
    require(isinstance(name, str) and name and "\\" not in name, "unsafe repository path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and ".." not in path.parts, "unsafe repository path")
    target = root.joinpath(*path.parts)
    require(target.is_file() and target.resolve().is_relative_to(root.resolve()),
            "missing or unsafe repository anchor: " + name)


def validate(plan, root=ROOT):
    require(plan.get("schema") == "NATIVE_ESET_BUILD_NAVIGATION_V1", "wrong schema")
    require(plan.get("authority") == AUTHORITY, "not a navigation-only plan")
    require(set(plan["status_vocabulary"]) == STATUSES, "wrong planning vocabulary")
    sources = unique_index(plan["sources"])
    packets = unique_index(plan["packets"])
    require(bool(sources) and bool(packets), "empty plan")
    for s in sources.values():
        require(all(isinstance(s.get(k), str) and s[k] for k in ("title", "location", "evidence")),
                "source locator incomplete")
        h = s.get("sha256")
        require(h is None or isinstance(h, str) and re.fullmatch(r"[a-f0-9]{64}", h),
                "bad source digest")
    for p in packets.values():
        require(p["status"] in STATUSES, "invalid planning status")
        require(all(isinstance(p.get(k), str) and p[k]
                    for k in ("group", "action", "acceptance", "limit")), "packet contract incomplete")
        for field in ("depends_on", "source_ids", "repo_paths"):
            values = p[field]
            require(isinstance(values, list) and all(isinstance(v, str) for v in values)
                    and len(values) == len(set(values)), "invalid or repeated packet reference")
        require(bool(p["source_ids"]) and all(x in sources for x in p["source_ids"]),
                "missing source reference")
        require(all(x in packets and x != p["id"] for x in p["depends_on"]), "bad dependency")
        require(bool(p["repo_paths"]), "missing repository anchors")
        for path in p["repo_paths"]:
            checked_path(root, path)

    active, completed, order = set(), set(), []

    def visit(pid):
        require(pid not in active, "planning dependency cycle")
        if pid in completed:
            return
        active.add(pid)
        for dep in sorted(packets[pid]["depends_on"]):
            visit(dep)
        active.remove(pid)
        completed.add(pid)
        order.append(pid)

    for pid in sorted(packets):
        visit(pid)
    require(all(pid in packets for pid in plan["recommended_after_release"]), "unknown next packet")
    nav = plan["requirement_navigation"]
    groups = {p["group"] for p in packets.values()}
    prefixes = nav["prefixes"]
    require(all(r["prefix"].startswith("eset:requirement:") and r["group"] in groups
                for r in prefixes), "invalid requirement navigation prefix")
    for i, a in enumerate(prefixes):
        for b in prefixes[i + 1:]:
            require(not (a["prefix"].startswith(b["prefix"]) or b["prefix"].startswith(a["prefix"])),
                    "overlapping requirement navigation prefixes")
    require(set(nav["group_counts"]) <= groups and
            sum(nav["group_counts"].values()) == nav["expected_raw_count"],
            "requirement group count mismatch")
    lock = json.loads((root / "config/graph_snapshot.lock.json").read_text(encoding="utf-8"))
    require(lock["graph_sha256"] == plan["baseline"]["canonical_graph_sha256"] and
            lock["release_version"] == plan["baseline"]["canonical_graph_release"],
            "graph lock changed: reconcile navigation against the new authority")
    return order


def requirement_navigation(records, plan):
    """Classify all typed requirements, never infer scientific entailment."""
    rows = []
    ids = set()
    for r in records:
        if r.get("type") != "Requirement":
            continue
        rid = r["id"]
        require(rid not in ids, "duplicate requirement")
        ids.add(rid)
        groups = [rule["group"] for rule in plan["requirement_navigation"]["prefixes"]
                  if rid.startswith(rule["prefix"])]
        require(len(groups) == 1, "unmapped or ambiguous requirement: " + rid)
        rows.append({"id": rid, "raw_status": r.get("status", "MISSING"), "navigation_group": groups[0]})
    return sorted(rows, key=lambda x: x["id"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", help="inspect one exact work packet")
    parser.add_argument("--graph-dir", type=Path, help="authorized private sealed 31-partition graph; read only")
    args = parser.parse_args()
    try:
        plan = read_plan()
        order = validate(plan)
        packets = unique_index(plan["packets"])
        sources = unique_index(plan["sources"])
        report = {"authority": AUTHORITY, "status": "NAVIGATION_STRUCTURE_PASS_NOT_SCIENCE",
                  "baseline": plan["baseline"], "packet_count": len(packets),
                  "source_count": len(sources), "recommended_after_release": plan["recommended_after_release"]}
        if args.packet:
            require(args.packet in packets, "unknown packet")
            packet = packets[args.packet]
            report["packet"] = packet
            report["sources"] = [sources[i] for i in packet["source_ids"]]
        else:
            report["packets"] = [{"id": pid, "status": packets[pid]["status"],
                                  "depends_on": packets[pid]["depends_on"]} for pid in order]
        if args.graph_dir:
            from native_eset.graph.snapshot import GraphSnapshot

            snapshot = GraphSnapshot.load(args.graph_dir, ROOT / "config/graph_snapshot.lock.json")
            rows = requirement_navigation(snapshot.all_records(), plan)
            nav = plan["requirement_navigation"]
            groups = Counter(r["navigation_group"] for r in rows)
            opened = sum(r["raw_status"] in RAW_OPEN for r in rows)
            require(snapshot.graph_sha256 == plan["baseline"]["canonical_graph_sha256"],
                    "graph identity mismatch")
            require(len(rows) == nav["expected_raw_count"] and opened == nav["expected_raw_open_count"]
                    and dict(groups) == nav["group_counts"], "requirement coverage changed")
            report["private_graph_requirements"] = {"raw_count": len(rows), "raw_open_count": opened,
                                                    "groups": dict(groups), "rows": rows,
                                                    "note": "local read-only raw statuses, not resolver verdicts"}
        print(json.dumps(report, indent=2, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError, ImportError) as exc:
        print(json.dumps({"authority": AUTHORITY, "status": "NAVIGATION_FAIL_CLOSED", "error": str(exc)}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
