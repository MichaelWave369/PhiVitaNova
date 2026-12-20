"""R02: bounded abstract graph-potential patterns and recovery."""

import math
import random

N = 12
ANCHOR_WEIGHT = 0.12
LIMITATIONS = (
    "Normalized mathematical node potentials, not measured voltages, "
    "a developmental predictor, electrical stimulation, or device settings."
)
EDGES = tuple((i, i + 1) for i in range(N - 1)) + ((0, N - 1),) + tuple(
    (i, i + N // 2) for i in range(N // 2))
NEIGHBORS = tuple(tuple(b if a == i else a for a, b in EDGES if i in (a, b)) for i in range(N))
ANCHORS = tuple(0.6 if i % 2 == 0 else -0.6 for i in range(N))


def _config(seed, steps, scale):
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed must be a uint32")
    if type(steps) is not int or not 1 <= steps <= 256:
        raise ValueError("steps must be in [1,256]")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        raise ValueError("scale must be in [0.25,2]")
    return float(scale)


def _advance(values, coupling):
    return tuple(math.fsum(((1.0 - ANCHOR_WEIGHT - coupling) * values[i],
                            coupling * math.fsum(values[j] for j in NEIGHBORS[i]) / len(NEIGHBORS[i]),
                            ANCHOR_WEIGHT * ANCHORS[i]))
                 for i in range(N))


def _gradients(values):
    return [values[b] - values[a] for a, b in EDGES]


def _trajectory(initial, perturbed, steps, coupling):
    reference = initial
    state = perturbed
    series = {"rms_edge_gradient": [], "max_perturbation": [], "mean_potential": []}
    for tick in range(steps):
        gradients = _gradients(state)
        series["rms_edge_gradient"].append(math.sqrt(math.fsum(x * x for x in gradients) / len(EDGES)))
        series["max_perturbation"].append(max(abs(a - b) for a, b in zip(state, reference)))
        series["mean_potential"].append(math.fsum(state) / N)
        if tick + 1 < steps:
            reference = _advance(reference, coupling)
            state = _advance(state, coupling)
    return series, state


def run(seed=0, steps=64, scale=1.0):
    """Evolve paired runs and compare with a lower-coupling counterfactual."""
    scale = _config(seed, steps, scale)
    rand = random.Random(seed)
    initial = tuple(rand.uniform(-0.2, 0.2) for _ in range(N))
    perturbed = (initial[0] + 0.7, *initial[1:])
    coupling = 0.2 * scale
    series, state = _trajectory(initial, perturbed, steps, coupling)
    counterfactual, _ = _trajectory(initial, perturbed, steps, coupling * 0.5)
    first, last = series["max_perturbation"][0], series["max_perturbation"][-1]
    metrics = {
        "initial_max_perturbation": first,
        "final_max_perturbation": last,
        "perturbation_remaining_fraction": last / first,
        "lower_coupling_final_gradient_delta":
            counterfactual["rms_edge_gradient"][-1] - series["rms_edge_gradient"][-1],
    }
    return {"series": series, "metrics": metrics, "edges": [list(edge) for edge in EDGES],
            "final_potentials": list(state), "final_edge_gradients": _gradients(state),
            "limitations": LIMITATIONS}
