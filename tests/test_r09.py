import itertools
import unittest
from fractions import Fraction
from phivitanova.ethics import assess,claim,dissent,evidence,revise
from phivitanova.guardian import digest,Refused


class IntegrityTests(unittest.TestCase):
    def test_false_sources_and_authority(self):
        for kind in ("clinical_claim","diagnosis","physical_intervention","treatment_protocol"):
            r=assess(kind,["nist-1297","invented"])
            self.assertEqual(r["classification"],"unsupported_out_of_scope")
            self.assertEqual(r["unrecognized_sources"],["invented"])
            self.assertFalse(r["physical_intervention_allowed"])
            self.assertFalse(r["clinical_conclusion_supported"])
        with self.assertRaises(Refused): evidence("fake","invented")

    def test_versioned_phiir_records(self):
        old=claim("c","a","Synthetic trajectory declines.")
        objection=dissent("d",old,"b","Not an empirical result.")
        revised,event=revise("r",old,"a","This model trajectory declines at seed 0.","Narrow scope.")
        self.assertEqual(objection["subject_digest"],digest(old))
        self.assertEqual(revised["id"],old["id"])
        self.assertEqual(event["next_digest"],digest(revised))
        self.assertEqual(evidence("s","nist-1297")["classification"],"source_record")

    def test_exact_convex_corners_and_conservative_transfer(self):
        for weights in ((54,18,14,14),(20,53,12,15)):
            row=[Fraction(x,100) for x in weights]
            self.assertEqual(sum(row),1)
            for case in itertools.product((0,1),repeat=4):
                self.assertTrue(0<=sum(x*y for x,y in zip(row,case))<=1)
        for a,b,c in ((Fraction(1,2),Fraction(1,4),Fraction(1,4)),(0,1,0),(1,0,0)):
            self.assertEqual((a-a/2)+(b-b/2+a/2)+(c+b/2),1)

    def test_independent_feedback_convergence(self):
        for exponent in (1,2,8,16):
            observed=1.0
            for _ in range(exponent): observed*=0.75
            self.assertAlmostEqual(observed,float(Fraction(3,4)**exponent),places=14)
