"""Physics and failure controls for optional diagnostics, including a SciPy cross-check."""
from dataclasses import replace
import math
import unittest

from native_eset.strong_field.collapse import ContractingFluid, Echo, contract, echo_history
from native_eset.strong_field.comparison import (
    _label, compare_profile, gate_extrema, integral_reference, matched_history,
)
from native_eset.strong_field.diagnostics import (
    focusing, gr_threshold_control, kerr_probe, radiation_difference,
    stress_and_lapse, transverse_length, wave_beam,
)
from native_eset.strong_field.transport import (
    FullLaw, exponential_step, gate_variation, historical_gate, historical_target,
    local_screen, native_gate, weyl_diagnostics,
)


class GateTest(unittest.TestCase):
    def test_signed_pole_and_domains(self):
        for n in (1, 3, 2.5, True, 0, -2):
            with self.assertRaises(ValueError):
                historical_gate(-1, 1, n)
        for k in (0, .1, 1, 2, 1e200):
            self.assertEqual(historical_gate(-k, 1), historical_gate(k, 1))
            self.assertEqual(native_gate(-k, 0, 1), historical_gate(k, 1))
        self.assertEqual(historical_gate(-1, 1), .5)
        self.assertEqual(native_gate(-3, 4, 5, 2.5), .5)
        with self.assertRaises(ArithmeticError):
            native_gate(1e-200, 0, 1)
        for bad in (float("nan"), float("inf"), -1, 0):
            with self.assertRaises(ValueError):
                native_gate(1, 0, bad)

    def test_variation(self):
        self.assertEqual(gate_variation(0, 0, 2, 1, 1), 0)
        h = 1e-5
        for ir, ip in [(-3., 4.), (0, 1), (10, -5)]:
            numerical = (native_gate(ir+h, ip-2*h, 3) - native_gate(ir-h, ip+2*h, 3))/(2*h)
            self.assertAlmostEqual(gate_variation(ir, ip, 1, -2, 3), numerical, places=9)

    def test_weyl_and_ricci_blind_spots(self):
        diag = weyl_diagnostics(1, 1, 1)
        self.assertEqual(diag["C2"], 0)
        self.assertEqual(diag["eight_W_n"], 16)
        self.assertEqual(native_gate(0, 0, 1), 0)
        self.assertGreater(native_gate(0, 1, 1), 0)
        self.assertEqual(weyl_diagnostics(0, 0, 1)["W_n"], 0)
        self.assertGreater(native_gate(1, 0, 1), 0)


