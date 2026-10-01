#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd

from mrpc_sim.config import load_config
from mrpc_sim.runner2d_nodal_adaptive import run_case


DEFAULT_CHECKPOINTS_S = [
    50_000.0,
    100_000.0,
    200_000.0,
    300_000.0,
    500_000.0,
    750_000.0,
    1_000_000.0,
]


def state_metrics(model, V):
    effective = np.abs(model.gap_effective_fields(V)) / 1e5
    active = ~model.blocked_columns
    _, jmap = model.source_vector(V)

    Ex, Ez, _ = model.field_elements(V)
    passive_j = model.sigma_elem * np.hypot(Ex, Ez)
    gas_j = passive_j[model.gas_elem]
    spacer_j = passive_j[model.spacer_elem]

    return {
        "effective_E_kVcm": effective,
        "active": active,
        "mean_E_kVcm": float(np.mean(effective[active])),
        "median_E_kVcm": float(np.median(effective[active])),
        "std_E_kVcm": float(np.std(effective[active])),
        "min_E_kVcm": float(np.min(effective[active])),
        "max_E_kVcm": float(np.max(effective[active])),
        "mean_abs_loading_j_nAcm2": float(
            np.mean(np.abs(jmap[active])) / 1e-9
        ),
        "mean_passive_gas_j_A_m2": float(np.mean(gas_j)) if gas_j.size else 0.0,
        "max_passive_gas_j_A_m2": float(np.max(gas_j)) if gas_j.size else 0.0,
        "mean_passive_spacer_j_A_m2": (
            float(np.mean(spacer_j)) if spacer_j.size else 0.0
        ),
        "max_passive_spacer_j_A_m2": (
            float(np.max(spacer_j)) if spacer_j.size else 0.0
        ),
    }


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Long-time zero-versus-finite leakage comparison for the "
            "high-R cosmic staggered disk case."
        )
    )
    parser.add_argument("--config", default="configs/default.json")
    parser.add_argument("--end-time-s", type=float, default=1_000_000.0)
    parser.add_argument(
        "--dt-max-s",
        type=float,
        default=None,
        help="Optional adaptive dt cap override; acceptance threshold is unchanged.",
    )
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    checkpoints = [
        t for t in DEFAULT_CHECKPOINTS_S if t <= args.end_time_s
    ]
    if args.end_time_s not in checkpoints:
        checkpoints.append(float(args.end_time_s))
    checkpoints = sorted(set(checkpoints))

    cfg_finite = load_config(args.config)
    if args.dt_max_s is not None:
        cfg_finite["temporal2d"].setdefault("adaptive_time", {})[
            "dt_max_s"
        ] = float(args.dt_max_s)
    cfg_zero = deepcopy(cfg_finite)
    cfg_zero["electrical"]["sigma_gas_S_m"] = 0.0
    cfg_zero["electrical"]["sigma_spacer_S_m"] = 0.0

    kwargs = dict(
        case="highR_cos",
        layout="staggered",
        shape="disk",
        end_time_s=float(args.end_time_s),
        checkpoints=checkpoints,
    )

    print("Running zero-leakage long-time baseline", flush=True)
    zero = run_case(cfg_zero, **kwargs)
    print("Running finite-leakage long-time model", flush=True)
    finite = run_case(cfg_finite, **kwargs)

    rows = []
    for time_s in checkpoints:
        V0 = zero.snapshots[float(time_s)]
        V1 = finite.snapshots[float(time_s)]
        m0 = state_metrics(zero.model, V0)
        m1 = state_metrics(finite.model, V1)

        if not np.array_equal(m0["active"], m1["active"]):
            raise RuntimeError("Active masks differ between matched runs")

        active = m0["active"]
        delta_map = m1["effective_E_kVcm"] - m0["effective_E_kVcm"]
        delta = delta_map[active]
        active_indices = np.argwhere(active)
        max_flat = int(np.argmax(np.abs(delta)))
        gap_index, x_index = active_indices[max_flat]

        rows.append(
            {
                "time_s": float(time_s),
                "time_days": float(time_s / 86400.0),
                "zero_mean_E_kVcm": m0["mean_E_kVcm"],
                "finite_mean_E_kVcm": m1["mean_E_kVcm"],
                "delta_mean_E_kVcm": m1["mean_E_kVcm"] - m0["mean_E_kVcm"],
                "relative_mean_E_change_percent": 100.0
                * (m1["mean_E_kVcm"] / m0["mean_E_kVcm"] - 1.0),
                "zero_median_E_kVcm": m0["median_E_kVcm"],
                "finite_median_E_kVcm": m1["median_E_kVcm"],
                "delta_median_E_kVcm": (
                    m1["median_E_kVcm"] - m0["median_E_kVcm"]
                ),
                "profile_rms_delta_E_kVcm": float(
                    np.sqrt(np.mean(delta**2))
                ),
                "profile_max_abs_delta_E_kVcm": float(
                    np.max(np.abs(delta))
                ),
                "max_delta_gap_index": int(gap_index),
                "max_delta_x_mm": float(finite.model.x[x_index] * 1e3),
                "max_delta_signed_E_kVcm": float(
                    delta_map[gap_index, x_index]
                ),
                "zero_mean_abs_loading_j_nAcm2": m0[
                    "mean_abs_loading_j_nAcm2"
                ],
                "finite_mean_abs_loading_j_nAcm2": m1[
                    "mean_abs_loading_j_nAcm2"
                ],
                "finite_mean_passive_gas_j_A_m2": m1[
                    "mean_passive_gas_j_A_m2"
                ],
                "finite_max_passive_gas_j_A_m2": m1[
                    "max_passive_gas_j_A_m2"
                ],
                "finite_mean_passive_spacer_j_A_m2": m1[
                    "mean_passive_spacer_j_A_m2"
                ],
                "finite_max_passive_spacer_j_A_m2": m1[
                    "max_passive_spacer_j_A_m2"
                ],
            }
        )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(out, index=False)
    print(frame.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
