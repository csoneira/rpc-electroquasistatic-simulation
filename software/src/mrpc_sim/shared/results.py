from __future__ import annotations

"""Primitive result contract shared by execution and persistence."""

from dataclasses import dataclass
from typing import Mapping

import numpy as np

from mrpc_sim.backends.api import EQSSpatialModel, SimulationPointSpec
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy


@dataclass(frozen=True)
class SimulationResult:
    """Finished primitive result for one fixed experiment."""

    spec: SimulationPointSpec
    model: EQSSpatialModel
    final_potential_V: np.ndarray
    snapshots: Mapping[float, np.ndarray]
    times_s: np.ndarray
    accepted_dt_s: np.ndarray
    max_gap_field_change_fraction: np.ndarray
    potential_history_V: np.ndarray | None
    end_time_s: float
    stop_reason: str
    completed: bool
    supersteps: int
    recording_policy: RecordingPolicy
    operation_schedule: OperationSchedule | None = None
    applied_operation_events: tuple[Mapping[str, object], ...] = ()
    initial_state_source: str = "model_default"
    step3_status: str = "idle"
    resume_checkpoint: Mapping[str, object] | None = None
    simulation_input_digest: str | None = None
    terminal_reaction_history: Mapping[str, np.ndarray] | None = None
    initial_seed_provenance: Mapping[str, object] | None = None

    execution_environment: Mapping[str, object] | None = None
    effective_solver_settings: Mapping[str, object] | None = None
    potential_reference_V: np.ndarray | None = None
    potential_correction_V: np.ndarray | None = None
    # Restart-only fixed-reference epoch for split voltage-stability policies.
    stability_correction_history_V: np.ndarray | None = None
    # In-memory guard against relabeling a result with a mutated configuration.
    resolved_execution_signature: str | None = None

    @property
    def V(self) -> np.ndarray:
        return self.final_potential_V


