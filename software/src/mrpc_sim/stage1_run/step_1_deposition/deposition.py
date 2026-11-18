from __future__ import annotations

"""Public Step 1 deposition API.

Implementation is separated by responsibility: contracts, geometric transport,
charge-closure evaluation, and the EQS residual Jacobian. This facade preserves
existing import paths while production code migrates to the focused modules.
"""

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import (
    DepositionError, SurfaceDepositionComponent, SurfaceDepositionKernel,
    LocalGapColumnGeometry, DepositionResult,
)
from mrpc_sim.stage1_run.step_1_deposition.deposition_models import (
    ZERO_SPREAD_BACKEND, GAUSSIAN_SPECIES_SPREAD_BACKEND,
    LIGHTWEIGHT_MONTE_CARLO_BACKEND, configured_deposition_backend,
    validate_deposition_geometry_compatibility,
    evaluate_local_gap_column_deposition,
    evaluate_gaussian_species_spread_deposition,
    evaluate_lightweight_monte_carlo_deposition, evaluate_gap_column_deposition,
)
from mrpc_sim.stage1_run.step_1_deposition.deposition_jacobian import (
    deposition_residual_jacobian, local_gap_column_residual_jacobian,
)
from mrpc_sim.stage1_run.step_1_deposition.deposition_geometry import (
    _append_sparse_entry, _build_sparse, _spacer_runs,
    _base_plate_receiver_layout, _extended_receiver_layout, _plate_row,
    _first_spacer_intersection, _gaussian_destination_weights,
    _truncated_normal_samples, _nearest_detector_index, _mc_destination_weights,
)
