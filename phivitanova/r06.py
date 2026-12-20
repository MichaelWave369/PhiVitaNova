"""R06: normalized optical accounting in an abstract synthetic medium."""
import math
import random

_EVIDENCE = (
    ("partition", "model_definition", "docs/r06.md#model-and-evidence",
     "Interaction is split between synthetic absorption and removal by scattering."),
    ("attenuation", "model_assumption", "docs/r06.md#model-and-evidence",
     "Independent loss channels and exponential loss describe an idealized direct path."),
    ("profile", "synthetic_fixture", "docs/r06.md#model-and-evidence",
     "Index coefficients and depth contrasts are invented and are not fitted to tissue."),
    ("clinical", "not_established", "docs/r06.md#limitations",
     "No biological or therapeutic outcome has been established here."),
)


def _check(seed, steps, scale):
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Seed must be a uint32")
    if type(steps) is not int or not 8 <= steps <= 256:
        raise ValueError("Steps must be an integer in [8, 256]")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2.0:
        raise ValueError("Scale must be in [0.25, 2]")
    return float(scale)


def _partition(depth, absorb, scatter):
    total = absorb + scatter
    if not total or not depth:
        return 1.0, 0.0, 0.0
    direct = math.exp(-depth * total)
    removed = -math.expm1(-depth * total)
    absorbed = removed * (absorb / total)
    scattered = removed - absorbed
    return direct, absorbed, scattered


def run(seed=0, steps=64, scale=1.0):
    """Report direct and removed fractions, depth sensitivity and bracket, not dose."""
    scale = _check(seed, steps, scale)
    rng = random.Random(seed)
    contrast = rng.uniform(0.9, 1.1)
    series = {name: [] for name in ("synthetic_spectral_index", "direct_fraction", "absorbed_fraction",
                                    "scattered_fraction", "direct_bracket_low", "direct_bracket_high",
                                    "direct_depth_sensitivity")}
    max_residual = 0.0
    sensitivity_errors = []
    for i in range(steps):
        q = i / (steps - 1)
        absorb = 0.18 + 0.26 * math.exp(-((q - 0.35) / 0.22)**2)
        scatter = 0.1 + 0.15 * (1.0 - q)**2
        depth = scale * contrast * (0.85 + 0.30 * q)
        direct, absorbed, scattered = _partition(depth, absorb, scatter)
        lower = _partition(depth * 1.1, absorb, scatter)[0]
        upper = _partition(depth * 0.9, absorb, scatter)[0]
        derivative = -(absorb + scatter) * direct
        delta = depth * 0.001
        numerical = (_partition(depth + delta, absorb, scatter)[0]
                     - _partition(depth - delta, absorb, scatter)[0]) / (2.0 * delta)
        for traces, value in zip(series.values(), (q, direct, absorbed, scattered, lower, upper, derivative)):
            traces.append(value)
        max_residual = max(max_residual, abs(math.fsum((direct, absorbed, scattered)) - 1.0))
        sensitivity_errors.append(abs(numerical - derivative))
    return {
        "series": series,
        "metrics": {
            "max_fraction_balance_error": max_residual,
            "max_depth_derivative_residual": max(sensitivity_errors),
            "mean_bracket_width": math.fsum(b - a for a, b in zip(
                series["direct_bracket_low"], series["direct_bracket_high"])) / steps,
            "mean_absorbed_fraction": math.fsum(series["absorbed_fraction"]) / steps,
        },
        "evidence": [dict(id=name, classification=classification, source=source, statement=statement)
                     for name, classification, source, statement in _EVIDENCE],
        "limitations": ("Synthetic spectral index and depth have no mapping to wavelength, device settings, living "
                        "tissue or exposure. Fractions are normalized accounting categories, not dosage, "
                        "heating, biological effects or treatment. The depth bracket is a scenario contrast, "
                        "not statistical or clinical confidence."),
    }
