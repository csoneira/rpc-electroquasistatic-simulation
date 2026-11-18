from __future__ import annotations

"""Compatibility facade for historical 2D scripts.

Canonical simulation mechanics live in :mod:`mrpc_sim.stage1_run.step_2_eqs_evolution.simulation`. This module
preserves the old result shape used by presentation/legacy scripts, but owns no
physics, timestep controller, Newton implementation, or model construction.
New code must use :mod:`mrpc_sim.stage1_run.step_2_eqs_evolution.simulation` directly.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from mrpc_sim.stage1_run.step_2_eqs_evolution.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim_legacy.operating_points import case_definitions, case_end_time, default_snapshot_times
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import (
    SlowRPCSimulation,
    WorldRPCSpec,
    build_model as build_simulation_model,
)
from mrpc_sim_legacy.simulation_legacy_fragment import spec_from_case
from mrpc_sim.shared.recording import RecordingPolicy


@dataclass
class RunResult2DNodal:
    """Historical pandas-oriented result shape retained for old scripts."""

    case: str
    label: str
    layout: str
    spacer_shape: str
    model: RPC2DNodalTemporal
    V: np.ndarray
    history: pd.DataFrame
    snapshots: dict[float, np.ndarray]
    end_time_s: float


def _legacy_result(core_result) -> RunResult2DNodal:
    from mrpc_analysis.shared.metrics import temporal_history_dataframe

    return RunResult2DNodal(
        case=core_result.case,
        label=core_result.label,
        layout=core_result.layout,
        spacer_shape=core_result.spacer_shape,
        model=core_result.model,
        V=core_result.V,
        history=temporal_history_dataframe(core_result),
        snapshots={
            float(k): np.asarray(v).copy()
            for k, v in core_result.snapshots.items()
        },
        end_time_s=float(core_result.end_time_s),
    )


def build_model(cfg: dict, case: str, layout: str, shape: str):
    """Compatibility wrapper around canonical model construction."""

    spec = spec_from_case(cfg, case, layout, shape)
    return spec.label, build_simulation_model(spec)


def build_operating_point_model(
    cfg: dict,
    rho_ohm_cm: float,
    rate_hz_cm2: float,
    layout: str,
    shape: str,
):
    """Compatibility wrapper around canonical model construction."""

    spec = WorldRPCSpec(
        cfg=cfg,
        point_id="operating_point",
        label="operating point",
        rho_ohm_cm=float(rho_ohm_cm),
        rate_hz_cm2=float(rate_hz_cm2),
        layout=str(layout),
        spacer_shape=str(shape),
    )
    return build_simulation_model(spec)


def _legacy_checkpoints(end_time_s: float, checkpoints):
    if checkpoints is None:
        return None
    return sorted(
        set([0.0, float(end_time_s)] + [float(t) for t in checkpoints])
    )


def run_case(
    cfg: dict,
    case: str,
    layout: str,
    shape: str,
    end_time_s: float | None = None,
    checkpoints=None,
    progress=None,
):
    """Run one named point canonically and adapt it to the historical ABI."""

    spec = spec_from_case(cfg, case, layout, shape)
    if end_time_s is None:
        end_time_s = case_end_time(cfg, case)
    if checkpoints is None:
        checkpoints = default_snapshot_times(float(end_time_s))
    core = SlowRPCSimulation(spec).run_transient(
        end_time_s=float(end_time_s),
        recording_policy=RecordingPolicy.temporal_analysis(),
        checkpoints=_legacy_checkpoints(float(end_time_s), checkpoints),
        progress=progress,
    )
    return _legacy_result(core)


def run_operating_point(
    cfg: dict,
    point_id: str,
    label: str,
    rho_ohm_cm: float,
    rate_hz_cm2: float,
    layout: str,
    shape: str,
    end_time_s: float,
    checkpoints=None,
    progress=None,
):
    """Run one arbitrary point canonically and adapt the historical result."""

    spec = WorldRPCSpec(
        cfg=cfg,
        point_id=str(point_id),
        label=str(label),
        rho_ohm_cm=float(rho_ohm_cm),
        rate_hz_cm2=float(rate_hz_cm2),
        layout=str(layout),
        spacer_shape=str(shape),
    )
    if checkpoints is None:
        checkpoints = default_snapshot_times(float(end_time_s))
    core = SlowRPCSimulation(spec).run_transient(
        end_time_s=float(end_time_s),
        recording_policy=RecordingPolicy.temporal_analysis(),
        checkpoints=_legacy_checkpoints(float(end_time_s), checkpoints),
        progress=progress,
    )
    return _legacy_result(core)


def run_all(
    cfg: dict,
    shapes=("disk", "fishing_line"),
    cases=None,
    layouts=("aligned", "staggered"),
    progress=None,
):
    """Run the complete historical shape/case/layout matrix."""

    if cases is None:
        cases = tuple(case_definitions(cfg))

    shapes = tuple(shapes)
    cases = tuple(cases)
    layouts = tuple(layouts)
    total = len(shapes) * len(cases) * len(layouts)
    done = 0
    output = {}

    for shape in shapes:
        output[shape] = {}
        for case in cases:
            output[shape][case] = {}
            for layout in layouts:
                tag = f"{shape}/{case}/{layout}"

                def report(fraction, base=done, label=tag):
                    if progress is not None:
                        progress((base + fraction) / total, label)

                output[shape][case][layout] = run_case(
                    cfg,
                    case,
                    layout,
                    shape,
                    progress=report,
                )
                done += 1

    return output
