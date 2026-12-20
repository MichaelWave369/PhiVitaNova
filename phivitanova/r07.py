"""Toy feedback recurrence with an inactive-controller comparator."""
from random import Random
from .guardian import admit


def run(seed=0, steps=64, scale=1.0):
    cfg = admit(dict(station="r07", seed=seed, steps=steps, scale=scale))
    state, fault = 0.5, 0.5
    rng = Random(cfg.seed)
    traces = {k: [] for k in ("regulated_state","inactive_state","virtual_control","gain","disturbance")}
    for i in range(cfg.steps):
        disturbance = (0.12 + 0.02*rng.random())*cfg.scale if i == cfg.steps//4 else 0
        error = 0.5-state
        gain = 0.2 + 0.25*min(1,abs(error))
        command = gain*error
        state = min(1,max(0,state+command+disturbance))
        fault = min(1,max(0,fault+disturbance))
        for key,value in zip(traces,(state,fault,command,gain,disturbance)):
            traces[key].append(value)
    return {"series":traces,"metrics":{"final_error":abs(state-0.5),"inactive_error":abs(fault-0.5),
                                    "inactive_virtual_control_is_zero":True},
            "limitations":"Dimensionless mathematical recurrence; no physiological calibration or device output."}
