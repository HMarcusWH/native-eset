"""Offline diagnostic contracts for issue 82."""
from dataclasses import replace
from pathlib import Path
import runpy
import subprocess
import sys
import json
import unittest

from native_eset.evidence.observable_graph import (
    Observable, aperture_covariance, audit, covariance_report, propagate,
)

D3 = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools/hist001d_d3.py"))
SHA = "a" * 64


class Dependencies(unittest.TestCase):
    def test_six_lenses(self):
        r = D3["report"]()
        self.assertEqual(r["joint_status"], "BLOCKED")
        self.assertFalse(r["holdout_scored"])
        self.assertEqual(len(r["rows"]), 6)
        mass = [-0.27743984, 1.08014741, 0.24051621, 0.17230907, 1.31653849, 1.37564458]
        sie = [0.08413671, 0.34711213, 0.42964160, 0.47560879, 0.68100248, 0.60552000]
        for row, m, s in zip(r["rows"], mass, sie):
            self.assertAlmostEqual(row["mass_percent"], m, places=7)
            self.assertAlmostEqual(row["sie_percent"], s, places=7)
            self.assertEqual(row["joint_request"]["shared_sources"], [row["lens"] + "/lens imaging"])
            self.assertEqual(row["joint_request"]["joint_status"], "BLOCKED")
        self.assertEqual(r["comparisons"]["setA_center.csv"]["both_cuts"], 6)
        self.assertEqual(r["comparisons"]["setA_spherical.csv"]["both_cuts"], 2)
        self.assertEqual(r["archived_controls"]["milder_structured_half_circularization"]["n_both_pass"], 2)

    def test_d2d_receipt(self):
        tool = Path(__file__).resolve().parents[1] / "tools/hist001d_d3.py"
        raw = subprocess.check_output([sys.executable, str(tool), "--d2d"])
        result = json.loads(raw)
        for n in (180, 360, 720, 1440, 2880, 5760, 11520):
            row = result["comparisons"][f"D2d_{n}"]
            self.assertEqual(row["radius_only"], 3)
            self.assertEqual(row["mass_only"], 5 if n == 180 else 6)
            self.assertEqual(row["both_cuts"], 3)

    def test_duplicates_cannot_change_comparison(self):
        g = D3["graph"]("fixture")
        g["copy"] = Observable("derived", "arcsec", ("radius",))
        def compare(terms):
            decision = audit(g, terms)
            self.assertEqual(decision["joint_status"], "SINGLE_SUMMARY_ONLY")
            return [sum(model[t]**2 for t in decision["included"]) for model in
                    (dict(radius=1, copy=1, sigma_sie=4), dict(radius=2, copy=2, sigma_sie=0))]
        self.assertEqual(compare(("radius",)), compare(("copy", "radius", "sigma_sie")))
        self.assertEqual(audit(g, ("sigma_sie",))["joint_status"], "BLOCKED")

    def test_ancestry(self):
        g = D3["graph"]("fixture")
        g["alias"] = replace(g["image"], role="CALIBRATION")
        self.assertEqual(audit(g, ("radius",))["included"], [])
        for bad in (replace(g["image"], role="HELD_OUT_VALIDATION"),
                    Observable("derived", "1", ("missing",)), Observable("derived", "1", ("mass",))):
            with self.assertRaises(ValueError):
                audit(dict(g, image=bad), ("radius",))

    def test_covariance(self):
        axes = (("radius", "arcsec"), ("mass", "1e10 Msun"))
        for bad in ([[1, 2], [2, 1]], [[1, 0], [1, 1]], [[float("nan")]], [[1, 0], [0, 0]]):
            with self.assertRaises(ValueError):
                covariance_report(bad, axes, axes, SHA)
        for actual, digest in ((axes[::-1], SHA), (axes, ""), ((("radius", "rad"), axes[1]), SHA)):
            with self.assertRaises(ValueError):
                covariance_report([[1, 0], [0, 1]], actual, axes, digest)
        c = propagate([[1]], axes[:1], axes[:1], SHA, [[1], [2]])
        self.assertEqual(covariance_report(c, axes, axes, SHA)["status"], "BLOCKED_REDUNDANT")
        inp = (axes[0], ("scale", "kpc/arcsec"), axes[1])
        out = aperture_covariance([[1, 0, 0], [0, 1, 0], [0, 0, 1]], inp, SHA, 2, 3, 4)
        self.assertEqual(out.tolist(), [[1, -12], [-12, 209]])

    def test_covariance_fails_closed_before_conversion(self):
        import numpy as np

        axes = (("a", "1"), ("b", "1"))
        for bad in (np.ma.array(np.eye(2), mask=[[0, 1], [1, 0]]),
                    np.array([[1, 2j], [-2j, 1]]), np.eye(2, dtype=bool),
                    [[1, float("nan")], [0, 1]]):
            with self.assertRaises(ValueError):
                covariance_report(bad, axes, axes, SHA)
            with self.assertRaises(ValueError):
                propagate(np.eye(2), axes, axes, SHA, bad)
        for bad in (("ab", "cd"), (("a", " "), ("b", "1"))):
            with self.assertRaises(ValueError):
                covariance_report(np.eye(2), bad, bad, SHA)

    def test_blocked_input_cannot_generate_negative_variance(self):
        axes = (("a", "1"), ("b", "1"))
        for cross in (1, 1 + 2e-13):
            matrix = [[1, cross], [cross, 1]]
            self.assertEqual(covariance_report(matrix, axes, axes, SHA)["status"], "BLOCKED_REDUNDANT")
            with self.assertRaises(ValueError):
                propagate(matrix, axes, axes, SHA, [[1e6, -1e6]])
        # Correlated inputs in very different units, with the same physical sensitivity.
        c = propagate([[1e-12, 0.5], [0.5, 1e12]], axes, axes, SHA, [[1e6, -1e-6]])
        self.assertAlmostEqual(c[0, 0], 1)

    def test_shared_nuisance_and_alias_identity(self):
        g = D3["graph"]("fixture")
        self.assertEqual(audit(g, ("radius", "mass"))["shared_nuisance"],
                         ["SIE", "light subtraction", "shear"])
        self.assertIn("H0", audit(g, ("mass",))["nuisance"]["mass"])
        for invalid in (" ", g["image"].source + " "):
            with self.assertRaises(ValueError):
                audit(dict(g, image=replace(g["image"], source=invalid)), ("radius",))
