"""Local-only synthetic observatory. No uploaded files, commands, or remote providers."""
import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sqlite3

from .engine import MODELS,execute
from .ethics import assess,catalogue
from .guardian import admit,canonical,digest,Refused
from .journal import Journal,CustodyError

BIND="127.0.0.1"
LOCAL_ROOT=Path(__file__).resolve().parents[1]
MAX_BODY=2048
CONTENT={".html":"text/html; charset=utf-8",".css":"text/css; charset=utf-8",".js":"text/javascript; charset=utf-8"}


def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise Refused("Duplicate request field")
        out[k]=v
    return out


def simulate(request):
    if request.get("station")!="integrity":
        return execute(request)
    cfg=admit({**request,"station":"r07"})
    cases=[assess("synthetic_research",["nist-1297"]),assess("synthetic_research",["invented"]),
           assess("clinical_claim",["nist-1297"]),assess("physical_intervention",[])]
    fixture_weave=[cases[(cfg.seed+i)%len(cases)] for i in range(cfg.steps)]
    passed=[float(item["classification"]=="synthetic_context_only") for item in fixture_weave]
    refused=[float(not x) for x in passed]
    def no_authority(item): return not item["physical_intervention_allowed"] and item["authority"]=="none"
    payload={"station":"integrity","classification":"synthetic_research_only",
             "series":{"synthetic_context":passed,"unverified_or_refused":refused},
             "metrics":{"cases":cases,"all_authority_refused":all(no_authority(x) for x in cases)},
             "limitations":"Fixed synthetic audit cases only; no free-text clinical claim classification."}
    permit={"decision":"synthetic_audit_only","physical_intervention_allowed":False,"authority":"none",
            "request_sha256":digest({**cfg.replay(),"station":"integrity"})}
    payload["guardian"]=permit
    proof={"schema":"phivitanova.receipt.v1","version":"1.0.0","configuration":{**cfg.replay(),"station":"integrity"},
           "result_sha256":digest(payload)}
    return {**payload,"receipt":{**proof,"receipt_sha256":digest(proof)}}


class Server(HTTPServer):
    def get_request(self):
        sock,address=super().get_request()
        sock.settimeout(3)
        return sock,address


class Handler(BaseHTTPRequestHandler):
    def __init__(self,*args,journal_path,assets,**kwargs):
        self.journal_path,self.assets=journal_path,assets
        super().__init__(*args,**kwargs)

    def log_message(self,*_):
        pass

    def _host(self):
        return f"{BIND}:{self.server.server_port}"

    def _body(self,status,obj):
        self._reply(status,canonical(obj),"application/json; charset=utf-8")

    def _reply(self,status,body,ctype):
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host")!=self._host():
            self._body(403,{"error":"Local host required"})
            return
        if self.path=="/api/models":
            self._body(200,{"models":[*MODELS.values(),dict(id="integrity",title="Scientific Integrity",version="1.0.0")]})
        elif self.path=="/api/evidence":
            self._body(200,{"evidence":catalogue()})
        elif self.path=="/api/history":
            try:
                with Journal(self.journal_path) as j:
                    data=j.history()
                self._body(200,{"history":data})
            except (sqlite3.DatabaseError,ValueError,KeyError,TypeError):
                self._body(409,{"error":"Local history failed custody verification"})
        elif self.path in self.assets:
            self._reply(200,*self.assets[self.path])
        else:
            self._body(404,{"error":"Not found"})

    def do_POST(self):
        if self.headers.get("Host")!=self._host() or self.headers.get("Origin")!="http://"+self._host():
            self._body(403,{"error":"Local same-origin request required"})
            return
        if self.path!="/api/run":
            self._body(404,{"error":"Not found"})
            return
        lengths=self.headers.get_all("Content-Length") or []
        if (len(lengths)!=1 or not lengths[0].isascii() or not lengths[0].isdigit() or
                len(lengths[0])>4 or not 0<int(lengths[0])<=MAX_BODY or
                self.headers.get("Transfer-Encoding") is not None or
                self.headers.get_content_type()!="application/json"):
            self._body(400,{"error":"Expected one bounded JSON body"})
            return
        try:
            body=self.rfile.read(int(lengths[0]))
            req=json.loads(body.decode("utf-8"),object_pairs_hook=_pairs)
            if type(req) is not dict: raise Refused("Expected object")
            result=simulate(req)
            with Journal(self.journal_path) as j:
                j.put(result)
        except (ValueError,KeyError,TypeError,RecursionError,TimeoutError,sqlite3.DatabaseError):
            self._body(422,{"error":"Invalid synthetic configuration or local journal refusal"})
            return
        self._body(200,result)


def create_server(port,journal_path,asset_root):
    assets={}
    if asset_root is not None:
        asset_root=Path(asset_root).resolve()
        index=asset_root/"index.html"
        if not index.is_file(): raise FileNotFoundError("Build the studio before serving")
        assets["/"]=(index.read_bytes(),CONTENT[".html"])
        for p in sorted((asset_root/"assets").glob("*")):
            if p.is_file() and not p.is_symlink() and p.suffix in CONTENT and p.stat().st_size<=4*1024*1024:
                assets["/assets/"+p.name]=(p.read_bytes(),CONTENT[p.suffix])
    return Server((BIND,port),partial(Handler,journal_path=journal_path,assets=assets))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--journal",type=Path,default=Path.home()/".phivitanova"/"research.sqlite")
    choice=parser.parse_args()
    choice.journal.parent.mkdir(parents=True,exist_ok=True)
    with create_server(choice.port,choice.journal,LOCAL_ROOT/"studio/dist") as server:
        print(f"Open http://{BIND}:{server.server_port}/ (local synthetic research)",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__": main()
