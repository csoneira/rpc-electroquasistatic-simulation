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
from .external_data import (
    DatasetFormatError,
    ExternalDataset,
    load_experimental_dataset,
    load_reference_dataset,
)
from .requirements import (
    FINAL_STATE_ONLY,
    TEMPORAL_FIELD_HISTORY,
    VOLTAGE_RELAXATION_HISTORY,
    OutputRequirements,
    merge_requirements,
)
from .store import (
    StoredPointResult,
    StoredRegionResult,
    load_stored_point,
    load_stored_region,
)
from .validation import rmse, interpolate_prediction

__all__ = [
    "FINAL_STATE_ONLY",
    "DatasetFormatError",
    "ExternalDataset",
    "GapFieldComparison",
    "OutputRequirements",
    "StoredPointResult",
    "StoredRegionResult",
    "TEMPORAL_FIELD_HISTORY",
    "VOLTAGE_RELAXATION_HISTORY",
    "compare_gap_fields",
    "field_state_metrics",
    "interpolate_prediction",
    "load_stored_point",
    "load_stored_region",
    "load_experimental_dataset",
    "load_reference_dataset",
    "merge_requirements",
    "passive_current_metrics",
    "rmse",
    "temporal_history_dataframe",
]
