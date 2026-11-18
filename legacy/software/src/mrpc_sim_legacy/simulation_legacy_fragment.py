from __future__ import annotations

"""Archived case-based and in-memory region interfaces.

The production caller resolves and executes proposal runs instead.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np

from mrpc_sim_legacy.operating_points import case_definitions, case_end_time
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import FixedTimeStop, PhaseSpaceRegion, StopPolicy
from mrpc_sim.shared.results import PointResult, SimulationResult
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation, execute_point


def spec_from_case(cfg: dict, case: str, layout: str, spacer_shape: str) -> WorldRPCSpec:
    label, rho_ohm_cm, rate_hz_cm2 = case_definitions(cfg)[case]
    return WorldRPCSpec(
        cfg=cfg,
        point_id=case,
        label=label,
        rho_ohm_cm=float(rho_ohm_cm),
        rate_hz_cm2=float(rate_hz_cm2),
        layout=str(layout),
        spacer_shape=str(spacer_shape),
    )
def execute_region(
    region: PhaseSpaceRegion,
    stop_policy: StopPolicy | Mapping[str, StopPolicy],
    *,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None = None,
    operation_schedule: OperationSchedule | Mapping[str, OperationSchedule] | None = None,
    initial_potential_V: Mapping[str, np.ndarray] | None = None,
    progress=None,
) -> RegionResult:
    """Execute every independent point in a finite phase-space region."""

    results: list[PointResult] = []
    total = len(region.points)
    for index, point in enumerate(region.points):
        point_stop = stop_policy[point.point_id] if isinstance(stop_policy, Mapping) else stop_policy
        if isinstance(recording_policy, Mapping):
            point_recording = recording_policy.get(point.point_id, RecordingPolicy.final_only())
        else:
            point_recording = recording_policy or RecordingPolicy.final_only()
        if isinstance(operation_schedule, Mapping):
            point_operations = operation_schedule.get(point.point_id)
        else:
            point_operations = operation_schedule
        point_initial = (
            initial_potential_V.get(point.point_id)
            if initial_potential_V is not None
            else None
        )

        def point_progress(fraction, *, base=index, pid=point.point_id):
            if progress is not None:
                progress((base + fraction) / total, pid)

        results.append(
            execute_point(
                point,
                point_stop,
                recording_policy=point_recording,
                operation_schedule=point_operations,
                initial_potential_V=point_initial,
                progress=point_progress,
            )
        )
    return RegionResult(region=region, point_results=tuple(results))
def run_case(
    cfg: dict,
    case: str,
    layout: str,
    spacer_shape: str,
    *,
    end_time_s: float | None = None,
    checkpoints=None,
    progress=None,
) -> SimulationResult:
    """Backward-compatible convenience entry point for one named point."""

    spec = spec_from_case(cfg, case, layout, spacer_shape)
    if end_time_s is None:
        end_time_s = case_end_time(cfg, case)
    return SlowRPCSimulation(spec).run_transient(
        end_time_s=float(end_time_s), checkpoints=checkpoints, progress=progress
    )
