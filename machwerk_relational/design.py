"""Finite model discrimination and smallest exact observation designs."""
from dataclasses import dataclass
from itertools import combinations
from typing import Optional
from .finite import Observation
from .rational import rational


@dataclass(frozen=True)
class DesignResult:
    possible: bool
    minimum_size: Optional[int]
    designs: tuple
    unresolved_pairs: tuple


def minimum_design(source, channels, *, quantity=None):
    """Find every smallest subset of exact channels identifying a target.

    Default target is the complete state, not just a scalar quantity.
    A design must be defined on every state in source (no silent exclusion).
    Partial channels are therefore not eligible for this design problem.
    Exhaustive enumeration is exponential in the number of eligible channels.
    Outputs are relative to the supplied finite candidate set and exact
    observations, not a statistical guarantee or a general experiment planner.
    """
    source = tuple(dict.fromkeys(source))
    states = set(source)
    target = {u: u for u in source} if quantity is None else dict(quantity)
    if target.keys() != states:
        raise ValueError("target must be defined on the entire source")
    maps = {}
    for name, mapping in channels.items():
        obs = Observation(states, mapping)
        if obs.domain == states:
            maps[name] = obs.mapping
    pairs = tuple((u, v) for u, v in combinations(source, 2)
                  if target[u] != target[v])
    distinguished = {name: {i for i, (u, v) in enumerate(pairs)
                            if obs[u] != obs[v]} for name, obs in maps.items()}
    required = set(range(len(pairs)))
    union = set().union(*distinguished.values())
    if union != required:
        return DesignResult(False, None, (),
                            tuple(pairs[i] for i in sorted(required - union)))
    names = tuple(maps)
    for size in range(len(names) + 1):
        solutions = []
        for combo in combinations(names, size):
            if set().union(*(distinguished[name] for name in combo)) == required:
                solutions.append(combo)
        if solutions:
            return DesignResult(True, size, tuple(solutions), ())
    raise AssertionError("all eligible channels together must cover all pairs")


@dataclass(frozen=True)
class ModelVerdict:
    compatible: frozenset
    incompatible: frozenset
    indeterminate: frozenset
    violated: dict
    missing: dict


def compare_intervals(predictions, observations):
    """Classify exact scalar predictions against supplied closed intervals.

    predictions maps model -> {observable: exact rational}.
    observations maps observable -> (lower, upper), both exact rationals.
    Missing prediction is indeterminate unless another measurement contradicts
    the model. Compatibility means no contradiction within these supplied
    deterministic bounds, not model truth, a p-value or a confidence level.
    """
    bounds = {}
    for name, pair in observations.items():
        lo, hi = map(rational, pair)
        if lo > hi:
            raise ValueError(f"inverted observation interval for {name!r}")
        bounds[name] = (lo, hi)
    compatible, incompatible, indeterminate = set(), set(), set()
    violated, missing = {}, {}
    for model, values in predictions.items():
        exact = {name: rational(value) for name, value in values.items()}
        bad = []
        absent = []
        for name, (lo, hi) in bounds.items():
            if name not in exact:
                absent.append(name)
            elif not lo <= exact[name] <= hi:
                bad.append(name)
        if bad:
            incompatible.add(model)
            violated[model] = tuple(bad)
        elif absent:
            indeterminate.add(model)
        else:
            compatible.add(model)
        if absent:
            missing[model] = tuple(absent)
    return ModelVerdict(frozenset(compatible), frozenset(incompatible),
                        frozenset(indeterminate), violated, missing)
