import itertools
import unittest
from fractions import Fraction as F
from machwerk_relational import (
    Observation, check_ratios, one_sided_zero, signed_transition_zero,
    minimum_design, compare_intervals,
)


class ObservationTests(unittest.TestCase):
    def test_partition_zero_none_absent(self):
        obs = Observation(range(5), {0: None, 1: 0, 2: 0, 3: "unique"})
        self.assertEqual(obs.partition.unique, {0, 3})
        self.assertEqual(obs.partition.ambiguous, {1, 2})
        self.assertEqual(obs.partition.undefined, {4})
        self.assertEqual(obs.candidates(None), {0})
        self.assertEqual(obs.candidates("missing"), set())

    def test_factor_ambiguous_state_identifiable_quantity(self):
        obs = Observation("abc", {"a": 0, "b": 0, "c": 1})
        self.assertEqual(obs.factor(dict(a=2, b=2, c=3)), {0: 2, 1: 3})
        with self.assertRaises(ValueError):
            obs.factor(dict(a=2, b=3, c=3))
        with self.assertRaises(ValueError):
            obs.factor(dict(a=2, b=2))

    def test_reject_outside_domain(self):
        with self.assertRaises(ValueError):
            Observation("ab", {"c": 0})

    def test_joint_map_preserves_missing(self):
        a = Observation(range(4), {0: 1, 1: 1, 2: 2})
        b = Observation(range(4), {0: 0, 1: 1, 3: 1})
        joint = a.refine(b)
        self.assertEqual(joint.partition.unique, {0, 1})
        self.assertEqual(joint.partition.undefined, {2, 3})
        with self.assertRaises(ValueError):
            a.refine(Observation(range(5), {}))

    def test_fixed_point_trace_and_causes(self):
        obs = Observation("abcde", dict(a=1, b=2, c=3, d=3, e=4))
        result = obs.greatest_validity({"advance": dict(a="b", b="c", e="e")})
        self.assertEqual(result.trace, ({"a", "b", "e"}, {"a", "e"}, {"e"}))
        self.assertEqual(result.domain, {"e"})
        self.assertEqual(result.causes["b"], (("advance", "leaves current domain"),))
        self.assertEqual(result.causes["a"], (("advance", "leaves current domain"),))
        missing = obs.greatest_validity({"empty": {}})
        self.assertEqual(missing.domain, set())
        self.assertEqual(missing.causes["e"], (("empty", "undefined"),))
        self.assertEqual(obs.greatest_validity({}).domain, obs.partition.unique)

    def test_exact_finite_exhaustion(self):
        source = set(range(3))
        obs = Observation(source, dict(enumerate(range(3))))
        subsets = [set(s) for n in range(4) for s in itertools.combinations(source, n)]
        for values in itertools.product((None, 0, 1, 2, 3), repeat=3):
            op = {u: v for u, v in enumerate(values) if v is not None}
            valid = [s for s in subsets if all(u in op and op[u] in s for u in s)]
            expected = set().union(*valid)
            self.assertEqual(obs.greatest_validity({"T": op}).domain, expected)

    def test_multiple_operations(self):
        obs = Observation("abc", dict(a=1, b=2, c=3))
        result = obs.greatest_validity({
            "T1": dict(a="b", b="b", c="c"), "T2": dict(a="a", c="c")})
        self.assertEqual(result.domain, {"c"})
        self.assertEqual(result.causes["b"], (("T2", "undefined"),))

    def test_operation_outside_source(self):
        obs = Observation("ab", dict(a=1, b=2))
        with self.assertRaises(ValueError):
            obs.greatest_validity({"T": dict(c="a")})

    def test_typed_boundaries(self):
        obs = Observation(("2D", "-", "0", "+"), {"-": 0, "0": 0, "+": 0})
        z = {"-": -1, "0": 0, "+": 1}
        self.assertEqual(one_sided_zero({u: abs(v) for u, v in z.items()}), {"0"})
        self.assertEqual(signed_transition_zero(z, {"-": ["0"], "0": ["+"]}), {"0"})
        self.assertEqual(obs.partition.ambiguous, {"-", "0", "+"})
        self.assertEqual(obs.partition.undefined, {"2D"})
        self.assertFalse(signed_transition_zero(z, {"0": ["-", "+"]}))
        self.assertFalse(signed_transition_zero(z, {"2D": ["0"], "0": ["+"]}))

    def test_optional_type1_and_scale(self):
        for q in ({}, {0: 1}, {0: 0}, {0: -1, 1: 0, 2: 1}):
            with self.assertRaises(ValueError):
                one_sided_zero(q)
        self.assertEqual(one_sided_zero({"a": 0, "b": "123/17"}), {"a"})

    def test_recode_all_partial_maps(self):
        source = set(range(4))
        for values in itertools.product((None, 0, 1, 2), repeat=4):
            pi = {u: y for u, y in enumerate(values) if y is not None}
            base = Observation(source, pi).partition
            self.assertEqual(base.unique | base.ambiguous | base.undefined, source)
            self.assertFalse(base.unique & base.ambiguous)
            self.assertFalse(base.unique & base.undefined)
            self.assertFalse(base.ambiguous & base.undefined)
            for perm in itertools.permutations(range(4)):
                g = dict(enumerate(perm))
                recoded = Observation(source, {g[u]: 7-y for u,y in pi.items()}).partition
                for key in ("unique", "ambiguous", "undefined"):
                    self.assertEqual(getattr(recoded, key),
                                     {g[u] for u in getattr(base, key)})


