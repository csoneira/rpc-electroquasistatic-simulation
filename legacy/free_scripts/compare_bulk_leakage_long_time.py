#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd

from mrpc_analysis.general.comparisons import compare_gap_fields
from mrpc_analysis.general.metrics import field_state_metrics, passive_current_metrics
from mrpc_sim.config import load_config
from mrpc_sim.step_2_eqs_evolution.simulation import run_case


DEFAULT_CHECKPOINTS_S = [
    50_000.0,
    100_000.0,
    200_000.0,
    300_000.0,
    500_000.0,
    750_000.0,
    1_000_000.0,
]


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Long-time zero-versus-finite leakage comparison for the "
            "high-R cosmic staggered disk case."
        )
    )
    parser.add_argument("--config", default="configs/global/defaults/default.json")
    parser.add_argument("--end-time-s", type=float, default=1_000_000.0)
    parser.add_argument(
        "--dt-max-s",
        type=float,
        default=None,
        help="Optional adaptive dt cap override; acceptance threshold is unchanged.",
    )
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    checkpoints = [t for t in DEFAULT_CHECKPOINTS_S if t <= args.end_time_s]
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
        spacer_shape="disk",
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
        m0 = field_state_metrics(zero.model, V0)
        m1 = field_state_metrics(finite.model, V1)
        passive = passive_current_metrics(finite.model, V1)
        comparison = compare_gap_fields(zero.model, V0, finite.model, V1)

        delta_map = comparison.delta_E_kVcm
        active_indices = np.argwhere(comparison.active_mask)
        active_delta = delta_map[comparison.active_mask]
        max_flat = int(np.argmax(np.abs(active_delta)))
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
                "delta_median_E_kVcm": m1["median_E_kVcm"] - m0["median_E_kVcm"],
                "profile_rms_delta_E_kVcm": comparison.rms_delta_E_kVcm,
                "profile_max_abs_delta_E_kVcm": comparison.max_abs_delta_E_kVcm,
                "max_delta_gap_index": int(gap_index),
                "max_delta_x_mm": float(finite.model.x[x_index] * 1e3),
                "max_delta_signed_E_kVcm": float(delta_map[gap_index, x_index]),
                "zero_mean_abs_loading_j_nAcm2": m0["mean_abs_loading_j_nAcm2"],
                "finite_mean_abs_loading_j_nAcm2": m1["mean_abs_loading_j_nAcm2"],
                **passive,
            }
        )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(out, index=False)
    print(frame.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
