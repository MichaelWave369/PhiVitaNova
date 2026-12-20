"""Fixed CPU registry and canonical local repeatability receipts."""
from importlib import import_module
from math import isfinite
from platform import python_version
from .guardian import STATIONS, admit, digest, witness

LABELS=("Cellular repair","Bioelectric dynamics","Physiological sensing","Neural-interface signals",
        "Assistive mechanics","Optical attenuation","Adaptive regulation","Synthetic digital twin")
MODELS={key:dict(id=key,title=title,version="1.0.0",classification="synthetic_research_only")
        for key,title in zip(STATIONS,LABELS)}


def execute(candidate):
    req=admit(candidate)
    result=import_module("."+req.station,__package__).run(req.seed,req.steps,req.scale)
    curves=result["series"]
    if not (type(curves) is dict and 1 <= len(curves) <= 64 and
            all(type(k) is str and len(v)==req.steps and
                all(type(x) in (int,float) and isfinite(x) for x in v) for k,v in curves.items())):
        raise ValueError("Invalid or nonfinite synthetic series")
    payload=dict(station=req.station,classification="synthetic_research_only",series=curves,
                 metrics=result["metrics"],limitations=result["limitations"],guardian=witness(req))
    receipt=dict(schema="phivitanova.receipt.v1",configuration=req.replay(),python=python_version(),
                 version=MODELS[req.station]["version"],result_sha256=digest(payload),tolerance=1e-9)
    return {**payload,"receipt":{**receipt,"receipt_sha256":digest(receipt)}}
