from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .model2d_nodal import RPC2DNodalTemporal
from .rate_loading import deposited_charge_per_event_C
from .rpc_environment import build_rpc_world_environment
from .rpc_world import build_rpc_world_mesh, build_rpc_world_setup
from .runner import (
    case_definitions,
    case_end_time,
    default_snapshot_times,
)


@dataclass
class RunResult2DNodal:
    case: str
    label: str
    layout: str
    spacer_shape: str
    model: RPC2DNodalTemporal
    V: np.ndarray
    history: pd.DataFrame
    snapshots: dict[float, np.ndarray]
    end_time_s: float


def build_model(
    cfg: dict,
    case: str,
    layout: str,
    shape: str,
):
    label, rho_ohm_cm, flux_hz_cm2 = case_definitions(cfg)[case]
    return label, build_operating_point_model(
        cfg,
        rho_ohm_cm,
        flux_hz_cm2,
        layout,
        shape,
    )


def build_operating_point_model(
    cfg: dict,
    rho_ohm_cm: float,
    rate_hz_cm2: float,
    layout: str,
    shape: str,
):
    """Build the canonical model for an arbitrary physical operating point.

    The current RPC configuration is first converted into an RPC object inside
    WORLD. The detector-local historical mesh is then embedded in that WORLD;
    optional exterior WORLD margins are meshed too. Environmental metadata is
    spatialized onto the WORLD fill and material regions before the EQS model is
    constructed. Step-1 deposition remains confined to the detector surfaces
    while the passive EQS matrices span the complete WORLD.
    """

    rho_ohm_m = float(rho_ohm_cm) / 100.0
    setup = build_rpc_world_setup(
        cfg,
        layout,
        shape,
        rho_ohm_m,
    )
    environment = build_rpc_world_environment(
        setup.world,
        setup.materials,
        cfg,
    )
    world = replace(setup.world, environment=environment)
    x_nodes, z_nodes = build_rpc_world_mesh(
        cfg,
        setup,
        layout,
        shape,
    )
    return RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        layout,
        shape,
        rho_ohm_m,
        float(rate_hz_cm2),
        cfg,
        world=world,
        materials=setup.materials,
    )


def _control(cfg: dict):
    t = cfg["temporal2d"].get(
        "adaptive_time",
        {},
    )
    return {
        "dt_min": float(
            t.get("dt_min_s", 0.002)
        ),
        "dt_initial": float(
            t.get("dt_initial_s", 0.002)
        ),
        "dt_max": float(
            t.get("dt_max_s", 500.0)
        ),
        "grow": float(
            t.get("growth_factor", 2.0)
        ),
        "shrink": float(
            t.get("shrink_factor", 0.5)
        ),
        "accept": float(
            t.get(
                "max_gap_field_change_fraction",
                0.01,
            )
        ),
        "grow_below": float(
            t.get(
                "grow_below_fraction",
                0.001,
            )
        ),
    }