def cycle_oracle(edges):
    links = {}
    for u, v, r in edges:
        links[u, v] = r
        links[v, u] = 1/r
    vs = sorted({v for e in edges for v in e[:2]})
    for n in range(3, len(vs)+1):
        for cyc in itertools.permutations(vs, n):
            if cyc[0] != min(cyc):
                continue
            product = F(1)
            for u, v in zip(cyc, cyc[1:]+cyc[:1]):
                if (u, v) not in links:
                    break
                product *= links[u, v]
            else:
                if product != 1:
                    return False
    return True


class TRDTests(unittest.TestCase):
    def test_triangle(self):
        result = check_ratios([("a", "b", 2), ("b", "c", 3), ("a", "c", 6)])
        self.assertTrue(result.consistent)
        self.assertTrue(result.has_internal_check)
        self.assertEqual(result.cycle_rank, 1)
        self.assertEqual(result.representatives["a"]/result.representatives["c"], 6)
        self.assertEqual(result.cycles[0].product, 1)

    def test_square_with_local_triangles(self):
        edges = []
        for k, (i, j, x) in enumerate([("a","b",F(2)), ("b","c",F(3)),
                                        ("c","d",F(2)), ("d","a",F(1,11))]):
            tri = [(i,j,x), (i,f"aux{k}",x), (f"aux{k}",j,F(1))]
            self.assertTrue(check_ratios(tri).consistent)
            edges.extend(tri)
        self.assertFalse(check_ratios(edges).consistent)

    def test_isolated_and_empty(self):
        result = check_ratios([(0, 1, 2)], vertices=[None, 3])
        self.assertEqual(len(result.components), 3)
        self.assertEqual(result.cycle_rank, 0)
        self.assertFalse(result.has_internal_check)
        self.assertTrue(result.consistent)
        self.assertTrue(check_ratios([]).consistent)

    def test_invalid_edges(self):
        for edges in ([(0,1,0)], [(0,1,-1)], [(0,0,1)], [(0,1,1),(1,0,1)],
                      [(0,1,"1/0")], [(0,1,True)], [(0,1,0.2)], [(0,1,"NaN")]):
            with self.assertRaises(ValueError):
                check_ratios(edges)

    def test_rational_strings(self):
        result = check_ratios([("a", "b", "0.1"), ("b", "c", "3/2"),
                               ("a", "c", "0.15")])
        self.assertTrue(result.consistent)

    def test_every_four_vertex_graph(self):
        pairs = tuple(itertools.combinations(range(4), 2))
        for weights in itertools.product((None, F(1,2), F(1), F(2)), repeat=6):
            edges = [(i,j,x) for (i,j),x in zip(pairs,weights) if x is not None]
            actual = check_ratios(edges, vertices=range(4))
            self.assertEqual(actual.consistent, cycle_oracle(edges), edges)
            self.assertEqual(actual.cycle_rank, len(edges)-4+len(actual.components))
            rev = check_ratios([(j,i,1/x) for i,j,x in edges], vertices=range(4))
            self.assertEqual((rev.consistent,rev.cycle_rank),
                             (actual.consistent,actual.cycle_rank))
            links = {(i,j): x for i,j,x in edges}
            links.update({(j,i):1/x for i,j,x in edges})
            for cycle in actual.cycles:
                self.assertEqual(cycle.path[0],cycle.path[-1])
                self.assertEqual(len(cycle.path)-1,len(set(cycle.path)))
                product = F(1)
                for u,v in zip(cycle.path,cycle.path[1:]):
                    product *= links[u,v]
                self.assertEqual(cycle.product, product)


