from phivitanova.r01 import run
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


class TestTissue(unittest.TestCase):
    def test_mass_and_analytical_mean(self):
        out = run(seed=78, steps=256, scale=2)
        series = out["series"]
        initial = series["damaged"][0]
        self.assertGreater(initial, 0)
        for n in range(256):
            self.assertAlmostEqual(series["damaged"][n], initial * (1 - 0.3)**n, places=13)
            self.assertAlmostEqual(math.fsum(x[n] for x in series.values()), 1.0, places=13)
        self.assertLess(out["metrics"]["max_site_mass_error"], 1e-13)
        self.assertTrue(all(0 <= x <= 1 + 1e-13 for site in out["final_lattice"] for x in site))

    def test_slower_transition_keeps_more_synthetic_damage(self):
        out = run(steps=20)
        self.assertGreater(out["metrics"]["slower_transition_damage_area_delta"], 0.0)
        self.assertLess(out["metrics"]["final_damage"], out["metrics"]["damage_at_event"])
        self.assertEqual(run(steps=1)["metrics"]["slower_transition_damage_area_delta"], 0.0)
