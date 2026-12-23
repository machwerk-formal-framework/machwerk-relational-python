"""MACHWERK finite relational analysis, second-edition reference semantics."""
from .finite import (BoundaryPartition, Observation, ValidityResult,
                     one_sided_zero, signed_transition_zero)
from .trd import CycleCheck, TRDResult, check_ratios
from .design import DesignResult, ModelVerdict, minimum_design, compare_intervals

__version__ = "0.1.0"

__all__ = [
    "BoundaryPartition", "Observation", "ValidityResult", "one_sided_zero",
    "signed_transition_zero", "CycleCheck", "TRDResult", "check_ratios",
    "DesignResult", "ModelVerdict", "minimum_design", "compare_intervals",
]
