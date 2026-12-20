"""Bounded synthetic input admission, not operational authorization."""
from dataclasses import dataclass, asdict
import hashlib
import json

STATIONS = tuple(f"r{i:02}" for i in range(1, 9))


class Refused(ValueError):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


@dataclass(frozen=True)
class Request:
    station: str
    seed: int
    steps: int
    scale: float

    def replay(self):
        return asdict(self)


def admit(data):
    if type(data) is not dict or set(data) != {"station", "seed", "steps", "scale"}:
        raise Refused("Unexpected or missing fields")
    station, seed, steps, scale = (data[k] for k in ("station","seed","steps","scale"))
    if type(station) is not str or station not in STATIONS:
        raise Refused("Not a synthetic station")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise Refused("Seed outside uint32")
    if type(steps) is not int or not 8 <= steps <= 256:
        raise Refused("Outside step budget")
    if type(scale) not in (int, float) or not 0.25 <= scale <= 2:
        raise Refused("Outside dimensionless scale bound")
    return Request(station, seed, steps, float(scale))


def witness(request):
    req = admit(request.replay())
    return {"decision": "synthetic_allowlist_only", "authority": "none",
            "physical_intervention_allowed": False, "request_sha256": digest(req.replay())}
