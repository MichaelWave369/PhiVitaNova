"""Convex coupling of numeric toy traces. No human surrogate or calibration."""
from math import tanh
from . import r01,r02,r03,r07
from .guardian import admit

COMPONENTS = ((r01,"r01","damaged","repair"),(r02,"r02","mean_potential","pattern"),
              (r03,"r03","respiration_like_reconstructed","observation"),
              (r07,"r07","regulated_state","regulation"))


def _compose(inputs, offset=0.0):
    a,b = 0.5,0.5
    aa,bb = [],[]
    for x,y,z,w in inputs:
        a,b = (0.54*a+0.18*b+0.14*x+0.14*w,0.20*a+0.53*b+0.12*y+0.15*(z+offset))
        aa.append(a)
        bb.append(b)
    return aa,bb


def run(seed=0,steps=64,scale=1.0):
    req=admit(dict(station="r08",seed=seed,steps=steps,scale=scale))
    arguments={k:v for k,v in req.replay().items() if k!="station"}
    ticks=list(zip(*([0.5+0.45*tanh(x) for x in mod.run(**arguments)["series"][key]]
                      for mod,_,key,_ in COMPONENTS)))
    a,b=_compose(ticks)
    _,lo=_compose(ticks,-0.02)
    _,hi=_compose(ticks,0.02)
    return {"series":{"composition_a":a,"composition_b":b,"sensor_bias_low":lo,"sensor_bias_high":hi},
            "metrics":{"components":[dict(station=rid,version="1.0.0",series=key,role=role)
                                     for _,rid,key,role in COMPONENTS],
                       "bias_sensitivity_max":max(y-x for x,y in zip(lo,hi)),
                       "numerical_tolerance":1e-9},
            "limitations":"Dimensionless convex coupling of synthetic traces. Bias envelopes are scenario differences, not biological confidence intervals."}
