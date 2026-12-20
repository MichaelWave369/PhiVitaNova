import json
import math
import unittest

from phivitanova import r03


class TestR03(unittest.TestCase):
    def test_replay_bounded_and_finite(self):
        result = r03.run(seed=42, steps=96, scale=2)
        self.assertEqual(result, r03.run(seed=42, steps=96, scale=2))
        self.assertNotEqual(result, r03.run(seed=43, steps=96, scale=2))
        json.dumps(result, allow_nan=False)
        for sequence in result["series"].values():
            self.assertEqual(len(sequence), 96)
            self.assertTrue(all(type(x) is float and math.isfinite(x) for x in sequence))
        for key, sequence in result["series"].items():
            if key.endswith("_propagated_white_noise_sigma"):
                self.assertTrue(all(0 < value <= 0.18 for value in sequence))
        self.assertGreater(result["metrics"]["missing_ticks"], 0)
        self.assertGreater(result["metrics"]["motion_ticks"], 0)
        self.assertEqual(result["metrics"]["missing_ticks"], 96 - sum(result["series"]["observed_mask"]))

    def test_filter_missing_and_known_residuals(self):
        self.assertEqual(r03._reconstruct([2.0, None, None, None, 8.0])[2], 5.0)
        self.assertEqual(r03._smoothing_weights([2.0, None, None, None, 8.0])[2], [(0, 0.5), (4, 0.5)])
        self.assertEqual(r03._reconstruct([2.0, None, None, None, None, None, 8.0])[3], 2.0)
        with self.assertRaises(ValueError):
            r03._reconstruct([None, None])
        result = r03._diagnose([0.0, 4.0], [None, 8.0], [1.0, 4.0])
        self.assertEqual(result["observed_ticks"], 1)
        self.assertEqual(result["raw_rmse_observed_only"], 4.0)
        self.assertEqual(result["reconstruction_rmse_matched_observed"], 0.0)
        self.assertAlmostEqual(result["reconstruction_rmse_all"], 2 ** -0.5)
        self.assertEqual(result["residual_absolute_p95"], 1.0)

    def test_parameter_and_boundary_cases(self):
        for seed, steps, scale in (
            (True, 8, 1), (-1, 8, 1), (2**32, 8, 1), (0, True, 1),
            (0, 7, 1), (0, 257, 1), (0, 8.0, 1), (0, 8, False),
            (0, 8, float("nan")), (0, 8, float("inf")), (0, 8, 0.249), (0, 8, 2.001),
        ):
            with self.subTest(seed=seed, steps=steps, scale=scale), self.assertRaises(ValueError):
                r03.run(seed, steps, scale)
        self.assertEqual(len(r03.run(2**32 - 1, 8, .25)["series"]["pulse_like_truth"]), 8)
        self.assertEqual(len(r03.run(0, 256, 2.0)["series"]["pulse_like_truth"]), 256)
