from contextlib import contextmanager
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from phivitanova.observatory import create_server, simulate

ROOT=Path(__file__).resolve().parents[1]


@contextmanager
def field(db,asset_root=None):
    with create_server(0,db,asset_root) as server:
        t=Thread(target=server.serve_forever,daemon=True)
        t.start()
        try: yield server.server_port
        finally:
            server.shutdown()
            t.join(3)


def get(port,path,body=None, origin=True):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        headers={"Content-Type":"application/json"}
        if origin: headers["Origin"]=f"http://127.0.0.1:{port}"
        conn.request("GET" if body is None else "POST",path,body=body,headers=headers)
        r=conn.getresponse()
        return r.status,r.read()
    finally:
        conn.close()


class ObservatoryTests(unittest.TestCase):
    def test_actual_server_run_replay_and_history(self):
        cfg=dict(station="r08",seed=3,steps=64,scale=1)
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"observatory.sqlite"
            with field(db) as port:
                self.assertEqual(len(json.loads(get(port,"/api/models")[1])["models"]),9)
                req=json.dumps(cfg)
                status,body=get(port,"/api/run",req)
                self.assertEqual(status,200)
                self.assertEqual(body,get(port,"/api/run",req)[1])
                self.assertEqual(json.loads(body),simulate(cfg))
                self.assertEqual(get(port,"/api/run",req,origin=False)[0],403)
                self.assertEqual(get(port,"/api/run",req.replace('"seed": 3','"seed": 3,"seed": 4'))[0],422)
                self.assertEqual(get(port,"/api/run",json.dumps({**cfg,"patient":"not allowed"}))[0],422)
            with field(db) as port:
                self.assertEqual(len(json.loads(get(port,"/api/history")[1])["history"]),1)

    def test_ninth_station_is_a_real_scoped_audit(self):
        cfg=dict(station="integrity",seed=7,steps=64,scale=1)
        data=simulate(cfg)
        self.assertEqual(len(data["series"]["synthetic_context"]),64)
        self.assertTrue(data["metrics"]["all_authority_refused"])
        self.assertFalse(data["guardian"]["physical_intervention_allowed"])
        self.assertEqual(data,simulate(cfg))

    def test_asset_and_evidence_boundaries(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            (path/"index.html").write_text("<title>Local</title>")
            with field(path/"x.sqlite",path) as port:
                self.assertIn(b"Local",get(port,"/")[1])
                self.assertEqual(get(port,"/../LICENSE")[0],404)
                data=json.loads(get(port,"/api/evidence")[1])["evidence"]
                self.assertTrue(all(x["classification"]=="method_reference" for x in data))

    @unittest.skipUnless((ROOT/"studio/dist/index.html").is_file(),"build the studio first")
    def test_built_application_assets_from_actual_backend(self):
        with TemporaryDirectory() as tmp:
            with field(Path(tmp)/"research.sqlite",ROOT/"studio/dist") as port:
                status,body=get(port,"/")
                self.assertEqual(status,200)
                import re
                js=re.search(rb'src="(/assets/[^"]+\.js)"',body)
                self.assertIsNotNone(js)
                self.assertEqual(get(port,js[1].decode())[0],200)

    def test_import_is_read_only_and_refuses_changed_result(self):
        from phivitanova.replay import replay
        from phivitanova.journal import CustodyError
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"export.json"
            original=simulate(dict(station="integrity",seed=9,steps=64,scale=1))
            path.write_text(json.dumps(original),encoding="utf-8")
            before=path.read_bytes()
            self.assertTrue(replay(path)["exact_result_match"])
            self.assertEqual(path.read_bytes(),before)
            original["series"]["synthetic_context"][0]=17
            path.write_text(json.dumps(original),encoding="utf-8")
            with self.assertRaises(CustodyError): replay(path)

    def test_all_stations_at_minimum_and_maximum_inputs(self):
        from itertools import product
        from phivitanova.engine import MODELS
        for station,seed,steps,scale in product([*MODELS,"integrity"],[0,2**32-1],[8,256],[0.25,2]):
            with self.subTest(station=station,seed=seed,steps=steps,scale=scale):
                r=simulate(dict(station=station,seed=seed,steps=steps,scale=scale))
                self.assertTrue(all(len(vals)==steps for vals in r["series"].values()))
                self.assertFalse(r["guardian"]["physical_intervention_allowed"])