class TransportTest(unittest.TestCase):
    def test_saturation_and_memory(self):
        for theta in (-1e100, -1, 0, .2, 1e50):
            for gate in (0, .3, 1):
                target = historical_target(theta, .5, 1, 2, gate)
                self.assertLessEqual(abs(target), 3)
                for dt in (0, 1e-14, 1, 1e4):
                    self.assertLessEqual(abs(exponential_step(-1, target, 1, dt)), 3)
        self.assertAlmostEqual(exponential_step(1, 0, 1, 1), math.exp(-1))
        self.assertEqual(exponential_step(1, 2, 0, .5), 2)
        self.assertAlmostEqual(exponential_step(1, 0, -1, 1), math.e)
        with self.assertRaises(ValueError):
            historical_target(1, 1, 1, -1, 1)

    def test_full_law_entropy_and_residual(self):
        law = FullLaw(-2, 2, 4, 3, .5, .25, 1)
        # 2 Pi' + Pi = 4 - Pi*(-2+1-0.5)
        audit = law.audit(1, 2.25)
        self.assertEqual(audit["full_residual"], 0)
        self.assertEqual(audit["simple_residual"], 1.5)
        self.assertEqual(audit["entropy_production"], 1/6)
        self.assertEqual(audit["work"], 2)
        self.assertNotEqual(replace(law, dot_gate=0).audit(1, 2.25)["full_residual"], 0)

    def test_specific_entropy_coordinates(self):
        law = FullLaw(-2, 2, 4, 3, .5, .25, 1)
        b = 5
        row = law.entropy_coordinates(1, b)
        self.assertAlmostEqual(row["y"]**2/2, law.audit(1, 2.25)["entropy_correction"]/b)
        d_log_scale = (-law.theta + law.dot_gate/law.gate - law.log_base_rate)/2
        self.assertAlmostEqual(row["pi_per_y"]*(row["dot_y"] + row["y"]*d_log_scale), 2.25)
        with self.assertRaises(ValueError):
            replace(law, gate=0, dot_gate=0).entropy_coordinates(0, b)

    def test_off_and_invalid(self):
        off = FullLaw(-1, 1, 1, 1, 0, 0, 0)
        self.assertFalse(off.audit(0, 0)["active"])
        with self.assertRaises(ValueError):
            off.audit(.1, 0)
        with self.assertRaises(ValueError):
            off.coefficients()
        with self.assertRaises(ValueError):
            replace(off, dot_gate=.1)
        with self.assertRaises(ValueError):
            replace(off, temperature=0)
        self.assertFalse(local_screen(1, 1, 0, 1, .1, 0, off)["speed_screen"])
        with self.assertRaises(ValueError):
            local_screen(1, 1, 0, 0, 0, -1, off)

    def test_echo_convergence_and_tangents(self):
        spec = Echo()
        runs = [echo_history(spec, 6, steps) for steps in (128, 256, 512)]
        perturbed = echo_history(spec, 6, 512, .001)
        for key in ("legacy", "full"):
            p = key + "_pi"
            x, y, z = [run[-1][p] for run in runs]
            self.assertLess(abs(y-z), abs(x-y)/3)
            factor = math.prod(row[key + "_return"] for row in runs[-1])
            self.assertAlmostEqual(perturbed[-1][p] - z, .001 * factor, places=12)
        last = runs[-1][-1]
        self.assertLess(last["legacy_pi"], last["target_bound"])
        self.assertGreater(last["full_pi"], last["target_bound"])
        self.assertLess(last["legacy_direct_ratio"], 2e-5)
        self.assertAlmostEqual(last["tau_over_rho"], 3*spec.alpha/spec.q, places=6)
        growing = echo_history(replace(spec, growth=spec.nu/2), 6, 512)[-1]
        self.assertGreater(growing["legacy_direct_ratio"], .001)

    def test_shear_and_curvature_derivatives(self):
        m = ContractingFluid(shear0=(.2, -.2, 0.))
        with self.assertRaises(ValueError):
            replace(m, shear0=(1., 1., 1.))
        u, e, x, eps = .2, 2., .0002, 1e-5
        _, ir, log_u, log_x, s2, e2 = m.geometry(u, e, x)
        # Independent Ricci/Weyl decomposition, I_P=0.
        p = e*(m.gamma+x)
        self.assertAlmostEqual(ir, 8*e2 + 2*(e**2+3*p**2) - (e-3*p)**2/3)
        self.assertAlmostEqual(s2, .08*math.exp(6*u))
        slope = 3*(1+m.gamma+x)
        def log_ir(du, dx):
            return math.log(m.geometry(u+du, e*math.exp(slope*du), x+dx)[1])
        self.assertAlmostEqual(log_u, (log_ir(eps, 0)-log_ir(-eps, 0))/(2*eps), places=7)
        self.assertAlmostEqual(log_x, (log_ir(0, eps)-log_ir(0, -eps))/(2*eps), places=7)
        history = contract(m, 2, 256)
        self.assertLess(history[0]["shear_fraction"], .04)
        self.assertGreater(history[-1]["shear_fraction"], .68)
        self.assertLess(max(abs(r["entropy_balance"]) for r in history), 1e-9)
        self.assertLess(max(abs(r["constraint"]) for r in history), 1e-14)
        self.assertGreater(history[-1]["unit_frequency_ric_kk"], 0)

    def test_independent_entropy_variable_solver(self):
        """Check RK4 and the implicit gate derivative using different coordinates and curvature."""
        from scipy.integrate import solve_ivp
        from scipy.optimize import brentq

        for shear in (0., .2):
            def transformed(u, state):
                # Y = Pi sqrt(tau/(b Z T)). No partial of I_R appears here.
                energy, y, _ = state
                d = shear*math.exp(3*u)
                h = math.sqrt((energy + d*d)/3)
                tau = .3/math.sqrt(9*h*h+.01)
                e2 = 2*h*h*d*d + 2*d**4/3

                def factor(x):
                    pressure = energy*(1/3+x)
                    ir = 8*e2 + 2*(energy**2 + 3*pressure**2) - (energy-3*pressure)**2/3
                    return math.sqrt((.001*4/3)*ir**2/(ir**2+900))

                x = brentq(lambda v: v-y*factor(v), -.1, .1, xtol=1e-16)
                return 3*energy*(4/3+x), 3*factor(x)-y/(tau*h), 1/h

            reference = solve_ivp(transformed, (0, 2), [1, 0, 0], method="DOP853",
                                  rtol=3e-13, atol=2e-15, dense_output=True)
            self.assertTrue(reference.success)
            history = contract(ContractingFluid(shear0=(shear, -shear, 0.)), 2, 256)
            for row in history:
                energy, y, t = reference.sol(row["u"])
                self.assertLessEqual(row["Re"], .0004 + 1e-12)
                self.assertLess(abs(row["energy"]/energy-1), 1e-9)
                self.assertLess(abs(row["proper_time"]-t), 1e-9)
                self.assertLess(abs(row["active_entropy_coordinates"]["y"]-y), 1e-8)

    def test_coupled_toy_and_gr_limit(self):
        control = contract(ContractingFluid(cm2=0), 2, 256)[-1]
        self.assertAlmostEqual(control["energy"], math.exp(8))
        self.assertAlmostEqual(control["proper_time"], math.sqrt(3)*(1-math.exp(-4))/2, places=9)
        self.assertEqual(control["pi"], 0)
        runs = [contract(ContractingFluid(), 2, n) for n in (64, 128, 256)]
        for row in runs[-1]:
            self.assertLess(abs(row["work_balance"]), 1e-12)
            self.assertLess(abs(row["entropy_balance"]), 1e-9)
            self.assertLess(abs(row["scaled_full_residual"]), 1e-13)
            self.assertTrue(row["speed_screen"])
            self.assertFalse(row["active_principal_symbol_proved"])
            self.assertGreaterEqual(row["pi"], 0)
        a, b, c = [run[-1]["proper_time"] for run in runs]
        self.assertLess(abs(b-c), abs(a-b)/12)
        self.assertGreater(runs[-1][-1]["energy"], control["energy"])
        self.assertLess(c, control["proper_time"])


