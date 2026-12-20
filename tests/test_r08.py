import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from phivitanova.engine import MODELS, execute
from phivitanova.journal import Journal,CustodyError


class TwinTests(unittest.TestCase):
    def test_station_replays(self):
        for station in MODELS:
            with self.subTest(station=station):
                cfg=dict(station=station,seed=4,steps=64,scale=1.1)
                self.assertEqual(execute(cfg),execute(cfg))

    def test_bias_bracket(self):
        r=execute(dict(station="r08",seed=7,steps=64,scale=1))
        self.assertEqual(len(r["metrics"]["components"]),4)
        s=r["series"]
        self.assertTrue(all(0<=l<=c<=h<=1 for l,c,h in zip(s["sensor_bias_low"],s["composition_b"],s["sensor_bias_high"])))

    def test_exact_journal_recovery_and_corruption(self):
        r=execute(dict(station="r08",seed=7,steps=64,scale=1))
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"results.sqlite"
            with Journal(db) as j:
                self.assertEqual(j.put(r),j.put(r))
            with Journal(db) as j:
                self.assertEqual(len(j.history()),1)
            with sqlite3.connect(db) as conn:
                conn.execute("UPDATE receipts SET body=?",(b"{}",))
            with Journal(db) as j:
                with self.assertRaises(CustodyError): j.history()
