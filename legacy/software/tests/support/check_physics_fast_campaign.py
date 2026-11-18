#!/usr/bin/env python3
from __future__ import annotations

"""Validate the raw canonical TEST PHYSICS FAST campaign without rerunning physics."""

import argparse
from pathlib import Path
import sys

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_analysis.shared.derived_point import derive_region_outputs
from mrpc_analysis.shared.store import load_stored_region


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def scalar(point, name: str) -> float:
    values = np.asarray(point.diagnostics[name], dtype=float)
    require(values.size == 1, f"diagnostic {name!r} is not scalar")
    return float(values.reshape(-1)[0])


def validate(root: Path) -> None:
    derive_region_outputs(root)
    region = load_stored_region(root, require_complete=True)
    require(len(region.points) == 1, "PHYSICAL FAST must contain exactly one point")
    point = region.points[0]
    require(point.point_id == "p0001", "unexpected PHYSICAL FAST point id")

    point_manifest = point.manifest["point"]
    execution = point.manifest["execution"]
    cfg = point_manifest["cfg"]

    require(float(execution["end_time_s"]) == 300.0, "FAST endpoint is not 300 s")
    require(float(point_manifest["rate_hz_cm2"]) == 10000.0, "wrong incident flux")
    require(int(cfg["geometry"]["n_gaps"]) == 1, "FAST case must have one gap")
    require(float(cfg["geometry"]["gap_mm"]) == 1.0, "wrong gas-gap width")
    require(float(cfg["geometry"]["glass_thickness_mm"]) == 2.0, "wrong glass thickness")
    require(
        cfg["rate_loading"]["deposited_charge_model"] == "normalized_logistic",
        "unexpected deposited-charge model",
    )

    times = np.asarray(point.diagnostics["time_s"], dtype=float)
    changes = np.asarray(
        point.diagnostics["max_gap_field_change_fraction"], dtype=float
    )
    require(len(times) > 1, "no accepted temporal steps were recorded")
    require(np.isclose(times[-1], 300.0), "simulation did not reach 300 s")
    require(np.isfinite(times).all(), "non-finite time diagnostics")
    require(np.isfinite(changes).all(), "non-finite field-change diagnostics")

    for name, values in point.final_state.items():
        array = np.asarray(values)
        if np.issubdtype(array.dtype, np.number):
            require(np.isfinite(array).all(), f"non-finite final-state data: {name}")

    limits = {
        "final_stationary_residual_inf_A": 1e-12,
        "final_stationary_residual_rel_gap_current": 1e-8,
        "final_electrode_balance_rel": 1e-8,
        "final_gap_current_spread_rel": 1e-8,
    }
    for name, upper_limit in limits.items():
        value = abs(scalar(point, name))
        require(value <= upper_limit, f"{name}={value:g} exceeds {upper_limit:g}")

    final_change = abs(float(changes[-1]))
    require(
        final_change <= 1e-6,
        f"last field-change fraction={final_change:g} exceeds 1e-6",
    )

    net_deposition_A = abs(scalar(point, "final_net_deposition_current_A"))
    require(
        net_deposition_A <= 1e-18,
        f"net deposition current={net_deposition_A:g} A exceeds conservation tolerance",
    )

    print("PHYSICAL FAST canonical-campaign validation passed")
    print(f"  endpoint: {times[-1]:g} s")
    print(f"  accepted steps: {len(times) - 1}")
    print(f"  incident flux: {float(point_manifest['rate_hz_cm2']):g} Hz/cm^2")
    print(f"  last field-change fraction: {final_change:.6g}")
    print(
        "  relative stationary residual: "
        f"{scalar(point, 'final_stationary_residual_rel_gap_current'):.6g}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a canonical TEST PHYSICS FAST raw campaign."
    )
    parser.add_argument("campaign_root", type=Path)
    args = parser.parse_args()
    validate(args.campaign_root.resolve())


if __name__ == "__main__":
    main()
