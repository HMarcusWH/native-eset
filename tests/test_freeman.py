"""Freeman controls for the frozen J2141 development data, issues #11 #12 #82 #84."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np

from native_eset.historical.freeman import Slit, minimax, pair_bounds, ring_v2
from native_eset.historical.hist001_source import verify_hist001_source


ROOT = Path(__file__).resolve().parents[1]


class FreemanAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT/"research/legacy/hist001"
        before = verify_hist001_source(source)
        raw = subprocess.check_output([sys.executable, str(ROOT/"tools/hist001d_d5.py")])
        cls.report = json.loads(raw)
        cls.frozen, cls.fixed, cls.quarter, cls.photometric = cls.report["scenarios"]
        if before != verify_hist001_source(source):
            raise AssertionError("source tree changed")

    def test_ring_and_far_field(self):
        rows = self.frozen["rings"]
        self.assertEqual(len(rows), 10)
        self.assertLess(max(abs(r["relative_error"]) for r in rows), 2e-10)
        self.assertAlmostEqual(rows[-1]["rv2_over_gm_frozen"], .250112712, places=8)
        self.assertAlmostEqual(rows[-1]["rv2_over_gm_ring"], 1.000450847, places=8)

    def test_regression_and_dependency(self):
        self.assertEqual(self.frozen["rotation_sha256"], self.quarter["rotation_sha256"])
        self.assertNotEqual(self.frozen["rotation_sha256"], self.fixed["rotation_sha256"])
        self.assertEqual(len({s["kinematic_input_sha256"] for s in self.report["scenarios"]}), 4)
        for row, chi, radius, mass, count in (
            (self.frozen, 1.108721, .992112, 6.344180, 6),
            (self.fixed, 2710.947633, 3.044254, 12.256491, 0),
            (self.quarter, 1.108721, .283847, 4.875711, 2),
            (self.photometric, 17435.810186, 3.755796, 32.462025, 0),
        ):
            self.assertAlmostEqual(row["velocity_reduced_chi2"], chi, delta=2e-5)
            self.assertAlmostEqual(row["radius_arcsec"], radius, delta=2e-6)
            self.assertAlmostEqual(row["mass_observed_aperture_1e10_msun"], mass, delta=2e-6)
            self.assertEqual(row["set_a"]["both_cuts"], count)
            self.assertEqual(len(row["sign_change_cells_kpc"]), 7)
            self.assertFalse(row["unbracketed"])
        self.assertGreater(self.fixed["radius_pull"], 24)
        self.assertLess(self.quarter["radius_pull"], -6)

    def test_direct_minimax(self):
        v = self.fixed["velocity"]
        self.assertEqual(len(v["all_pairs"]), 36)
        self.assertEqual(v["strongest"]["radii_kpc"], [7.22, 11.56])
        self.assertAlmostEqual(v["strongest"]["lower_bound"], 4.747227802)
        lp = v["direct"]
        self.assertAlmostEqual(lp["max_pull"], v["strongest"]["lower_bound"])
        a = np.array(lp["witness"])
        self.assertTrue(np.all(np.diff(a) >= -1e-10))
        self.assertGreaterEqual(a.min(), 1-1e-10)
        self.assertLessEqual(a.max(), math.sqrt(20)+1e-10)
        pred = a*v["baryonic_km_s"][1:]
        actual = (pred-v["data_km_s"][1:])/v["sigma_km_s"][1:]
        self.assertAlmostEqual(max(abs(actual)), lp["dual_lower"])

    def test_slit_model_and_finite_grid_convergence(self):
        for scenario, expected in ((self.fixed, 7.10562891), (self.photometric, 1.53153114)):
            v = scenario["velocity"]
            self.assertEqual(v["outer_rows"], 6)
            last = v["grids"][-1]
            self.assertAlmostEqual(last["outer_minimax"]["max_pull"], expected, delta=1e-6)
            for grid in v["grids"]:
                opt = grid["outer_minimax"]
                self.assertEqual(opt["status"], 0)
                self.assertLess(opt["attainment_error"], 2e-7)
                self.assertAlmostEqual(opt["max_pull"], opt["dual_lower"], delta=2e-7)
                self.assertAlmostEqual(opt["max_pull"], expected, delta=1e-4)
                self.assertGreater(grid["frozen_gate_chi2_outer"], 1e4)
        bound = self.fixed["velocity"]["grids"][-1]["outer_bound"]
        self.assertEqual(bound["arcsec"], [2.37, 4.74])
        self.assertAlmostEqual(bound["lower_bound"], 7.10562891)

    def test_no_promotion(self):
        self.assertFalse(self.report["holdout_scored"])
        self.assertFalse(self.report["weyl_lensing_derived"])
        self.assertFalse(self.report["physical_provider_admitted"])
        self.assertEqual(self.report["joint"]["joint_status"], "BLOCKED")
        self.assertIn("rotation", self.report["joint"]["excluded"])
        self.assertEqual(len(self.report["set_a_shared_measurements"]), 6)
        for graph in self.report["set_a_shared_measurements"].values():
            self.assertEqual(graph["joint_status"], "BLOCKED")
            self.assertIn("sigma_sie", graph["excluded"])
        self.assertEqual(self.report["theory_status"], "DISTINCT_HISTORICAL_THEORY")
        self.assertEqual(len(self.report["outstanding"]), 8)
        self.assertFalse(self.report["native_v172_equivalence_proved"])


class NumericalControls(unittest.TestCase):
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            pair_bounds([1, 1], [1, 2], [1, 1], [1, 1])
        with self.assertRaises(ValueError):
            ring_v2(-1)
        with self.assertRaises(ValueError):
            minimax([[1]], [1], [0])
        with self.assertRaises(ValueError):
            Slit(seeing_fwhm=0).operator([0], 10, 32)

    def test_slit_symmetry_and_lp_box(self):
        _, matrix = Slit().operator([-1, 0, 1], 120, 128)
        np.testing.assert_allclose(matrix[0], -matrix[2], atol=1e-14)
        np.testing.assert_allclose(matrix[1], 0, atol=1e-14)
        self.assertAlmostEqual(minimax([[1]], [0], [1])["max_pull"], 1)
        self.assertAlmostEqual(minimax([[1]], [5], [1])["max_pull"], 5-math.sqrt(20))
