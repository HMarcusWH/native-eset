"""Planning consistency checks; no scientific provider is admitted here."""
import copy
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1]
NS = runpy.run_path(str(ROOT / "tools/project_plan.py"), run_name="_eset_plan_test")


def test_checked_in_plan_is_navigation_only():
    plan = NS["read_plan"](ROOT)
    order = NS["validate"](plan, ROOT)
    assert len(order) == len(plan["packets"])
    assert plan["authority"] == "NONCANONICAL_PLANNING_ONLY"
    assert order.index("NATIVE-001-P1R") < order.index("NATIVE-001-SUCCESSOR")
    assert order.index("MICRO-001-BG8") < order.index("MICRO-001-P2")
    assert order.index("PERT-001-COEFF") < order.index("PERT-001-RUNTIME")


@pytest.mark.parametrize("defect", [
    "duplicate", "missing_source", "unknown_dependency", "cycle", "bad_status",
    "missing_path", "traversal", "prefix_overlap", "forged_authority", "wrong_graph", "bad_count",
])
def test_bad_plan_fails_closed(defect):
    plan = copy.deepcopy(NS["read_plan"](ROOT))
    p = plan["packets"][0]
    if defect == "duplicate":
        plan["packets"].append(copy.deepcopy(p))
    elif defect == "missing_source":
        p["source_ids"].append("MISSING")
    elif defect == "unknown_dependency":
        p["depends_on"].append("MISSING")
    elif defect == "cycle":
        p["depends_on"] = ["HIST-002-GD"]
    elif defect == "bad_status":
        p["status"] = "PHYSICAL_PROVIDER_ADMITTED"
    elif defect == "missing_path":
        p["repo_paths"].append("docs/not_present.md")
    elif defect == "traversal":
        p["repo_paths"].append("../README.md")
    elif defect == "prefix_overlap":
        plan["requirement_navigation"]["prefixes"].append(
            {"prefix": "eset:requirement:fth5-closure", "group": "FTH5"})
    elif defect == "forged_authority":
        plan["authority"] = "PHYSICAL_PROVIDER_ADMITTED"
    elif defect == "wrong_graph":
        plan["baseline"]["canonical_graph_sha256"] = "0" * 64
    elif defect == "bad_count":
        plan["requirement_navigation"]["expected_raw_count"] += 1
    with pytest.raises(ValueError):
        NS["validate"](plan, ROOT)


def test_typed_requirement_navigation_includes_branch_records():
    plan = NS["read_plan"](ROOT)
    records = [
        {"id": "eset:requirement:fth5-closure", "type": "Requirement", "status": "OPEN"},
        {"id": "eset:requirement:p3-example", "type": "Requirement", "status": "OPEN_BLOCKING"},
        {"id": "example-equation", "type": "Equation"},
    ]
    rows = NS["requirement_navigation"](records, plan)
    assert len(rows) == 2
    assert {r["navigation_group"] for r in rows} == {"FTH5", "PERT-001"}
    assert rows[0]["raw_status"] == "OPEN"
    with pytest.raises(ValueError):
        NS["requirement_navigation"](records + [{"id": "eset:requirement:new-unknown",
                                                   "type": "Requirement"}], plan)
