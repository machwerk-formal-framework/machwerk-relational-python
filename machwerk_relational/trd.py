"""Exact positive ratio networks and fundamental-cycle closure diagnostics."""
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping, Hashable
from .rational import rational


@dataclass(frozen=True)
class CycleCheck:
    path: tuple
    product: Fraction  # Product of ratios in the reported traversal direction.

    @property
    def closed(self):
        return self.product == 1


@dataclass(frozen=True)
class TRDResult:
    representatives: Mapping[Hashable, Fraction]
    components: tuple
    cycles: tuple

    @property
    def cycle_rank(self):
        return len(self.cycles)

    @property
    def consistent(self):
        return all(cycle.closed for cycle in self.cycles)

    @property
    def has_internal_check(self):
        return bool(self.cycles)


def check_ratios(edges, *, vertices=()):
    """Check R_i/R_j = Xij on a simple graph using exact rational arithmetic.

    Input edges are triples of hashable states i,j and positive exact ratios.
    Optional isolated vertices count as their own components. Each component
    has a representative gauge root = 1. The spanning-tree representatives
    satisfy the tree edges even if other edges are inconsistent.
    One fundamental cycle is witnessed for each non-tree edge. Acyclic graphs
    can be consistent, but they have no nontrivial internal closure check.
    Units and independent measurement provenance are the caller's responsibility.
    """
    adjacency = defaultdict(dict)
    oriented = []
    for u in vertices:
        adjacency[u]
    for i, j, raw in edges:
        x = rational(raw)
        if i == j or x <= 0:
            raise ValueError("distinct vertices and positive ratios required")
        if j in adjacency[i]:
            raise ValueError("duplicate or reverse edge is not a distinct comparison")
        adjacency[i][j] = x
        adjacency[j][i] = 1 / x
        oriented.append((i, j, x))
    rep, parents, components = {}, {}, []
    tree_edges = set()
    for root in adjacency:
        if root in rep:
            continue
        rep[root] = Fraction(1)
        parents[root] = (False, None)
        component = {root}
        queue = deque([root])
        while queue:
            u = queue.popleft()
            for v, x in adjacency[u].items():
                if v not in rep:
                    rep[v] = rep[u] / x
                    parents[v] = (True, u)
                    tree_edges.add(frozenset((u, v)))
                    component.add(v)
                    queue.append(v)
        components.append(frozenset(component))

    def ancestors(u):
        nodes = [u]
        while parents[u][0]:
            u = parents[u][1]
            nodes.append(u)
        return nodes

    cycles = []
    for i, j, x in oriented:
        if frozenset((i, j)) in tree_edges:
            continue
        # Cycle traverses the non-tree comparison i -> j, then j -> i
        # along the spanning tree. Compute product from actual edge values.
        jpath, ipath = ancestors(j), ancestors(i)
        indices = {u: k for k, u in enumerate(ipath)}
        k = next(k for k, u in enumerate(jpath) if u in indices)
        l = indices[jpath[k]]
        path = (i,) + tuple(jpath[:k+1]) + tuple(reversed(ipath[:l]))
        product = Fraction(1)
        for u, v in zip(path, path[1:]):
            product *= adjacency[u][v]
        cycles.append(CycleCheck(path, product))
    return TRDResult(MappingProxyType(rep), tuple(components), tuple(cycles))
