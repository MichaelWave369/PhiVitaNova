import json
import math
import unittest

from phivitanova import r04


class TestR04(unittest.TestCase):
    def test_quadrature_and_tie_abstention(self):
        basis = r04._basis(32)
        coeffs = r04._project([.3*x + .6*y for x, y in zip(*basis["tone_b"])], basis)
        predicted, margin, _ = r04._decision(coeffs)
        self.assertEqual(predicted, "tone_b")
        self.assertAlmostEqual(coeffs["tone_b"][0], .3)
        self.assertAlmostEqual(coeffs["tone_b"][1], .6)
        self.assertAlmostEqual(margin, 1.0)
        self.assertEqual(r04._decision({label: (0.0, 0.0) for label in r04._LABELS})[0], "uncertain")

    def test_disjoint_seeds_and_confusion_accounting(self):
        groups = [{r04._seed_for(2**32 - 3, cohort, label, trial)
                   for label in range(3) for trial in range(18)} for cohort in range(2)]
        self.assertEqual(list(map(len, groups)), [54, 54])
        self.assertFalse(groups[0].intersection(groups[1]))
        self.assertNotIn(2**32 - 3, groups[0] | groups[1])
        result = r04.run(12, 64, 2)
        clean, noisy = (result["metrics"][k] for k in ("held_out_clean", "held_out_noisy"))
        self.assertGreater(clean["correct"], noisy["correct"])
        for cohort in (clean, noisy):
            interval = cohort["accuracy_wilson_95"]
            reported = cohort["accuracy_including_abstentions"]
            self.assertLessEqual(interval[0], reported + 1e-12)
            self.assertLessEqual(reported, interval[1] + 1e-12)
            for label, row in cohort["confusion"].items():
                self.assertEqual(sum(row.values()), 18)
                rates = cohort["one_vs_rest"][label]
                self.assertEqual(rates["false_negative_count"], 18-row[label])
                self.assertEqual(rates["false_positive_count"],
                                 sum(cohort["confusion"][other][label]
                                     for other in r04._LABELS if other != label))
            self.assertEqual(sum(cohort["confusion"][name][name] for name in r04._LABELS),
                             cohort["correct"])

    def test_determinism_and_shape(self):
        result = r04.run(24, 32, .25)
        self.assertEqual(result, r04.run(24, 32, .25))
        self.assertNotEqual(result, r04.run(25, 32, .25))
        for trace in result["series"].values():
            self.assertEqual(len(trace), 32)
            self.assertTrue(all(type(x) is float and math.isfinite(x) for x in trace))
        json.dumps(result, allow_nan=False)

    def test_invalid_and_boundary_parameters(self):
        for seed, steps, scale in (
            (True, 8, 1), (-1, 8, 1), (2**32, 8, 1), (0, 7, 1),
            (0, True, 1), (0, 257, 1), (0, 8.0, 1), (0, 8, True),
            (0, 8, float("inf")), (0, 8, float("nan")), (0, 8, 0.24), (0, 8, 2.01),
        ):
            with self.subTest(seed=seed, steps=steps, scale=scale), self.assertRaises(ValueError):
                r04.run(seed, steps, scale)
        for length in (8, 256):
            result = r04.run(2**32-1, length, 2)
            self.assertEqual(len(result["series"]["synthetic_signal"]), length)
            bins = list(result["metrics"]["normalized_band_bins"].values())
            self.assertEqual(len(set(bins)), 3)
            self.assertTrue(all(0 < k < length/2 for k in bins))
