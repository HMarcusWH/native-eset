"""Navigation and receipt checks for the eight optional planning packets."""
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = runpy.run_path(str(ROOT/"tools/project_plan.py"))
DEPENDENCIES = {
    "SF-1": [],
    "SF-2": ["SF-1"],
    "SF-3": ["SF-1", "SF-2"],
    "SF-4": ["SF-1", "SF-2"],
    "SF-5": ["SF-2", "SF-3", "SF-4"],
    "SF-6": ["SF-5"],
    "SF-7": ["SF-5"],
    "SF-8": ["SF-6", "SF-7"],
}


class ProgrammeTest(unittest.TestCase):
    def test_packet_contracts_and_limits(self):
        plan = PLAN["read_plan"](ROOT)
        order = PLAN["validate"](plan, ROOT)
        packets = PLAN["unique_index"](plan["packets"])
        self.assertEqual(packets["STRONG-FIELD"]["status"], "SCIENCE_BLOCKED")
        self.assertEqual({name for name in packets if name.startswith("SF-")}, set(DEPENDENCIES))
        manual = (ROOT/"docs/STRONG_FIELD_PROGRAMME.md").read_text(encoding="utf-8")
        build = (ROOT/"docs/BUILD_PLAN.md").read_text(encoding="utf-8")
        for stage, prerequisites in DEPENDENCIES.items():
            row = packets[stage]
            self.assertEqual(row["group"], "STRONG-FIELD")
            self.assertEqual(row["depends_on"], prerequisites)
            self.assertTrue(all(order.index(d) < order.index(stage) for d in prerequisites))
            self.assertIn(row["status"], {"REVIEW_PENDING", "RESEARCH_PENDING", "SCIENCE_BLOCKED"})
            self.assertIn("V172", row["source_ids"])
            self.assertIn("docs/STRONG_FIELD_PROGRAMME.md", row["repo_paths"])
            self.assertIn("## " + stage + " —", manual)
            self.assertIn("| " + stage + " | STRONG-FIELD | " + row["status"] + " |", build)
            for k in ("action", "acceptance", "limit"):
                self.assertIn(row[k], build)
        self.assertTrue(set(DEPENDENCIES).isdisjoint(plan["recommended_after_release"]))

    def test_source_pins_and_reporting(self):
        from unittest.mock import patch
        from native_eset.strong_field import comparison

        sources = PLAN["unique_index"](PLAN["read_plan"](ROOT)["sources"])
        # Keep this contract check separate from the full integration run.
        with patch.object(comparison, "run_campaign", return_value={"scope": "TEST_DOUBLE"}):
            result = runpy.run_path(str(ROOT/"tools/strong_field.py"))["report"]()
        self.assertEqual(result["matched_echo"]["scope"], "TEST_DOUBLE")
        pins = result["settings"]["source_sha256"]
        self.assertEqual(pins["V172"], sources["V172"]["sha256"])
        self.assertEqual(pins["SF-V134"], sources["SF-V134"]["sha256"])
        self.assertEqual(len(sources["SF-VACUUM"]["members"]), 6)
        self.assertIn(pins["SF-VACUUM-V"], sources["SF-VACUUM"]["members"][4])
        self.assertFalse(result["physical_provider_admitted"])
        self.assertEqual(result["gr_controls"]["role"], "EXTERNAL_REFERENCE_CONTROL_ONLY")
        self.assertEqual(result["scope"], "NON_CANONICAL_PROPOSALS")
        self.assertNotIn("NaN", json.dumps(result, allow_nan=False))

    def test_diagnostics_replay_and_main_retention(self):
        ci = (ROOT/".github/workflows/ci.yaml").read_text(encoding="utf-8")
        for tool, filename in (("strong_field", "strong_field"), ("hist001d_d5", "freeman_d5")):
            prefix = "python tools/" + tool + ".py "
            target = " runs/diagnostics/" + filename + ".json"
            self.assertLess(ci.index(prefix+"--out"+target), ci.index(prefix+"--verify"+target))
        self.assertIn("sha256sum --check SHA256SUMS", ci)
        self.assertIn("path: runs/diagnostics/", ci)
        self.assertIn("github.event_name == 'push'", ci)
