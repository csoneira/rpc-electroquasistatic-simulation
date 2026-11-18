from __future__ import annotations

"""Historical reduced-order 1D distributed-RC runner.

This module is retained for regression/reference studies. Production MRPC
simulation uses :mod:`mrpc_sim.stage1_run.step_2_eqs_evolution.simulation`.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from mrpc_sim_legacy.reduced_order_1d.mesh1d import build_nonuniform_mesh, build_uniform_mesh
from mrpc_sim_legacy.reduced_order_1d.model1d import RPC1DVariableMesh
from mrpc_sim_legacy.operating_points import case_definitions, case_end_time, default_snapshot_times
from mrpc_sim.shared.physics import EPS0


@dataclass
class RunResult:
    case: str
    label: str
    layout: str
    model: RPC1DVariableMesh
    V: np.ndarray
    history: pd.DataFrame
    snapshots: dict[float, np.ndarray]
    end_time_s: float


def choose_dt(t: float, rho_ohm_m: float, epsr_glass: float) -> float:
    """Historical hand-tuned timestep policy for the 1D reference model."""

    tau = rho_ohm_m * EPS0 * epsr_glass
    if tau < 0.05:
        if t < 0.05:
            return 0.002
        if t < 0.2:
            return 0.005
        if t < 1.0:
            return 0.02
        if t < 5.0:
            return 0.05
        if t < 20.0:
            return 0.2
        if t < 100.0:
            return 1.0
        return 5.0

    if t < 0.1:
        return 0.005
    if t < 1.0:
        return 0.02
    if t < 5.0:
        return 0.05
    if t < 20.0:
        return 0.2
    if t < 100.0:
        return 0.5
    if t < 300.0:
        return 2.0
    if t < 1000.0:
        return 25.0
    if t < 3000.0:
        return 100.0
    return 250.0


def _build_model(cfg: dict, case: str, layout: str, mesh_kind: str = "nonuniform"):
    label, rho_ohm_cm, flux_hz_cm2 = case_definitions(cfg)[case]
    rho_ohm_m = rho_ohm_cm / 100.0
    geometry = cfg["geometry"]
    domain_mm = float(geometry["domain_mm"])
    center_mm = domain_mm / 2.0
    if layout == "aligned":
        spacer_centers = [center_mm + float(geometry["aligned_offset_mm"])]
    else:
        spacer_centers = [center_mm + float(v) for v in geometry["stagger_offsets_mm"]]

    if mesh_kind == "uniform":
        x_edges, _, _ = build_uniform_mesh(
            domain_mm,
            float(cfg["mesh"]["fine_dx_mm"]),
        )
    else:
        x_edges, _, _ = build_nonuniform_mesh(
            domain_mm,
            np.unique(spacer_centers),
            cfg["mesh"],
            float(geometry["spacer_width_mm"]),
        )

    return label, RPC1DVariableMesh(
        x_edges,
        layout,
        rho_ohm_m,
        flux_hz_cm2,
        cfg,
    )


def run_case(
    cfg: dict,
    case: str,
    layout: str,
    end_time_s: float | None = None,
    mesh_kind: str = "nonuniform",
    checkpoints=None,
    progress=None,
) -> RunResult:
    """Run one case with the retained reduced-order 1D reference model."""

    if progress is not None:
        progress(0.0)
    label, model = _build_model(cfg, case, layout, mesh_kind)
    if end_time_s is None:
        end_time_s = case_end_time(cfg, case)
    checkpoints = sorted(
        set(
            [0.0, float(end_time_s)]
            + list(
                default_snapshot_times(end_time_s)
                if checkpoints is None
                else checkpoints
            )
        )
    )
    V = model.initial_state()
    rows: list[dict[str, float]] = []
    snapshots = {0.0: V.copy()}
    t = 0.0
    next_checkpoint = 1

    def record(time_s: float) -> None:
        E = np.abs(model.all_gap_fields(V)) / 1e5
        active = ~model.spacer_mask
        _, current_density = model.source_vector(V)
        rows.append(
            {
                "time_s": float(time_s),
                "mean_active_E_kVcm": float(np.mean(E[active])),
                "median_active_E_kVcm": float(np.median(E[active])),
                "std_active_E_kVcm": float(np.std(E[active])),
                "min_active_E_kVcm": float(np.min(E[active])),
                "max_active_E_kVcm": float(np.max(E[active])),
                "mean_abs_j_nAcm2": float(
                    np.mean(np.abs(current_density[active])) / 1e-9
                ),
            }
        )

    record(0.0)
    while t < end_time_s - 1e-12:
        target = (
            checkpoints[next_checkpoint]
            if next_checkpoint < len(checkpoints)
            else end_time_s
        )
        dt = min(choose_dt(t, model.rho, model.epsr_glass), target - t)
        V = model.implicit_step(V, dt)
        t += dt
        record(t)
        if progress is not None:
            progress(t / end_time_s if end_time_s else 1.0)
        if (
            next_checkpoint < len(checkpoints)
            and t >= checkpoints[next_checkpoint] - 1e-12
        ):
            snapshots[checkpoints[next_checkpoint]] = V.copy()
            next_checkpoint += 1

    return RunResult(
        case=case,
        label=label,
        layout=layout,
        model=model,
        V=V,
        history=pd.DataFrame(rows),
        snapshots=snapshots,
        end_time_s=float(end_time_s),
    )


def run_four_corners(cfg: dict, mesh_kind: str = "nonuniform", progress=None):
    """Run the historical four-case x two-layout 1D reference matrix."""

    output = {}
    total_runs = len(case_definitions(cfg)) * 2
    completed = 0
    for case in case_definitions(cfg):
        output[case] = {}
        for layout in ("staggered", "aligned"):
            label = f"{case}/{layout}"

            def report(fraction, base=completed, current_label=label):
                if progress is not None:
                    progress((base + fraction) / total_runs, current_label)

            output[case][layout] = run_case(
                cfg,
                case,
                layout,
                mesh_kind=mesh_kind,
                progress=report,
            )
            completed += 1
    return output
