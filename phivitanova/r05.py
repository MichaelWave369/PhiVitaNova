"""R05: dimensionless, software-only virtual joint; not a controller for hardware."""
import math
import random

_DT = 0.125
_SPRING = 0.75
_DAMPING = 1.0
_FORCE_CAP = 0.65
_POSITION_CAP = 1.0
_RATE_CAP = 1.5


def _check(seed, steps, scale):
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Seed must be a uint32")
    if type(steps) is not int or not 8 <= steps <= 256:
        raise ValueError("Steps must be an integer in [8, 256]")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        raise ValueError("Scale must be in [0.25, 2]")
    return float(scale)


def _clip(value, limit):
    return max(-limit, min(limit, value))


def _virtual_assist(position, rate, desired, scale, stopped, request_stop):
    """Return abstract effort and the latch; any invalid state fails closed."""
    if type(stopped) is not bool or type(request_stop) is not bool or stopped or request_stop:
        return 0.0, True
    for value, limit in zip((position, rate, desired), (_POSITION_CAP, _RATE_CAP, _POSITION_CAP)):
        if type(value) not in (int, float) or not -limit <= value <= limit:
            return 0.0, True
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        return 0.0, True
    error = desired - position
    # Soft variation with error magnitude; no reset or objective switching.
    gain = min(1.5, scale * (0.5 + min(1.0, abs(error))))
    return _clip(gain * error - 0.16 * rate, _FORCE_CAP), False


def _step(position, rate, effort, disturbance):
    v = _clip(rate + _DT * (effort + disturbance - _SPRING * position - _DAMPING * rate), _RATE_CAP)
    candidate = position + _DT * v
    x = _clip(candidate, _POSITION_CAP)
    return x, 0.0 if candidate != x else v


def _passive_stability():
    # Unclipped, unforced semi-implicit map: trace = 1 + d - h*h*k, det = d.
    d = 1 - _DT*_DAMPING
    trace = 1 + d - _DT*_DT*_SPRING
    discriminant = trace*trace - 4*d
    radius = (max(abs((trace + math.sqrt(discriminant))/2), abs((trace - math.sqrt(discriminant))/2))
              if discriminant >= 0 else math.sqrt(d))
    return radius


def run(seed=0, steps=64, scale=1.0):
    """Compare bounded assisted/passive trajectories with one scripted virtual stop."""
    scale = _check(seed, steps, scale)
    rng = random.Random(seed)
    phase = rng.uniform(-math.pi, math.pi)
    x = v = passive_x = passive_v = 0.0
    halted = False
    stop_index = (3 * steps) // 4
    series = {name: [] for name in ("target", "assist_position", "passive_position", "assist_rate",
                                    "virtual_effort", "stop_latched", "disturbance")}
    for i in range(steps):
        target = 0.39 * math.sin(2 * math.pi * i / max(12, steps) + phase)
        disturbance = rng.uniform(-0.1, 0.1)
        effort, halted = _virtual_assist(x, v, target, scale, halted, i == stop_index)
        x, v = _step(x, v, effort, disturbance)
        passive_x, passive_v = _step(passive_x, passive_v, 0.0, disturbance)
        for traces, value in zip(series.values(), (target, x, passive_x, v, effort,
                                                   1.0 if halted else 0.0, disturbance)):
            traces.append(value)
    active_rmse = math.sqrt(math.fsum((series["assist_position"][i] - series["target"][i])**2
                                     for i in range(stop_index)) / stop_index)
    passive_rmse = math.sqrt(math.fsum((series["passive_position"][i] - series["target"][i])**2
                                      for i in range(stop_index)) / stop_index)
    return {
        "series": series,
        "metrics": {
            "assisted_pre_stop_rmse": active_rmse, "passive_pre_stop_rmse": passive_rmse,
            "passive_linear_spectral_radius": _passive_stability(),
            "peak_abs_virtual_effort": max(map(abs, series["virtual_effort"])),
            "peak_abs_virtual_position": max(map(abs, series["assist_position"])),
            "stop_index_zero_based": stop_index,
            "zero_effort_after_stop": all(e == 0.0 for e in series["virtual_effort"][stop_index:]),
        },
        "limitations": ("Dimensionless virtual mechanics only. The stop latches simulated assistance to zero "
                        "but does not freeze the passive trajectory. No human factors, tissue loads, physical "
                        "safety qualification, hardware or medical-device control."),
    }