def run_case(
    cfg: dict,
    case: str,
    layout: str,
    shape: str,
    end_time_s: float | None = None,
    checkpoints=None,
    progress=None,
):
    """Run one full-WORLD temporal 2D case."""

    label, rho_ohm_cm, rate_hz_cm2 = case_definitions(cfg)[case]
    if end_time_s is None:
        end_time_s = case_end_time(
            cfg,
            case,
        )

    return run_operating_point(
        cfg,
        point_id=case,
        label=label,
        rho_ohm_cm=rho_ohm_cm,
        rate_hz_cm2=rate_hz_cm2,
        layout=layout,
        shape=shape,
        end_time_s=end_time_s,
        checkpoints=checkpoints,
        progress=progress,
    )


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
    """Run one arbitrary point in the configurable 2D phase space."""
    model = build_operating_point_model(
        cfg,
        rho_ohm_cm,
        rate_hz_cm2,
        layout,
        shape,
    )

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

    ctl = _control(cfg)
    dt = ctl["dt_initial"]
    V = model.initial_state()
    previous_E = np.abs(
        model.gap_effective_fields(V)
    )
    snapshots = {0.0: V.copy()}
    rows = []
    t = 0.0
    next_checkpoint = 1

    def record(
        time_s,
        accepted_dt_s=0.0,
        change_fraction=0.0,
    ):
        E_abs_V_m = np.abs(
            model.gap_effective_fields(V)
        )
        E = E_abs_V_m / 1e5
        active = ~model.blocked_columns
        q_dep = deposited_charge_per_event_C(
            E_abs_V_m / model.E0,
            model.cfg,
        )
        _, j = model.source_vector(V)
        local_flux = model.local_flux_Hz_cm2
        source_widths = model.deposition_wx
        weighted_mean_flux = float(
            np.sum(local_flux * source_widths) / np.sum(source_widths)
        )
        rows.append(
            {
                "time_s": float(time_s),
                "mean_effective_gap_E_kVcm": float(
                    np.mean(E[active])
                ),
                "median_effective_gap_E_kVcm": float(
                    np.median(E[active])
                ),
                "std_effective_gap_E_kVcm": float(
                    np.std(E[active])
                ),
                "min_effective_gap_E_kVcm": float(
                    np.min(E[active])
                ),
                "max_effective_gap_E_kVcm": float(
                    np.max(E[active])
                ),
                "incident_flux_Hz_cm2": float(
                    model.flux_Hz_cm2
                ),
                "irradiation_profile": model.irradiation_profile_name,
                "irradiation_normalization": model.irradiation_normalization,
                "incident_flux_weighted_mean_Hz_cm2": weighted_mean_flux,
                "incident_flux_peak_Hz_cm2": float(np.max(local_flux)),
                "mean_q_dep_pC": float(
                    np.mean(q_dep[active]) * 1e12
                ),
                "mean_abs_j_nAcm2": float(
                    np.mean(
                        np.abs(j[active])
                    )
                    / 1e-9
                ),
                "accepted_dt_s": float(
                    accepted_dt_s
                ),
                "max_gap_field_change_fraction": float(
                    change_fraction
                ),
            }
        )

    record(0.0)
    if progress is not None:
        progress(0.0)

    while t < end_time_s - 1e-12:
        target = (
            checkpoints[next_checkpoint]
            if next_checkpoint < len(checkpoints)
            else end_time_s
        )
        dt_try = min(
            dt,
            target - t,
            end_time_s - t,
        )

        if dt_try <= 0.0:
            snapshots[target] = V.copy()
            next_checkpoint += 1
            continue

        while True:
            try:
                candidate = model.implicit_step(
                    V,
                    dt_try,
                )
            except RuntimeError:
                if (
                    dt_try
                    <= ctl["dt_min"]
                    * (1.0 + 1e-12)
                ):
                    raise
                dt_try = max(
                    ctl["dt_min"],
                    dt_try * ctl["shrink"],
                )
                continue

            new_E = np.abs(
                model.gap_effective_fields(
                    candidate
                )
            )
            change = float(
                np.max(
                    np.abs(
                        new_E
                        - previous_E
                    )
                )
                / model.E0
            )

            if (
                change <= ctl["accept"]
                or dt_try
                <= ctl["dt_min"]
                * (1.0 + 1e-12)
            ):
                break

            dt_try = max(
                ctl["dt_min"],
                dt_try * ctl["shrink"],
            )

        V = candidate
        previous_E = new_E
        t += dt_try
        record(
            t,
            dt_try,
            change,
        )

        if change < ctl["grow_below"]:
            dt = min(
                ctl["dt_max"],
                dt_try * ctl["grow"],
            )
        else:
            dt = dt_try

        if progress is not None:
            progress(
                t / end_time_s
                if end_time_s
                else 1.0
            )

        if (
            next_checkpoint < len(checkpoints)
            and t
            >= checkpoints[next_checkpoint]
            - 1e-12
        ):
            snapshots[
                checkpoints[next_checkpoint]
            ] = V.copy()
            next_checkpoint += 1

    return RunResult2DNodal(
        case=point_id,
        label=label,
        layout=layout,
        spacer_shape=shape,
        model=model,
        V=V,
        history=pd.DataFrame(rows),
        snapshots=snapshots,
        end_time_s=float(end_time_s),
    )


def run_all(
    cfg: dict,
    shapes=("disk", "fishing_line"),
    cases=None,
    layouts=("aligned", "staggered"),
    progress=None,
):
    """Run the complete shape/case/layout matrix."""

    if cases is None:
        cases = tuple(case_definitions(cfg))

    total = (
        len(tuple(shapes))
        * len(tuple(cases))
        * len(tuple(layouts))
    )
    done = 0
    output = {}

    for shape in shapes:
        output[shape] = {}
        for case in cases:
            output[shape][case] = {}
            for layout in layouts:
                tag = (
                    f"{shape}/{case}/{layout}"
                )

                def report(
                    fraction,
                    base=done,
                    label=tag,
                ):
                    if progress is not None:
                        progress(
                            (base + fraction)
                            / total,
                            label,
                        )

                output[shape][case][
                    layout
                ] = run_case(
                    cfg,
                    case,
                    layout,
                    shape,
                    progress=report,
                )
                done += 1

    return output