class DesignTests(unittest.TestCase):
    def test_minimum_design_multiple_optima(self):
        channels = {"A": dict(a=0,b=0,c=1), "B": dict(a=0,b=1,c=0),
                    "C": dict(a=1,b=0,c=0)}
        result = minimum_design("abc", channels)
        self.assertTrue(result.possible)
        self.assertEqual(result.minimum_size, 2)
        self.assertEqual(set(result.designs), {("A","B"),("A","C"),("B","C")})

    def test_target_vs_full_state(self):
        channels = {"A": dict(a=0,b=0,c=1)}
        self.assertFalse(minimum_design("abc", channels).possible)
        result = minimum_design("abc", channels, quantity=dict(a="x",b="x",c="y"))
        self.assertEqual(result.designs, (("A",),))

    def test_partial_not_silent(self):
        result = minimum_design("abc", {"A": dict(a=0,b=1)})
        self.assertFalse(result.possible)
        self.assertEqual(set(result.unresolved_pairs), {("a","b"),("a","c"),("b","c")})

    def test_constant_target_needs_no_channel(self):
        result = minimum_design("abc", {}, quantity=dict(a=1,b=1,c=1))
        self.assertEqual(result.minimum_size, 0)
        self.assertEqual(result.designs, ((),))

    def test_all_binary_three_state_designs(self):
        states = range(3)
        for sequences in itertools.product(itertools.product(range(2),repeat=3), repeat=3):
            channels = {i:dict(zip(states,seq)) for i,seq in enumerate(sequences)}
            expected = []
            for n in range(4):
                for picks in itertools.combinations(range(3), n):
                    signatures = {tuple(channels[k][u] for k in picks) for u in states}
                    if len(signatures) == 3:
                        expected.append(picks)
                if expected:
                    break
            result = minimum_design(states,channels)
            self.assertEqual(result.possible,bool(expected))
            self.assertEqual(result.designs,tuple(expected))

    def test_outside_target(self):
        with self.assertRaises(ValueError):
            minimum_design("ab", {}, quantity={"a": 1})

    def test_interval_comparison(self):
        preds = {"good":dict(x="0.5",y="1/2"), "bad":dict(x="0.8"),
                 "unknown":dict(x="1/2")}
        result = compare_intervals(preds,dict(x=("0.5","3/5"),y=("0.4","0.5")))
        self.assertEqual(result.compatible,{"good"})
        self.assertEqual(result.incompatible,{"bad"})
        self.assertEqual(result.indeterminate,{"unknown"})
        self.assertEqual(result.violated,{"bad":("x",)})
        self.assertEqual(result.missing,{"bad":("y",),"unknown":("y",)})

    def test_inverted_interval(self):
        with self.assertRaises(ValueError):
            compare_intervals({}, {"x": (1,0)})


if __name__ == "__main__":
    unittest.main()
