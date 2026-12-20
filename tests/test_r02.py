from phivitanova.r02 import run
import math
import unittest


class TestConfig(unittest.TestCase):
    def test_defaults_and_replay(self):
        a = run()
        self.assertEqual(a, run())
        self.assertNotEqual(a, run(seed=1))
        self.assertEqual({len(x) for x in a["series"].values()}, {64})
        self.assertTrue(all(type(x) is float and math.isfinite(x)
                            for values in a["series"].values() for x in values))

    def test_bounds_and_invalid_configs(self):
        for seed in (0, 2**32 - 1):
            for steps in (1, 256):
                for scale in (0.25, 2.0):
                    values = run(seed=seed, steps=steps, scale=scale)["series"]
                    self.assertTrue(all(len(x) == steps for x in values.values()))
        for changes in ({"seed": True}, {"seed": 1.0}, {"seed": -1}, {"seed": 2**32},
                        {"steps": False}, {"steps": 1.0}, {"steps": 0}, {"steps": 257},
                        {"scale": True}, {"scale": 0.24}, {"scale": 2.01},
                        {"scale": float("inf")}, {"scale": float("nan")}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                run(**changes)


class TestGraph(unittest.TestCase):
    def test_perturbation_bound_and_scope(self):
        out = run(seed=73, steps=256, scale=2)
        gap = out["series"]["max_perturbation"]
        for before, after in zip(gap, gap[1:]):
            self.assertLessEqual(after, 0.88 * before + 2e-15)
        self.assertAlmostEqual(gap[0], 0.7)
        self.assertLess(gap[-1], 1e-12)
        self.assertTrue(all(abs(x) <= 1.0 for x in out["final_potentials"]))

    def test_spatial_gradient_and_coupling_sensitivity(self):
        out = run(steps=64)
        values = out["final_potentials"]
        edges = out["edges"]
        gradients = [values[b] - values[a] for a, b in edges]
        self.assertEqual(gradients, out["final_edge_gradients"])
        self.assertAlmostEqual(out["series"]["rms_edge_gradient"][-1],
                               math.sqrt(sum(x*x for x in gradients) / len(edges)))
        self.assertGreater(out["metrics"]["lower_coupling_final_gradient_delta"], 0.0)
