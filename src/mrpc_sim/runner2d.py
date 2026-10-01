from __future__ import annotations

"""Legacy runner for :mod:`mrpc_sim.transient2d`.

No Make target or current command-line workflow imports this runner.  It is
kept for regression and provenance; the validated temporal pipeline uses
``runner2d_nodal_adaptive.run_case``.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .runner import (
    case_definitions,
    case_end_time,
    case_rate_hz_cm2,
    default_snapshot_times,
)
from .transient2d import RPC2DTransient


@dataclass
class RunResult2D:
    case: str
    label: str
    layout: str
    spacer_shape: str
    model: RPC2DTransient
    V: np.ndarray
    history: pd.DataFrame
    snapshots: dict[float, np.ndarray]
    end_time_s: float


def _time_controller(cfg: dict) -> dict[str, float]:
    t = cfg["transient2d"]
    return {
        "dt_min": float(t.get("dt_min_s", 0.002)),
        "dt_initial": float(t.get("dt_initial_s", 0.005)),
        "dt_max": float(t.get("dt_max_s", 250.0)),
        "grow": float(t.get("dt_growth_factor", 1.5)),
        "shrink": float(t.get("dt_shrink_factor", 0.5)),
        "accept_change": float(
            t.get("max_field_change_fraction_per_step", 0.01)
        ),
        "grow_below": float(
            t.get("grow_below_field_change_fraction", 0.002)
        ),
    }


def run_case_2d(
    cfg: dict,
    case: str,
    layout: str,
    spacer_shape: str,
    end_time_s: float | None = None,
    checkpoints=None,
    progress=None,
):
    """Run one complete 2D transient case.

    Every time step solves the same full-stack x-z equation. Time-step size may
    change adaptively, but no spatial region or time regime switches to a
    different physical model.
    """

    label, rho_ohm_cm, _ = case_definitions(cfg)[case]
    model = RPC2DTransient(
        cfg=cfg,
        layout=layout,
        spacer_shape=spacer_shape,
        rho_ohm_m=float(rho_ohm_cm) / 100.0,
        flux_hz_cm2=case_rate_hz_cm2(cfg, case),
    )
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

    control = _time_controller(cfg)
    dt = control["dt_initial"]
    V = model.initial_state()
    _, _, previous_field = model.field_components(V)
    rows = []
    snapshots = {0.0: V.copy()}
    t = 0.0
    checkpoint_index = 1

    def record(
        time_s,
        step_info=None,
        field_change_fraction=0.0,
        accepted_dt=0.0,
    ):
        stats = model.active_field_statistics(V)
        j = model.avalanche_current_density_A_cm2(V)
        weights = model.cell_area[model.gas_mask]
        mean_j = float(
            np.average(np.abs(j[model.gas_mask]), weights=weights)
        )
        rows.append(
            {
                "time_s": float(time_s),
                **stats,
                "mean_abs_j_nAcm2": mean_j / 1e-9,
                "accepted_dt_s": float(accepted_dt),
                "max_field_change_fraction": float(
                    field_change_fraction
                ),
                "nonlinear_iterations": (
                    0 if step_info is None
                    else int(step_info["iterations"])
                ),
                "nonlinear_max_delta_V": (
                    0.0 if step_info is None
                    else float(step_info["max_delta_V"])
                ),
                "nonlinear_converged": (
                    True if step_info is None
                    else bool(step_info["converged"])
                ),
            }
        )

    record(0.0)
    if progress is not None:
        progress(0.0)

    while t < end_time_s - 1e-12:
        target = (
            checkpoints[checkpoint_index]
            if checkpoint_index < len(checkpoints)
            else end_time_s
        )
        dt_try = min(dt, target - t, end_time_s - t)

        if dt_try <= 0.0:
            snapshots[target] = V.copy()
            checkpoint_index += 1
            continue

        while True:
            candidate, info = model.implicit_step(V, dt_try)
            _, _, new_field = model.field_components(candidate)
            change = float(
                np.max(
                    np.abs(
                        new_field[model.gas_mask]
                        - previous_field[model.gas_mask]
                    )
                )
                / model.E0
            )
            if (
                change <= control["accept_change"]
                or dt_try
                <= control["dt_min"] * (1.0 + 1e-12)
            ):
                break
            dt_try = max(
                control["dt_min"],
                dt_try * control["shrink"],
            )

        V = candidate
        previous_field = new_field
        t += dt_try
        record(t, info, change, dt_try)

        if change < control["grow_below"]:
            dt = min(
                control["dt_max"],
                max(
                    control["dt_min"],
                    dt_try * control["grow"],
                ),
            )
        else:
            dt = max(control["dt_min"], dt_try)

        if progress is not None:
            progress(t / end_time_s if end_time_s else 1.0)

        if (
            checkpoint_index < len(checkpoints)
            and t >= checkpoints[checkpoint_index] - 1e-12
        ):
            snapshots[checkpoints[checkpoint_index]] = V.copy()
            checkpoint_index += 1

    return RunResult2D(
        case=case,
        label=label,
        layout=layout,
        spacer_shape=spacer_shape,
        model=model,
        V=V,
        history=pd.DataFrame(rows),
        snapshots=snapshots,
        end_time_s=float(end_time_s),
    )
