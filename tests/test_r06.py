"""Independent arithmetic checks for the software-only R06 fixture."""
import json
import math
import unittest

from phivitanova import r06


class OpticalModelTests(unittest.TestCase):
    def test_analytic_single_channel_and_zero_depth_fixtures(self):
        self.assertEqual(r06._partition(0, 1, 1), (1, 0, 0))
        self.assertEqual(r06._partition(2, 0, 0), (1, 0, 0))
        direct, absorbed, scattered = r06._partition(1, 0.5, 0)
        self.assertAlmostEqual(direct, math.exp(-0.5))
        self.assertAlmostEqual(absorbed, 1 - direct)
        self.assertEqual(scattered, 0.0)
        direct, absorbed, scattered = r06._partition(1, 0, 0.5)
        self.assertEqual(absorbed, 0.0)
        self.assertAlmostEqual(scattered, 1 - direct)
        self.assertGreater(r06._partition(1e-20, 0.5, 0)[1], 0.0)

    def test_conservation_signs_and_sensitivity_at_boundaries(self):
        for seed in (0, 2**32 - 1):
            for steps in (8, 64, 256):
                for scale in (0.25, 2.0):
                    outcome = r06.run(seed, steps, scale)
                    s = outcome["series"]
                    self.assertEqual({len(values) for values in s.values()}, {steps})
                    for i in range(steps):
                        direct = s["direct_fraction"][i]
                        self.assertGreaterEqual(s["direct_bracket_low"][i], 0)
                        self.assertLessEqual(s["direct_bracket_low"][i], direct)
                        self.assertLessEqual(direct, s["direct_bracket_high"][i])
                        self.assertLessEqual(s["direct_bracket_high"][i], 1)
                        self.assertLess(s["direct_depth_sensitivity"][i], 0)
                        parts = [s[name][i] for name in ("direct_fraction", "absorbed_fraction", "scattered_fraction")]
                        self.assertTrue(all(0 <= value <= 1 for value in parts))
                        self.assertAlmostEqual(math.fsum(parts), 1.0, delta=1e-14)
                    self.assertLess(outcome["metrics"]["max_depth_derivative_residual"], 1e-6)
                    json.dumps(outcome, allow_nan=False)

    def test_replay_and_scale_monotonicity(self):
        baseline = r06.run(seed=17)
        self.assertEqual(baseline, r06.run(seed=17))
        deep = r06.run(seed=17, scale=2.0)
        self.assertTrue(all(a > b for a, b in zip(baseline["series"]["direct_fraction"],
                                                  deep["series"]["direct_fraction"])))
        self.assertNotEqual(baseline, r06.run(seed=18))

    def test_evidence_separates_synthetic_assumptions_from_unknowns(self):
        classes = {row["classification"] for row in r06.run()["evidence"]}
        self.assertEqual(classes, {"model_definition", "model_assumption", "synthetic_fixture", "not_established"})

    def test_invalid_configurations_are_rejected(self):
        for params in ({"seed": True}, {"seed": -1}, {"seed": 2**32}, {"steps": 7},
                       {"steps": 257}, {"steps": 8.0}, {"scale": False}, {"scale": math.nan},
                       {"scale": math.inf}, {"scale": 0.24}, {"scale": 2.01}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                r06.run(**params)
