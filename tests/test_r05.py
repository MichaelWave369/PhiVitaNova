"""Independent model-level tests of the software-only R05 fixture."""
import json
import math
import unittest

from phivitanova import r05


class AssistiveModelTests(unittest.TestCase):
    def test_common_disturbances_and_deterministic_replay(self):
        base = r05.run(seed=4)
        self.assertEqual(base, r05.run(seed=4))
        self.assertNotEqual(base["series"]["disturbance"], r05.run(seed=5)["series"]["disturbance"])
        comparison = r05.run(seed=4, scale=2.0)
        self.assertEqual(base["series"]["disturbance"], comparison["series"]["disturbance"])
        self.assertEqual(base["series"]["passive_position"], comparison["series"]["passive_position"])
        json.dumps(base, allow_nan=False)

    def test_bounded_outputs_and_stop_for_boundary_cases(self):
        for seed in (0, 2**32 - 1):
            for steps in (8, 64, 256):
                for scale in (0.25, 2.0):
                    row = r05.run(seed, steps, scale)
                    series = row["series"]
                    stop = row["metrics"]["stop_index_zero_based"]
                    self.assertEqual({len(values) for values in series.values()}, {steps})
                    self.assertTrue(all(math.isfinite(value) for line in series.values() for value in line))
                    self.assertLessEqual(max(map(abs, series["assist_position"])), 1.0)
                    self.assertLessEqual(max(map(abs, series["assist_rate"])), 1.5)
                    self.assertLessEqual(max(map(abs, series["virtual_effort"])), 0.65)
                    self.assertEqual(series["stop_latched"], [0.0]*stop + [1.0]*(steps-stop))
                    self.assertEqual(series["virtual_effort"][stop:], [0.0]*(steps-stop))

    def test_fault_refusal_and_persistent_latch(self):
        for bad_state in (None, math.nan, math.inf, -1.1, True, 10**500, "stale"):
            effort, stop = r05._virtual_assist(bad_state, 0.2, 0.1, 1.0, False, False)
            self.assertEqual((effort, stop), (0.0, True))
            self.assertEqual(r05._virtual_assist(0.0, 0.2, 0.1, 1.0, stop, False), (0.0, True))
        self.assertEqual(r05._virtual_assist(0, 0, 0.1, 1.0, False, True), (0.0, True))
        self.assertEqual(r05._virtual_assist(0, 0, 0.1, 1.0, None, False), (0.0, True))

    def test_passive_stability_witness_and_ringdown(self):
        self.assertLess(r05._passive_stability(), 1.0)
        x, v = 0.5, 0.0
        for _ in range(128):
            x, v = r05._step(x, v, 0.0, 0.0)
        self.assertLess(math.hypot(x, v), 0.01)

    def test_invalid_configurations_are_rejected(self):
        for params in ({"seed": True}, {"seed": -1}, {"seed": 2**32}, {"steps": 7},
                       {"steps": 257}, {"steps": 8.0}, {"scale": False}, {"scale": math.nan},
                       {"scale": math.inf}, {"scale": 0.24}, {"scale": 2.01}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                r05.run(**params)
