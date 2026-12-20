"""Bounded SQLite result custody. Never overwrites results."""
from hashlib import sha256
import json
import sqlite3
from .guardian import canonical,digest


class CustodyError(ValueError):
    pass


class Journal:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=4)
        try:
            version=self.db.execute("PRAGMA user_version").fetchone()[0]
            tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
            if version not in (0,1) or (version==0 and tables) or (version==1 and tables!={"receipts"}):
                raise CustodyError("Incompatible research journal")
            with self.db:
                self.db.execute("CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,body BLOB NOT NULL,sha TEXT NOT NULL)")
                self.db.execute("PRAGMA user_version=1")
        except BaseException:
            self.db.close()
            raise

    def __enter__(self): return self

    def __exit__(self,*_): self.db.close()

    @staticmethod
    def _identity(result):
        if result.get("classification")!="synthetic_research_only":
            raise CustodyError("Invalid classification")
        r=result["receipt"]
        if (r.get("schema")!="phivitanova.receipt.v1" or
            r.get("result_sha256")!=digest({k:v for k,v in result.items() if k!="receipt"}) or
            r.get("receipt_sha256")!=digest({k:v for k,v in r.items() if k!="receipt_sha256"})):
            raise CustodyError("Result and receipt disagree")
        return r["receipt_sha256"]

    def put(self,result):
        ident=self._identity(result)
        body=canonical(result)
        if len(body)>524288: raise CustodyError("Result over storage budget")
        sha=sha256(body).hexdigest()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old=self.db.execute("SELECT body,sha FROM receipts WHERE id=?",(ident,)).fetchone()
            if old is not None:
                if old!=(body,sha): raise CustodyError("Stored receipt disagrees")
            else:
                if self.db.execute("SELECT count(*) FROM receipts").fetchone()[0]>=256:
                    raise CustodyError("Research journal full; no automatic eviction")
                self.db.execute("INSERT INTO receipts VALUES(?,?,?)",(ident,body,sha))
        return ident

    def history(self):
        out=[]
        for ident,body,sha in self.db.execute("SELECT id,body,sha FROM receipts ORDER BY rowid DESC LIMIT 24"):
            if type(body) is not bytes or sha256(body).hexdigest()!=sha: raise CustodyError("Stored result changed")
            data=json.loads(body)
            if self._identity(data)!=ident: raise CustodyError("Stored identity changed")
            out.append({k:data[k] for k in ("station","classification","metrics","receipt")})
        return out
