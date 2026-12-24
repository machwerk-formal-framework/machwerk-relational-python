# MACHWERK | Relational Python

**Exact mathematical diagnostics for comparing models, tracing information loss, and designing distinguishing observations.**

[Monograph (2nd edition)](https://doi.org/10.5281/zenodo.25557750) · [Formal Core v2.0.0](https://github.com/machwerk-formal-framework/machwerk-relational-physics/releases/tag/v2.0.0) · [Quantum Gate Analysis](https://github.com/machwerk-formal-framework/machwerk-quantum-gate-analysis) · [Newton Lab](https://github.com/machwerk-formal-framework/machwerk-relational-lab-newton) · [MIT License](LICENSE)

**Hardcover (second expanded edition):** 458 pages · ISBN 979-8-1563-2007-3 · [Amazon](https://www.amazon.de/dp/B0HXLKZNP7)

When do different models make the same observation? Which quantity remains identifiable when the underlying state is ambiguous? What additional comparison can distinguish competing models? Where does relational closure fail?

This dependency-free Python package implements finite, constructive diagnostics from the expanded second edition of MACHWERK by Stefan Schwarz (2026). It provides a reusable library, rather than a physics-specific simulation: use it on an explicitly specified candidate set, measurement interface, comparison network or system of partial operations.

## Install and run

Python 3.9 or later. No runtime third-party dependencies.

```bash
git clone https://github.com/machwerk-formal-framework/machwerk-relational-python.git
cd machwerk-relational-python
python3 -m pip install .
machwerk trd examples/network.json
```

The same command works without installing the package:

```bash
python3 -m machwerk_relational trd examples/network.json
python3 -m machwerk_relational observe examples/observation.json
python3 -m machwerk_relational design examples/design.json
python3 -m machwerk_relational compare examples/compare.json
python3 -m unittest discover -s tests -v
```

These example files are synthetic, deliberately constructed counterexamples. They are not experimental data. For published experimental estimates and a quantum-specific reproduction, see the linked Quantum Gate Analysis repository.

## 1. TRD: exact ratio closure and explicit counterexample cycles

In the positive ratio model, an oriented comparison `(i,j,x)` represents X(i,j) = R(i)/R(j). Three-Reaction Dynamics (TRD) requires at least three distinct comparison edges forming a simple cycle. Additional relations and coupled cycles are permitted. A cycle product must equal one; an inconsistent fundamental cycle is a concrete witness against global positive-ratio realization.

```python
from machwerk_relational import check_ratios

audit = check_ratios([
    ("a", "b", "2"),
    ("b", "c", "3"),
    ("c", "d", "2"),
    ("a", "d", "11"),
])
assert not audit.consistent
assert audit.cycle_rank == 1
for cycle in audit.cycles:
    print(cycle.path, cycle.product)
```

The ratio product is 12/11 or its reciprocal depending on the traversal. The exact fundamental-cycle basis suffices for global compatibility. Duplicate and reverse edges do not count as additional independent comparisons. A tree can be compatible without providing any internal closure test; inspect `has_internal_check`. Returned representatives are spanning-tree gauges (root = 1 per connected component), not globally fitted parameters. When inconsistent, they satisfy only the tree by construction.

Inputs use exact rational numbers: integers, `fractions.Fraction`, or strings such as `"0.15"` and `"3/20"`. Python binary floats are rejected. This avoids numerical roundoff in a symbolic compatibility check. For uncertain measurements, supplied bounds and their interpretation must be handled separately. Closed cycles with independently observed comparisons can test compatibility; algebraically manufactured comparisons do not supply independent evidence. No physical law, units or calibration are inferred by the graph.

## 2. Schwarz boundaries and the recursive validity domain

```python
from machwerk_relational import Observation

obs = Observation(
    ["A", "B", "C", "D", "E"],
    {"A": 0, "B": 0, "C": 1, "D": 2},
)
assert obs.partition.unique == {"C", "D"}
assert obs.partition.ambiguous == {"A", "B"}
assert obs.partition.undefined == {"E"}

# A particular quantity can be identifiable even if the state is not.
assert obs.factor({"A": 7, "B": 7, "C": 8, "D": 9}) == {0: 7, 1: 8, 2: 9}

# D leaves the individually reconstructible set under this operation.
result = obs.greatest_validity({"advance": {"C": "C", "D": "A"}})
assert result.domain == {"C"}
assert result.trace == ({"C", "D"}, {"C"})
print(result.causes)
```

The observation map is explicitly partial. The fibers are defined over its domain, not an assumed ambient geometry. A defined numerical zero (or even the Python value `None`) is not a missing key. The four Schwarz-boundary diagnoses are:

| Type | Meaning | API |
| --- | --- | --- |
| 1 | Defined one-sided, nonnegative zero; zero and positive values attainable | `one_sided_zero(evaluation)` |
| 2 | Defined signed zero admitting an opposite-sign crossing along supplied directed transitions | `signed_transition_zero(evaluation, successors)` |
| O | Non-singleton observation fiber | `obs.partition.ambiguous` |
| P | Undefined in the specified observation map | `obs.partition.undefined` |

These are context-dependent mathematical diagnoses, not four mandatory geometric surfaces. Types O and P are disjoint for a fixed map, while other diagnoses can overlap. Type 2 implements the finite directed transition example of the monograph, not a continuous-topology boundary finder. In particular, two outgoing arrows from zero do not establish an incoming-to-outgoing crossing.

`obs.refine(other)` constructs a joint observation on the intersection of explicitly defined domains. `obs.candidates(y)` returns a fiber. `obs.factor(q)` checks whether a defined quantity factors through the observation map. `greatest_validity` iterates the operator F(S) from the reconstruction set A, recording every strict reduction until the greatest fixed point m2. The result can be empty. It is an operation-relative validity domain, not a dynamical stability theorem.

## 3. Which measurements distinguish the models?

```python
from machwerk_relational import minimum_design

models = ["A", "B", "C", "D"]
channels = {
    "frequency": {"A": 1, "B": 1, "C": 2, "D": 2},
    "phase":     {"A": 0, "B": 1, "C": 0, "D": 1},
    "redundant": {"A": 1, "B": 1, "C": 2, "D": 2},
}
result = minimum_design(models, channels)
assert result.minimum_size == 2
assert set(result.designs) == {("frequency", "phase"), ("phase", "redundant")}

# If only the frequency family matters, one measurement suffices.
target = {"A": "low", "B": "low", "C": "high", "D": "high"}
assert minimum_design(models, channels, quantity=target).minimum_size == 1
```

The algorithm builds the finite set of pairs that differ in the target quantity and searches for all smallest channel subsets separating every pair. If no such design exists, it returns unresolved pairs. Partial channels are excluded from this particular all-states design problem, not treated as zeros and not used to silently drop candidates. The exhaustive search is exponential in the number of eligible channels; it is intended for small model sets and sensor designs.

The included quantum-themed design example has three idealized candidate models (two opposite-sign coherent phase errors and one stochastic error). One X measurement is identical across them; repeated-gate X distinguishes stochastic from coherent but not the sign; exact Y sign distinguishes all three in this specified model set. This is a deliberately idealized structural-identifiability example, not a real-world guarantee of measurement precision.

## 4. Compare models against explicit intervals

```python
from machwerk_relational import compare_intervals

models = {
    "coherent": {"n1": "1/4", "n2": "3/4"},
    "stochastic": {"n1": "1/4", "n2": "3/8"},
    "single_gate_only": {"n1": "1/4"},
}
bounds = {"n1": ("0.24", "0.26"), "n2": ("0.74", "0.76")}
result = compare_intervals(models, bounds)
assert result.compatible == {"coherent"}
assert result.incompatible == {"stochastic"}
assert result.indeterminate == {"single_gate_only"}
```

The intervals here are artificial closed bounds used for illustration. A model is incompatible if at least one defined prediction falls outside the supplied bounds; missing predictions are indeterminate unless another measurement contradicts the model. The output names violated and missing observables. Compatibility is not confirmation of model truth, and a user-supplied interval is not automatically a statistical confidence interval.

## CLI file formats and API

All four commands accept JSON files; use string state identifiers and scalar observation values for JSON inputs, and exact rational strings for numbers in mathematical evaluations. The Python API also accepts other hashable states and observation values. The linked examples document every required JSON field:

- [trd](examples/network.json): `edges` and optional `vertices`.
- [observe](examples/observation.json): `source`, `observation`, optional `operations`, `nonnegative_evaluation`, and `signed_evaluation` with `successors`.
- [design](examples/design.json): `source`, `channels` and optional `target`.
- [compare](examples/compare.json): `predictions` and `observations`.

The CLI emits a JSON diagnostic and exits with status 2 on invalid input. A scientifically incompatible model or network is a valid diagnostic result (exit 0), not a process failure.

## Mathematical scope and verification

This project implements finite observation maps and exact positive quotient comparisons. It does not claim to implement arbitrary continuous U-spaces, quantum tomography, stochastic estimation, or a complete theory of physical dynamics. It is a tool for checking what follows from the declared model and what additional assumptions remain necessary.

The test suite includes an independently enumerated oracle for all 4,096 simple graphs on four possible vertices with absent edges or ratios 1/2, 1, 2, including reversed orientations; 256 partial maps with 24 source recodings each; brute-force fixed-point and binary design oracles; coupled locally closed but globally inconsistent cycles; missing-vs-zero and sign-crossing counterexamples; interval comparisons; and CLI tests.

## Research and contribution

Researchers, doctoral students and Python developers are welcome to examine the assumptions, reproduce the examples, report mathematical counterexamples or propose finite model-comparison cases. For reproducible issue reports, include the smallest relevant input, expected result and the exact definitions or assumptions in question. No private laboratory data should be included.

Stefan Schwarz · Independent Researcher · [ORCID](https://orcid.org/0009-0002-2093-8525)

If you use the software, please cite the repository and the [second-edition monograph](https://doi.org/10.5281/zenodo.25557750). Citation metadata are provided in [CITATION.cff](CITATION.cff).

Software and associated repository documentation: [MIT License](LICENSE). The monograph has its own license.