class MatchedEchoTest(unittest.TestCase):
    def test_baseline_convergence_and_legacy_columns(self):
        profile = compare_profile(Echo(), 1., "local-test")
        self.assertTrue(profile["baseline"])
        self.assertEqual(profile["endpoint_test"], "PASS")
        self.assertEqual([row["steps"] for row in profile["convergence"]], [256, 512, 1024, 2048])
        self.assertTrue(all(profile["strictly_decreasing"].values()))
        self.assertLess(max(profile["convergence"][-1]["final_abs_error"].values()), 1e-8)
        endpoint = profile["reference"][-1]["pi"]
        for key, expected in zip("ABC", (.014530169751, .014648943956, .021992966980)):
            self.assertAlmostEqual(endpoint[key], expected, delta=2e-12)
        # Regression of arm A and C against the separate #85 path.
        for fine, original in zip(profile["periods"], echo_history(Echo(), 6, 2048)):
            self.assertEqual(fine["pi"]["A"], original["legacy_pi"])
            self.assertEqual(fine["pi"]["C"], original["full_pi"])
            self.assertEqual(fine["transfer"]["C"], original["full_return"])
            self.assertEqual(fine["transfer"]["A"], fine["transfer"]["B"])
            self.assertAlmostEqual(sum(fine["endpoint_delta"][k] for k in ("B-A", "C-B")),
                                   fine["endpoint_delta"]["C-A"])
            for p in fine["sampled_peak"].values():
                self.assertLessEqual(fine["end_s"]-1, p["s"])
                self.assertLessEqual(p["s"], fine["end_s"])

    def test_transfer_is_the_scalar_derivative(self):
        perturbation = .0003
        for d in (1., .5, .1):
            spec = Echo(growth=1.2)
            base = matched_history(spec, d, 512, cycles=3)["periods"]
            shifted = matched_history(spec, d, 512, cycles=3, initial_pi=perturbation)["periods"]
            for arm in "ABC":
                gain = 1.
                for row, other in zip(base, shifted):
                    gain *= row["transfer"][arm]
                    self.assertAlmostEqual(other["pi"][arm]-row["pi"][arm],
                                           perturbation*gain, delta=3e-13)

    def test_growth_and_dual_controls(self):
        for growth in (0., 1.2):
            spec = Echo(growth=growth)
            simple = None
            for d in (1., .5, .1):
                history = matched_history(spec, d, 2048)["periods"]
                reference = integral_reference(spec, d)
                if simple is None:
                    simple = [row["pi"]["A"] for row in history]
                self.assertEqual([row["pi"]["A"] for row in history], simple)
                for actual, ref in zip(history, reference):
                    for key in "ABC":
                        self.assertAlmostEqual(actual["pi"][key], ref["pi"][key], delta=3e-6)
                        self.assertAlmostEqual(actual["transfer"][key]/ref["transfer"][key], 1., delta=1e-5)
                self.assertEqual(reference[-1]["transfer"]["C"] > 1., growth > 0)

    def test_gate_extrema_and_scaled_derivative(self):
        spec = Echo()
        for d in (0., .1, .5, 1.):
            ext = gate_extrema(spec, d, 0)
            lo, hi = ext["minimum"], ext["maximum"]
            self.assertEqual(hi["s"], 1.)
            if d == 0:
                self.assertEqual(lo, {"s": .25, "value": 0.})
            else:
                self.assertAlmostEqual(spec.sample(lo["s"], d)["law"].gate, lo["value"])
            for j in range(201):
                val = spec.sample(j/200, d)["law"].gate
                self.assertLessEqual(lo["value"], val + 1e-15)
                self.assertLessEqual(val, hi["value"] + 1e-15)
            s, h = .217, 1e-6
            numerical = (spec.sample(s+h, d)["law"].gate-spec.sample(s-h, d)["law"].gate)/(2*h)
            row = spec.sample(s, d)
            self.assertAlmostEqual(row["rho"]*row["law"].dot_gate, numerical, delta=2e-10)

    def test_exact_zero_differs_from_nearby_samples(self):
        for s in (.25, .75, 1.25):
            event = Echo().sample(s, 0.)
            self.assertEqual(event["ir"], 0.)
            self.assertEqual(event["law"].gate, 0.)
            self.assertEqual(event["law"].dot_gate, 0.)
            with self.assertRaises(ValueError):
                event["law"].coefficients()
            self.assertGreater(Echo().sample(s, .1)["law"].gate, 0.)
            for adjacent in (s-1e-10, s+1e-10):
                self.assertGreater(Echo().sample(adjacent, 0.)["law"].gate, 0.)

    def test_first_zero_is_a_stop_even_without_a_zero_midpoint(self):
        for n in (4, 12, 256, 2048):
            row = matched_history(Echo(period=1.5), 0., n)
            self.assertEqual(row["status"], "BLOCKED_ZERO_MATCHING")
            self.assertEqual(row["event_s"], .375)
            self.assertLess(row["last_safe_s"], row["event_s"])
            self.assertEqual(row["periods"], [])
            self.assertIsNone(row["full_endpoint"])
        with self.assertRaises(ValueError):
            integral_reference(Echo(), 0.)

    def test_invalid_profiles_and_sign_reporting(self):
        for d in (-1., True, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                matched_history(Echo(), d, 16)
        for n in (0, 7, True, 16.):
            with self.assertRaises(ValueError):
                matched_history(Echo(), .1, n)
        self.assertEqual(_label(-1., (-.9, -.8)), "NEGATIVE")
        self.assertEqual(_label(0., (1e-14, -1e-14)), "TIE")
        self.assertEqual(_label(1., (-1., 1.)), "UNRESOLVED")
        self.assertEqual(_label(-2., (0., -2.)), "UNRESOLVED")

    def test_edited_report_and_unbound_settings_rejected(self):
        from pathlib import Path
        import runpy
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from native_eset.evidence.receipts import canonical_json, digest_bytes
        from native_eset.strong_field import comparison

        tool = Path(__file__).resolve().parents[1]/"tools"/"strong_field.py"
        ns = runpy.run_path(str(tool))
        # A reduced profile sweep here. CI also runs the unabridged command pair.
        with patch.object(comparison, "SCALES", (1.,)), patch.object(comparison, "GROWTH_EXTENSION", ()):
            payload = ns["report"]()
            self.assertEqual(payload["run_id"], digest_bytes(canonical_json(payload["settings"])))
            self.assertFalse(payload["physical_provider_admitted"])
            self.assertFalse(payload["matched_echo"]["backreaction"])
            self.assertEqual(payload["matched_echo"]["zero_dual"]["status"], "BLOCKED_ZERO_MATCHING")
            with TemporaryDirectory() as tmp:
                file = Path(tmp)/"report.json"
                file.write_bytes(canonical_json(payload))
                ns["verify"](file)
                payload["matched_echo"]["profiles"][0]["periods"][0]["pi"]["B"] += 1
                file.write_bytes(canonical_json(payload))
                with self.assertRaisesRegex(ValueError, "differs from fresh execution"):
                    ns["verify"](file)
                payload = ns["report"]()
                payload["settings"]["comparison"]["initial_pi"] = 1.
                payload["run_id"] = digest_bytes(canonical_json(payload["settings"]))
                file.write_bytes(canonical_json(payload))
                with self.assertRaisesRegex(ValueError, "differs from fresh execution"):
                    ns["verify"](file)


class GeometryTest(unittest.TestCase):
    def test_distinct_expansions(self):
        self.assertEqual(stress_and_lapse(3, 1, 2, -3), dict(
            rest_energy=3, spatial_pressure=3, d_log_lapse_dr=.5))
        result = focusing(theta=-1, shear2=0, vorticity2=0, ric_nn=0, div_acceleration=2,
                          expansion=-1, optical_shear2=1, ric_kk=.2, pi=.05, n_dot_k=-2)
        self.assertGreater(result["dot_theta"], 0)
        self.assertEqual(result["delta_Tkk_mem"], .2)
        self.assertEqual(result["d_expansion_d_affine"], -1.7)
        beam = wave_beam(.01)
        self.assertLess(abs(beam["optical_residual"]), 1e-10)
        self.assertGreater(beam["shear2"], 0)
        self.assertLess(max(beam["widths"]), 1)

    def test_exterior_local_vs_propagated(self):
        for spin in (0., .9, 1.):
            p = kerr_probe(1, spin, 3, 0, 1, 1, 1)
            self.assertAlmostEqual(p["ir"], 48/3**6)
            self.assertAlmostEqual(p["local_harmonic_leakage"], p["gate"]/math.sqrt(2))
        p = kerr_probe(1, 1, 2, 1, 1, 1, 1)
        self.assertAlmostEqual(math.hypot(p["ir"], p["ip"]), 48/5**3)
        self.assertLess(p["ir"], 0)
        self.assertEqual(radiation_difference([0, 1], [1, 1], [2, 2])["time_l2"], 1)
        with self.assertRaises(ValueError):
            radiation_difference([0, 0], [1, 1], [2, 2])

    def test_phase_boundaries_and_normalization(self):
        self.assertFalse(gr_threshold_control(1, 1, 2)["black_region"])
        self.assertTrue(gr_threshold_control(1.5, 1, 2)["black_region"])
        self.assertFalse(gr_threshold_control(1.5, 1, 2)["complete_null_infinity"])
        self.assertTrue(gr_threshold_control(2, 1, 2)["complete_null_infinity"])
        self.assertTrue(gr_threshold_control(2, 1, 2)["unbounded_visible_abs_ir"])
        self.assertFalse(gr_threshold_control(2.1, 1, 2)["unbounded_visible_abs_ir"])
        self.assertEqual(transverse_length(1, 7, 2, 1.5), 2)
        self.assertEqual(transverse_length(2, 2, 2, 1.5), 0)
        self.assertTrue(math.isinf(transverse_length(1, None, 2, 1)))
        with self.assertRaises(ValueError):
            transverse_length(2, 1, 1, 1)
