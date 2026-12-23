"""Finite partial maps, typed Schwarz boundaries and greatest fixed points."""
from dataclasses import dataclass
from types import MappingProxyType
from collections import defaultdict
from typing import Hashable, Mapping
from .rational import rational


@dataclass(frozen=True)
class BoundaryPartition:
    """Disjoint source subsets A (unique), O (ambiguous), P (undefined)."""
    unique: frozenset
    ambiguous: frozenset
    undefined: frozenset


@dataclass(frozen=True)
class ValidityResult:
    domain: frozenset
    # S0 = A; remaining entries show each strict reduction, ending at m2.
    trace: tuple
    # First failing operations when each state was removed.
    causes: Mapping[Hashable, tuple]


class Observation:
    """A finite, explicitly partial map from states to hashable observations.

    Missing key means undefined. None and zero are valid observation values.
    """
    def __init__(self, source, mapping):
        self.source = frozenset(source)
        mapping = dict(mapping)
        if not mapping.keys() <= self.source:
            raise ValueError("observation domain must be contained in source")
        fibers = defaultdict(set)
        for state, value in mapping.items():
            fibers[value].add(state)
        self.mapping = MappingProxyType(mapping)
        self.fibers = MappingProxyType(
            {value: frozenset(states) for value, states in fibers.items()})

    @property
    def domain(self):
        return frozenset(self.mapping)

    @property
    def partition(self):
        unique = frozenset().union(
            *(s for s in self.fibers.values() if len(s) == 1))
        return BoundaryPartition(unique, self.domain - unique,
                                 self.source - self.domain)

    def candidates(self, value):
        """Compatible states in the specified domain; empty if outside image."""
        return self.fibers.get(value, frozenset())

    def factor(self, quantity):
        """Factor q through this map iff q is constant on every fiber."""
        if set(quantity) != self.domain:
            raise ValueError("quantity domain must equal observation domain")
        result = {}
        for value, states in self.fibers.items():
            state = next(iter(states))
            q = quantity[state]
            if any(quantity[u] != q for u in states):
                raise ValueError(f"quantity not constant on fiber {value!r}")
            result[value] = q
        return result

    def refine(self, *others):
        """Joint map on the intersection of explicitly defined domains."""
        if any(other.source != self.source for other in others):
            raise ValueError("joint maps require the same declared source")
        observations = (self,) + others
        domain = self.domain.intersection(*(o.domain for o in others))
        return Observation(self.source, {
            u: tuple(o.mapping[u] for o in observations) for u in domain})

    def greatest_validity(self, operations):
        """Greatest m2 closed under all supplied named partial operations.

        Values outside source are allowed as explicit departures. Undefined
        keys are reported separately from departures. Closure is not physical
        stability and does not infer a dynamical law.
        """
        ops = {name: dict(op) for name, op in operations.items()}
        for name, op in ops.items():
            if not op.keys() <= self.source:
                raise ValueError(f"operation {name!r} has domain outside source")
        current = self.partition.unique
        trace = [current]
        causes = {}
        while True:
            failed = {}
            for u in current:
                why = []
                for name, op in ops.items():
                    if u not in op:
                        why.append((name, "undefined"))
                    elif op[u] not in current:
                        why.append((name, "leaves current domain"))
                if why:
                    failed[u] = tuple(why)
            if not failed:
                return ValidityResult(current, tuple(trace),
                                      MappingProxyType(causes))
            causes.update(failed)
            current = current - failed.keys()
            trace.append(current)


def one_sided_zero(evaluation):
    """Finite type 1, defined nonnegative values with both zero and positive."""
    q = {u: rational(v) for u, v in evaluation.items()}
    if not q or any(v < 0 for v in q.values()):
        raise ValueError("type 1 requires a nonempty nonnegative evaluation")
    if 0 not in q.values() or not any(v > 0 for v in q.values()):
        raise ValueError("type 1 requires zero and positive values")
    return frozenset(u for u, v in q.items() if v == 0)


def signed_transition_zero(evaluation, successors):
    """Finite directed type 2: opposite signs connected through a zero state.

    Both directed edges must exist; two outgoing edges alone are insufficient.
    Undefined evaluations are excluded. This is not a continuous-topology test.
    """
    q = {u: rational(v) for u, v in evaluation.items()}
    graph = {u: set(vs) & q.keys() for u, vs in successors.items() if u in q}
    incoming = defaultdict(set)
    for u, vs in graph.items():
        for v in vs:
            incoming[v].add(u)
    return frozenset(u for u, v in q.items() if v == 0 and
                     any(q[a] * q[b] < 0 for a in incoming[u]
                         for b in graph.get(u, ())))
