#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd

from mrpc_sim.config import load_config
from mrpc_sim.runner2d_nodal_adaptive import run_case


def final_metrics(result):
    model = result.model
    V = result.V

    effective = np.abs(model.gap_effective_fields(V)) / 1e5
    active = ~model.blocked_columns
    _, jmap = model.source_vector(V)

    Ex, Ez, _ = model.field_elements(V)
    passive_j = model.sigma_elem * np.hypot(Ex, Ez)

    gas_j = passive_j[model.gas_elem]
    spacer_j = passive_j[model.spacer_elem]

    return {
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
        "effective_E_kVcm": effective,
        "active": active,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Compare canonical 2D finite gas/spacer leakage against zero leakage."
    )
    parser.add_argument("--config", default="configs/default.json")
    parser.add_argument(
        "--case",
        required=True,
        choices=("lowR_cos", "lowR_hi", "highR_cos", "highR_hi"),
    )
    parser.add_argument(
        "--layout",
        required=True,
        choices=("aligned", "staggered"),
    )
    parser.add_argument(
        "--shape",
        required=True,
        choices=("disk", "fishing_line"),
    )
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    cfg_finite = load_config(args.config)
    cfg_zero = deepcopy(cfg_finite)
    cfg_zero["electrical"]["sigma_gas_S_m"] = 0.0
    cfg_zero["electrical"]["sigma_spacer_S_m"] = 0.0

    print(
        f"Running zero-leakage baseline: {args.case} {args.layout} {args.shape}",
        flush=True,
    )
    zero = run_case(
        cfg_zero,
        args.case,
        args.layout,
        args.shape,
    )
    print(
        f"Running finite-leakage model: {args.case} {args.layout} {args.shape}",
        flush=True,
    )
    finite = run_case(
        cfg_finite,
        args.case,
        args.layout,
        args.shape,
    )

    m0 = final_metrics(zero)
    m1 = final_metrics(finite)
    if not np.array_equal(m0["active"], m1["active"]):
        raise RuntimeError("Active masks differ between matched runs")

    dE = (
        m1["effective_E_kVcm"] - m0["effective_E_kVcm"]
    )[m0["active"]]

    finite_sigma_gas = float(
        cfg_finite["electrical"]["sigma_gas_S_m"]
    )
    finite_sigma_spacer = float(
        cfg_finite["electrical"]["sigma_spacer_S_m"]
    )

    row = {
        "case": args.case,
        "layout": args.layout,
        "shape": args.shape,
        "end_time_s": float(finite.end_time_s),
        "sigma_gas_S_m": finite_sigma_gas,
        "sigma_spacer_S_m": finite_sigma_spacer,
        "zero_mean_E_kVcm": m0["mean_E_kVcm"],
        "finite_mean_E_kVcm": m1["mean_E_kVcm"],
        "delta_mean_E_kVcm": m1["mean_E_kVcm"] - m0["mean_E_kVcm"],
        "relative_mean_E_change_percent": 100.0
        * (m1["mean_E_kVcm"] / m0["mean_E_kVcm"] - 1.0),
        "zero_median_E_kVcm": m0["median_E_kVcm"],
        "finite_median_E_kVcm": m1["median_E_kVcm"],
        "delta_median_E_kVcm": m1["median_E_kVcm"] - m0["median_E_kVcm"],
        "relative_median_E_change_percent": 100.0
        * (m1["median_E_kVcm"] / m0["median_E_kVcm"] - 1.0),
        "zero_min_E_kVcm": m0["min_E_kVcm"],
        "finite_min_E_kVcm": m1["min_E_kVcm"],
        "zero_max_E_kVcm": m0["max_E_kVcm"],
        "finite_max_E_kVcm": m1["max_E_kVcm"],
        "profile_rms_delta_E_kVcm": float(np.sqrt(np.mean(dE**2))),
        "profile_max_abs_delta_E_kVcm": float(np.max(np.abs(dE))),
        "zero_mean_abs_loading_j_nAcm2": m0["mean_abs_loading_j_nAcm2"],
        "finite_mean_abs_loading_j_nAcm2": m1["mean_abs_loading_j_nAcm2"],
        "finite_mean_passive_gas_j_A_m2": m1["mean_passive_gas_j_A_m2"],
        "finite_max_passive_gas_j_A_m2": m1["max_passive_gas_j_A_m2"],
        "finite_mean_passive_spacer_j_A_m2": m1[
            "mean_passive_spacer_j_A_m2"
        ],
        "finite_max_passive_spacer_j_A_m2": m1[
            "max_passive_spacer_j_A_m2"
        ],
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([row]).to_csv(out, index=False)

    print(pd.DataFrame([row]).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
