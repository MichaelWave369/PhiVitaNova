"""R01: dimensionless state-transition and reaction-diffusion toy model."""

import math
import random

N = 16
DIFFUSION = 0.125
P_REST = 0.2
LIMITATIONS = (
    "Dimensionless synthetic category fractions in a periodic lattice; "
    "not a biological replica, clinical prediction, or intervention protocol."
)


def _config(seed, steps, scale):
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed must be a uint32")
    if type(steps) is not int or not 1 <= steps <= 256:
        raise ValueError("steps must be in [1,256]")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        raise ValueError("scale must be in [0.25,2]")
    return float(scale)


def _initial(seed):
    rand = random.Random(seed)
    # Single imposed synthetic damage event in four neighboring lattice sites.
    return [(1.0 - d, d, 0.0) for d in
            (0.4 + 0.4 * rand.random() if 6 <= i <= 9 else 0.0 for i in range(N))]


def _advance(lattice, probability, diffusion):
    reacted = []
    for resting, damaged, repairing in lattice:
        reacted.append((resting + P_REST * repairing,
                        (1 - probability) * damaged,
                        (1 - P_REST) * repairing + probability * damaged))
    return [tuple(math.fsum(((1 - 2 * diffusion) * reacted[i][k],
                             diffusion * reacted[(i - 1) % N][k],
                             diffusion * reacted[(i + 1) % N][k]))
                  for k in range(3))
            for i in range(N)]


def _trajectory(initial, probability, steps):
    state = initial
    series = {"resting": [], "damaged": [], "repairing": []}
    max_mass_error = 0.0
    for tick in range(steps):
        for k, key in enumerate(series):
            series[key].append(math.fsum(site[k] for site in state) / N)
        max_mass_error = max(max_mass_error, *(abs(math.fsum(site) - 1) for site in state))
        if tick + 1 < steps:
            state = _advance(state, probability, DIFFUSION)
    return series, state, max_mass_error


def run(seed=0, steps=64, scale=1.0):
    """Run an abstract damage/repair model and a paired rate sensitivity check."""
    scale = _config(seed, steps, scale)
    initial = _initial(seed)
    probability = 0.15 * scale
    series, final, max_mass_error = _trajectory(initial, probability, steps)
    slower, _, _ = _trajectory(initial, probability * 0.8, steps)
    cumulative_damage_delta = math.fsum(b - a for a, b in zip(series["damaged"], slower["damaged"]))
    metrics = {
        "damage_at_event": series["damaged"][0],
        "final_damage": series["damaged"][-1],
        "final_resting": series["resting"][-1],
        "max_site_mass_error": max_mass_error,
        "slower_transition_damage_area_delta": cumulative_damage_delta,
    }
    return {"series": series, "metrics": metrics,
            "final_lattice": [list(site) for site in final], "limitations": LIMITATIONS}
