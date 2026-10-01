#!/usr/bin/env python3
from __future__ import annotations

"""Validate a freshly generated TEST PHYSICS FAST result tree for CI."""

import argparse
import json
from pathlib import Path

import matplotlib.image as mpimg
import numpy as np
import pandas as pd

from mrpc_sim.rate_loading import deposited_charge_per_event_C
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model


EXPECTED_FIGURES = {
    "p0001_representative_gap_field.png",
    "p0001_full_stack_field.png",
    "p0001_spacer_region_full_stack_equal_aspect.png",
    "p0001_glass_current_full_stack.png",
    "p0001_glass_current_spacer_zoom.png",
    "p0001_field_profiles_by_gap.png",
    "p0001_time_diagnostics.png",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def load_json(path: Path) -> dict:
    require(path.is_file(), f"missing required JSON: {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def check_numeric_files(root: Path) -> None:
    csv_paths = sorted((root / "data").rglob("*.csv"))
    npz_paths = sorted((root / "data").rglob("*.npz"))
    require(csv_paths, "no CSV outputs were generated")
    require(npz_paths, "no NPZ outputs were generated")
    for path in csv_paths:
        frame = pd.read_csv(path)
        numeric = frame.select_dtypes(include=[np.number]).to_numpy()
        require(np.isfinite(numeric).all(), f"non-finite numeric CSV data: {path}")
    for path in npz_paths:
        with np.load(path, allow_pickle=False) as archive:
            for name in archive.files:
                values = np.asarray(archive[name])
                if np.issubdtype(values.dtype, np.number):
                    require(
                        np.isfinite(values).all(),
                        f"non-finite NPZ data: {path}:{name}",
                    )


def check_figures(root: Path) -> None:
    figure_root = root / "figures" / "points"
    actual = {path.name for path in figure_root.glob("*.png")}
    require(
        EXPECTED_FIGURES <= actual,
        f"missing figures: {sorted(EXPECTED_FIGURES - actual)}",
    )
    for name in EXPECTED_FIGURES:
        image = np.asarray(mpimg.imread(figure_root / name))
        require(image.size > 0, f"empty figure: {name}")
        require(np.isfinite(image).all(), f"non-finite pixels in figure: {name}")


def validate(root: Path) -> None:
    point = root / "data" / "points" / "p0001"
    spec = load_json(point / "point_spec.json")
    summary = load_json(point / "point_summary.json")
    cfg = load_json(point / "resolved_config.json")
    parameters = spec["parameters"]

    require(spec["scan"] == "test_physics_fast", "wrong scan label")
    require(float(spec["end_time_s"]) == 300.0, "FAST endpoint is not 300 s")
    require(float(parameters["rate_Hz_cm2"]) == 10000.0, "wrong incident flux")
    require(cfg["geometry"]["n_gaps"] == 1, "FAST case must have one gap")
    require(float(cfg["geometry"]["gap_mm"]) == 1.0, "wrong gas-gap width")
    require(
        float(cfg["geometry"]["glass_thickness_mm"]) == 2.0,
        "wrong glass thickness",
    )
    require(
        cfg["rate_loading"]["deposited_charge_model"]
        == "normalized_logistic",
        "unexpected deposited-charge model",
    )

    history = pd.read_csv(point / "time_history_2d.csv")
    require(len(history) > 1, "no accepted temporal steps were recorded")
    require(
        np.isclose(float(history.iloc[-1]["time_s"]), 300.0),
        "simulation did not reach 300 s",
    )
    require(
        np.allclose(history["incident_flux_Hz_cm2"], 10000.0),
        "recorded incident flux changed or is incorrect",
    )

    model = build_operating_point_model(
        cfg,
        float(parameters["rho_ohm_cm"]),
        float(parameters["rate_Hz_cm2"]),
        str(parameters["layout"]),
        str(parameters["spacer_shape"]),
    )
    with np.load(point / "equilibrium_2d.npz", allow_pickle=False) as archive:
        voltage = np.asarray(archive["V"], dtype=float).reshape(-1)
        require(
            np.isclose(float(archive["end_time_s"]), 300.0),
            "equilibrium archive endpoint is not 300 s",
        )
        for field_name in ("Ex_elem_V_m", "Ez_elem_V_m", "E_elem_V_m"):
            require(
                np.isfinite(archive[field_name]).all(),
                f"non-finite equilibrium field: {field_name}",
            )

    effective_field = np.abs(model.gap_effective_fields(voltage))
    active = ~model.blocked_columns
    q_dep = deposited_charge_per_event_C(
        effective_field / model.E0,
        cfg,
    )
    _, source_j = model.source_vector(voltage)
    expected_j = model.flux_Hz_cm2 * q_dep
    require(
        np.allclose(
            np.abs(source_j[active]),
            expected_j[active],
            rtol=5e-14,
            atol=1e-30,
        ),
        "active-column loading does not satisfy j = flux*q_dep",
    )
    require(
        np.all(source_j[model.blocked_columns] == 0.0),
        "spacer-blocked columns have a nonzero loading source",
    )

    mean_q_pC = float(np.mean(q_dep[active]) * 1e12)
    mean_j_nAcm2 = float(np.mean(np.abs(source_j[active])) / 1e-9)
    require(
        np.isclose(history.iloc[-1]["mean_q_dep_pC"], mean_q_pC, rtol=1e-13),
        "recorded mean q_dep disagrees with the equilibrium state",
    )
    require(
        np.isclose(
            history.iloc[-1]["mean_abs_j_nAcm2"],
            mean_j_nAcm2,
            rtol=1e-13,
        ),
        "recorded mean current disagrees with flux*q_dep",
    )

    limits = {
        "last_step_change_fraction": 1e-6,
        "max_dc_residual_A": 1e-12,
        "max_dc_residual_rel_gap_current": 1e-8,
        "electrode_balance_rel": 1e-8,
        "gap_current_spread_rel": 1e-8,
    }
    for name, upper_limit in limits.items():
        value = abs(float(summary[name]))
        require(value <= upper_limit, f"{name}={value:g} exceeds {upper_limit:g}")

    check_numeric_files(root)
    check_figures(root)
    print("PHYSICAL FAST validation passed")
    print(f"  endpoint: {history.iloc[-1]['time_s']:g} s")
    print(f"  accepted steps: {len(history) - 1}")
    print(f"  incident flux: {model.flux_Hz_cm2:g} Hz/cm^2")
    print(f"  mean q_dep: {mean_q_pC:.12g} pC/event")
    print(f"  mean |j|: {mean_j_nAcm2:.12g} nA/cm^2")
    print(
        "  last field-change fraction: "
        f"{float(summary['last_step_change_fraction']):.6g}"
    )
    print(
        "  relative DC residual: "
        f"{float(summary['max_dc_residual_rel_gap_current']):.6g}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a generated TEST PHYSICS FAST scan for CI."
    )
    parser.add_argument("result_root", type=Path)
    args = parser.parse_args()
    validate(args.result_root.resolve())


if __name__ == "__main__":
    main()

