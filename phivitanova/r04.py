"""R04 synthetic oscillator-label benchmark; no neural signal ingestion."""
import math
import random

_LABELS = ("tone_a", "tone_b", "tone_c")
_ABSTAIN = "uncertain"
_TRIALS_PER_LABEL = 18
_MARGIN = 0.12
_UINT32 = 2**32
_MODEL_VERSION = "r04.v1"


def _inputs(seed, steps, scale):
    if type(seed) is not int or not 0 <= seed < _UINT32:
        raise ValueError("seed must be a uint32")
    if type(steps) is not int or not 8 <= steps <= 256:
        raise ValueError("steps must be in [8, 256]")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        raise ValueError("scale must be finite and in [0.25, 2.0]")


def _bins(n):
    return (1, max(2, n // 6), max(3, n // 3))


def _basis(n):
    return {label: (
        [math.cos(math.tau * k * t / n) for t in range(n)],
        [math.sin(math.tau * k * t / n) for t in range(n)],
    ) for label, k in zip(_LABELS, _bins(n))}


def _generate(label, rng, basis, scale, noisy):
    n = len(basis[label][0])
    rivals = [name for name in _LABELS if name != label]
    nuisance = rng.choice(rivals)
    source = [0.0] * n
    for name, (cosine, sine) in basis.items():
        phase = rng.uniform(0, math.tau)
        amplitude = (rng.uniform(.82, 1.08) if name == label
                     else rng.uniform(.04, .22))
        if noisy and name == nuisance:
            amplitude += rng.uniform(.1, .85) * scale
        sin_weight = amplitude * math.sin(phase)
        cos_weight = amplitude * math.cos(phase)
        for index in range(n):
            source[index] += cos_weight * cosine[index] + sin_weight * sine[index]
    sigma = (.62 if noisy else .07) * scale
    return [v + rng.gauss(0, sigma) for v in source]


def _project(sequence, basis):
    n = len(sequence)
    return {
        label: (2 * math.fsum(x * c for x, c in zip(sequence, cosine)) / n,
                2 * math.fsum(x * s for x, s in zip(sequence, sine)) / n)
        for label, (cosine, sine) in basis.items()
    }


def _decision(coefficients):
    powers = {label: a * a + b * b for label, (a, b) in coefficients.items()}
    ordered = sorted(_LABELS, key=lambda label: (-powers[label], label))
    total = math.fsum(powers.values())
    margin = (powers[ordered[0]] - powers[ordered[1]]) / total if total else 0.0
    return (ordered[0] if margin >= _MARGIN else _ABSTAIN), margin, powers


def _seed_for(seed, cohort, label_index, trial):
    """Cohorts are disjoint offsets, even when seed arithmetic wraps."""
    return (seed + 1 + cohort * 4096 + label_index * 128 + trial) % _UINT32


def _wilson(hits, count):
    """Approximate 95% Wilson interval for the synthetic trial proportion."""
    fraction = hits / count
    z = 1.96
    denom = 1 + z*z / count
    mid = (fraction + z*z / (2*count)) / denom
    radius = z * math.sqrt(fraction*(1-fraction)/count + z*z/(4*count*count)) / denom
    return [max(0.0, mid-radius), min(1.0, mid+radius)]


def _cohort(seed, basis, scale, cohort):
    columns = _LABELS + (_ABSTAIN,)
    matrix = {actual: {predicted: 0 for predicted in columns} for actual in _LABELS}
    margins = []
    for j, label in enumerate(_LABELS):
        for i in range(_TRIALS_PER_LABEL):
            sequence = _generate(label, random.Random(_seed_for(seed, cohort, j, i)),
                                 basis, scale, noisy=(cohort == 1))
            predicted, margin, _ = _decision(_project(sequence, basis))
            matrix[label][predicted] += 1
            margins.append(margin)
    trials = len(_LABELS) * _TRIALS_PER_LABEL
    accepted = trials - sum(row[_ABSTAIN] for row in matrix.values())
    correct = sum(matrix[label][label] for label in _LABELS)
    rates = {}
    for label in _LABELS:
        negatives = trials - _TRIALS_PER_LABEL
        false_positive = sum(row[label] for actual, row in matrix.items() if actual != label)
        false_negative = _TRIALS_PER_LABEL - matrix[label][label]
        rates[label] = {
            "false_positive_count": false_positive,
            "false_negative_count": false_negative,
            "false_positive_rate": false_positive / negatives,
            "false_negative_rate": false_negative / _TRIALS_PER_LABEL,
            "false_positive_wilson_95": _wilson(false_positive, negatives),
            "false_negative_wilson_95": _wilson(false_negative, _TRIALS_PER_LABEL),
        }
    return {"trials": trials, "correct": correct, "coverage": accepted / trials,
            "accuracy_including_abstentions": correct / trials,
            "accuracy_wilson_95": _wilson(correct, trials), "confusion": matrix,
            "one_vs_rest": rates, "mean_uncalibrated_margin": math.fsum(margins) / trials}


def run(seed=0, steps=64, scale=1.0):
    """Report deterministic projected bands and held-out synthetic classifications."""
    _inputs(seed, steps, scale)
    basis = _basis(steps)
    selected = _LABELS[seed % len(_LABELS)]
    display = _generate(selected, random.Random(seed), basis, scale, noisy=True)
    coefficients = _project(display, basis)
    predicted, margin, powers = _decision(coefficients)
    series = {"synthetic_signal": display}
    for label, (cosine, sine) in basis.items():
        a, b = coefficients[label]
        series[f"{label}_projection"] = [a * c + b * s for c, s in zip(cosine, sine)]
    return {
        "series": series,
        "metrics": {"model_version": _MODEL_VERSION,
                    "normalized_band_bins": dict(zip(_LABELS, _bins(steps))),
                    "sample_label": selected, "sample_decision": predicted,
                    "sample_uncalibrated_margin": margin, "sample_band_power": powers,
                    "held_out_clean": _cohort(seed, basis, scale, 0),
                    "held_out_noisy": _cohort(seed, basis, scale, 1)},
        "limitations": ("Only generated oscillator labels are predicted, not human intent. "
                        "Margins are uncalibrated; Wilson intervals describe the toy benchmark only."),
    }
