"""Study/validation analysis layer for MRPC simulation outputs.

This package may depend on :mod:`mrpc_sim`. The reverse dependency is forbidden:
production simulation code must not import analysis, plotting, paper-specific
validation or comparison logic.
"""

from .metrics import (
    field_state_metrics,
    passive_current_metrics,
    temporal_history_dataframe,
)
from .comparisons import GapFieldComparison, compare_gap_fields
from .validation import rmse, interpolate_prediction

__all__ = [
    "GapFieldComparison",
    "compare_gap_fields",
    "field_state_metrics",
    "interpolate_prediction",
    "passive_current_metrics",
    "rmse",
    "temporal_history_dataframe",
]
