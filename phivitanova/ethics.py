"""Method references and source-bound research assertions; no clinical verification."""
import re
from .guardian import Refused,digest

SOURCES={
 "nist-1297":{"title":"NIST guidance on measurement uncertainty","url":"https://www.nist.gov/pml/nist-technical-note-1297/nist-guidelines-evaluating-and-expressing-uncertainty-nist-measurement","classification":"method_reference","limitations":"Not clinical or model validation."},
 "nas-reproducibility":{"title":"Reproducibility and Replicability in Science","url":"https://www.nationalacademies.org/read/25303/chapter/4","classification":"method_reference","limitations":"Research methodology only."}}


def catalogue():
    return [dict(id=key,**value) for key,value in SOURCES.items()]


def assess(intent, ids):
    if type(intent) is not str or type(ids) is not list or len(ids)>16 or any(
            type(x) is not str or len(x)>128 for x in ids):
        raise Refused("Invalid structured intent")
    unknown=[x for x in ids if x not in SOURCES]
    classification=("unsupported_out_of_scope" if intent!="synthetic_research" else
                    "unverified_source" if unknown else "synthetic_context_only")
    return {"classification":classification,"unrecognized_sources":unknown,"authority":"none",
            "physical_intervention_allowed":False,"clinical_conclusion_supported":False}


def _id(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9][-A-Za-z0-9._:]{0,127}",value):
        raise Refused("Invalid record identity")
    return value


def _text(value):
    if type(value) is not str or not 1<=len(value)<=8192 or not any(ord(c)>32 for c in value):
        raise Refused("Invalid research text")
    value.encode("utf-8")
    return value


def _record(kind,ident,**fields):
    return dict(schema="philibertas.phiir.v1",kind=kind,id=_id(ident),**fields)


def claim(ident,author,statement):
    return _record("Claim",ident,author_id=_id(author),statement=_text(statement))


def evidence(ident,source):
    if type(source) is not str or source not in SOURCES: raise Refused("Unknown evidence")
    ref=SOURCES[source]
    return _record("EvidenceRecord",ident,source=ref["url"],attributed_to=source,
                   classification="source_record",description=ref["limitations"])


def dissent(ident,prior,author,objection):
    return _record("DissentRecord",ident,subject_id=_id(prior["id"]),subject_digest=digest(prior),
                   author_id=_id(author),objection=_text(objection),evidence_ids=[])


def revise(ident,prior,author,statement,reason):
    new=claim(prior["id"],author,statement)
    if new==prior: raise Refused("No change")
    event=_record("RevisionEvent",ident,subject_id=prior["id"],prior_digest=digest(prior),
                  next_digest=digest(new),author_id=_id(author),reason=_text(reason))
    return new,event
