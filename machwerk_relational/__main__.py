"""JSON-file CLI for exact finite relational audits."""
import argparse
import json
from pathlib import Path
from .finite import Observation, one_sided_zero, signed_transition_zero
from .trd import check_ratios
from .design import minimum_design, compare_intervals


def audit(kind, spec):
    if kind == "trd":
        result = check_ratios(spec["edges"], vertices=spec.get("vertices", ()))
        return {"consistent": result.consistent,
                "cycle_rank": result.cycle_rank,
                "has_internal_check": result.has_internal_check,
                "representatives": {k: str(v) for k, v in result.representatives.items()},
                "components": [sorted(c) for c in result.components],
                "cycle_checks": [{"path": c.path, "product": str(c.product),
                                  "closed": c.closed} for c in result.cycles]}
    if kind == "observe":
        # JSON states and keys must be strings; observation values are scalar.
        obs = Observation(spec["source"], spec["observation"])
        p = obs.partition
        result = obs.greatest_validity(spec.get("operations", {}))
        out = {"unique": sorted(p.unique), "type_O": sorted(p.ambiguous),
               "type_P": sorted(p.undefined),
               "m2": sorted(result.domain),
               "m2_trace": [sorted(s) for s in result.trace],
               "m2_removals": dict(result.causes)}
        if "nonnegative_evaluation" in spec:
            if not set(spec["nonnegative_evaluation"]) <= obs.source:
                raise ValueError("nonnegative evaluation outside source")
            out["type_1"] = sorted(one_sided_zero(spec["nonnegative_evaluation"]))
        if "signed_evaluation" in spec:
            if not set(spec["signed_evaluation"]) <= obs.source:
                raise ValueError("signed evaluation outside source")
            out["type_2"] = sorted(signed_transition_zero(
                spec["signed_evaluation"], spec["successors"]))
        return out
    if kind == "design":
        result = minimum_design(spec["source"], spec["channels"],
                                quantity=spec.get("target"))
        return {"possible": result.possible, "minimum_size": result.minimum_size,
                "designs": result.designs, "unresolved_pairs": result.unresolved_pairs}
    result = compare_intervals(spec["predictions"], spec["observations"])
    return {"compatible": sorted(result.compatible),
            "incompatible": sorted(result.incompatible),
            "indeterminate": sorted(result.indeterminate),
            "violated": result.violated, "missing": result.missing}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("trd", "observe", "design", "compare"))
    parser.add_argument("file", type=Path, help="JSON specification")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(args.file.read_text(encoding="utf-8"), parse_float=str)
        result = audit(args.kind, spec)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
