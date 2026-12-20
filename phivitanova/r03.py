"""R03 unitless synthetic observation fixture. No data or device ingestion."""
import math
import random

_CHANNELS = ("cardiac_like", "pulse_like", "respiration_like", "temperature_like")


def _inputs(seed, steps, scale):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be a uint32")
    if type(steps) is not int or not 8 <= steps <= 256:
        raise ValueError("steps must be in [8, 256]")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        raise ValueError("scale must be finite and in [0.25, 2.0]")


def _ground_truth(t):
    """Toy oscillators; cycles per synthetic tick, not physical calibration."""
    frac = (t / 13) % 1
    sharp = math.exp(-((frac - 0.24) / 0.055) ** 2)
    tail = math.exp(-((frac - 0.48) / 0.12) ** 2)
    delayed = ((t - 2) / 13) % 1
    pulse = max(0.0, math.sin(math.pi * delayed)) ** 3 * math.exp(-1.3 * delayed)
    return (0.10 * math.sin(math.tau * frac) + 0.72 * sharp - 0.20 * tail,
            pulse,
            0.52 * math.sin(math.tau * t / 31 + 0.3),
            0.25 + 0.07 * math.sin(math.tau * t / 89) + 0.03 * math.cos(math.tau * t / 61))


def _smoothing_weights(signal):
    """Local triangular smoother ignoring missing samples; nearest fallback."""
    valid = [idx for idx, value in enumerate(signal) if value is not None]
    if not valid:
        raise ValueError("no observed samples")
    result = []
    for idx in range(len(signal)):
        nearby = [j for j in range(max(0, idx - 2), min(len(signal), idx + 3))
                  if signal[j] is not None]
        if nearby:
            weights = [3 - abs(j - idx) for j in nearby]
            total = sum(weights)
            result.append([(j, w / total) for j, w in zip(nearby, weights)])
        else:
            closest = min(valid, key=lambda j: (abs(j - idx), j))
            result.append([(closest, 1.0)])
    return result


def _reconstruct(signal):
    return [sum(signal[j] * w for j, w in weights) for weights in _smoothing_weights(signal)]


def _rmse(values):
    return math.sqrt(sum(x * x for x in values) / len(values))


def _diagnose(truth, observed, rebuilt):
    errors = [estimate - genuine for estimate, genuine in zip(rebuilt, truth)]
    visible = [idx for idx, value in enumerate(observed) if value is not None]
    absolute = sorted(map(abs, errors))
    residual_p95 = absolute[math.ceil(0.95 * len(absolute)) - 1]
    mean = sum(rebuilt) / len(rebuilt)
    return {
        "observed_ticks": len(visible),
        "raw_rmse_observed_only": _rmse([observed[i] - truth[i] for i in visible]),
        "reconstruction_rmse_matched_observed": _rmse([errors[i] for i in visible]),
        "reconstruction_rmse_all": _rmse(errors),
        "reconstruction_bias": sum(errors) / len(errors),
        "residual_absolute_p95": residual_p95,
        "reconstruction_mean": mean,
        "reconstruction_rms_variation": _rmse([value - mean for value in rebuilt]),
        "reconstruction_range": max(rebuilt) - min(rebuilt),
    }


def run(seed=0, steps=64, scale=1.0):
    """Generate, perturb and reconstruct known synthetic trajectories."""
    _inputs(seed, steps, scale)
    rng = random.Random(seed)
    truth_values = list(zip(*(_ground_truth(t) for t in range(steps))))
    dropout = []
    motion = []
    remaining = 0
    for t in range(steps):
        # Bound independent corruption and keep both ends available for fallback.
        lost = 0 < t < steps - 1 and rng.random() < 0.08 * scale
        dropout.append(lost)
        if not remaining and rng.random() < 0.06 * scale:
            remaining = 1 + rng.randrange(3)
        motion.append(remaining > 0)
        remaining = max(0, remaining - 1)

    series = {"observed_mask": [float(not lost) for lost in dropout],
              "motion_mask": [float(active) for active in motion]}
    channels = {}
    for channel, truth in zip(_CHANNELS, truth_values):
        source = []
        for t, actual in enumerate(truth):
            artifact = 0.32 * math.sin(math.tau * t / 5) if motion[t] else 0.0
            noise = rng.gauss(0.0, 0.09)
            source.append(None if dropout[t] else actual + scale * (artifact + noise))
        weights = _smoothing_weights(source)
        rebuilt = [sum(source[j] * w for j, w in row) for row in weights]
        # Conditional on the fixed missingness mask, white-noise variances add.
        sigma = 0.09 * scale
        propagated_sigma = [sigma * math.sqrt(sum(w*w for _, w in row)) for row in weights]
        series[f"{channel}_truth"] = list(truth)
        series[f"{channel}_reconstructed"] = rebuilt
        series[f"{channel}_propagated_white_noise_sigma"] = propagated_sigma
        channels[channel] = _diagnose(truth, source, rebuilt)
    return {
        "series": series,
        "metrics": {"channels": channels, "missing_ticks": sum(dropout),
                    "motion_ticks": sum(motion)},
        "limitations": ("Dimensionless synthetic signals only. Residual p95 is the empirical error "
                        "against this run's synthetic truth. Propagated sigma covers independent synthetic "
                        "white noise only, excluding motion and smoothing bias."),
    }
