import unittest
from phivitanova.guardian import admit, Refused, witness
from phivitanova.r07 import run


class FeedbackTests(unittest.TestCase):
    def test_bounded_recovery_and_contraction(self):
        r = run()
        self.assertEqual(r, run())
        self.assertLess(r["metrics"]["final_error"], 1e-5)
        self.assertGreater(r["metrics"]["inactive_error"], 0.1)
        traces = r["series"]
        states = traces["regulated_state"]
        self.assertTrue(all(0 <= x <= 1 for x in states))
        for i in range(1, len(states)):
            if not traces["disturbance"][i]:
                self.assertAlmostEqual(states[i]-0.5,(states[i-1]-0.5)*(1-traces["gain"][i]))

    def test_shape_weak_types_and_interventions_fail_closed(self):
        valid = dict(station="r07",seed=0,steps=64,scale=1)
        self.assertFalse(witness(admit(valid))["physical_intervention_allowed"])
        for delta in (dict(station="intervene"),dict(patient="input"),dict(steps=257),dict(seed=True),
                      dict(scale=float("nan")),dict(verified=True)):
            with self.subTest(delta=delta),self.assertRaises(Refused):
                admit({**valid,**delta})
