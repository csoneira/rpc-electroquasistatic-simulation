#!/usr/bin/env python3
from __future__ import annotations

"""Compare two completed disk-spacer variant points without rerunning physics."""

import argparse
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_analysis.general.store import StoredPointResult, load_stored_region


def _point_label(point: StoredPointResult) -> str:
    cfg = point.manifest["point"]["cfg"]
    geometry = cfg["geometry"]
    if bool(geometry.get("disk_core_enabled", False)):
        radius = float(geometry["disk_core_radius_mm"])
        sigma = float(cfg["electrical"]["disk_core_sigma_S_m"])
        return f"conductive core: r={radius:g} mm, sigma={sigma:g} S/m"
    profile = str(geometry.get("disk_profile", "flat"))
    if profile == "trapezoid":
        bottom = float(geometry["disk_bottom_width_mm"])
        top = float(geometry["disk_top_width_mm"])
        return f"trapezoid: {bottom:g} -> {top:g} mm"
    return "flat homogeneous disk"


def _nominal_field_V_m(point: StoredPointResult) -> float:
    cfg = point.manifest["point"]["cfg"]
    return float(cfg["electrical"]["voltage_per_gap_V"]) / (
        float(cfg["geometry"]["gap_mm"]) * 1e-3
    )


def _spacer_center_mm(point: StoredPointResult) -> float:
    cfg = point.manifest["point"]["cfg"]
    geometry = cfg["geometry"]
    return 0.5 * float(geometry["domain_mm"]) + float(
        geometry.get("aligned_offset_mm", 0.0)
    )


def _reduced_field_deviation_pct(point: StoredPointResult) -> np.ma.MaskedArray:
    magnitude = np.asarray(
        point.final_state["element_E_magnitude_V_m"], dtype=float
    )
    gas = np.asarray(point.final_state["gap_index_elem"], dtype=int) >= 0
    deviation = 100.0 * (magnitude / _nominal_field_V_m(point) - 1.0)
    return np.ma.masked_where(~gas | ~np.isfinite(deviation), deviation)


def _local_values(
    point: StoredPointResult,
    deviation: np.ma.MaskedArray,
    halfwidth_mm: float,
) -> np.ndarray:
    x_nodes_mm = np.asarray(point.final_state["x_nodes_m"], dtype=float) * 1e3
    x_elem_mm = 0.5 * (x_nodes_mm[:-1] + x_nodes_mm[1:])
    center_mm = _spacer_center_mm(point)
    x_mask = np.abs(x_elem_mm - center_mm) <= float(halfwidth_mm)
    local = deviation[:, x_mask]
    return np.asarray(local.compressed(), dtype=float)


def _metrics(point: StoredPointResult, values: np.ndarray) -> dict[str, object]:
    if values.size == 0:
        raise ValueError(f"local window contains no gas elements for {point.point_id}")
    return {
        "point_id": point.point_id,
        "label": _point_label(point),
        "min_deviation_pct": float(np.min(values)),
        "max_deviation_pct": float(np.max(values)),
        "mean_deviation_pct": float(np.mean(values)),
        "rms_deviation_pct": float(np.sqrt(np.mean(values**2))),
        "p95_abs_deviation_pct": float(np.percentile(np.abs(values), 95)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plot shared-scale local reduced-field maps for a two-point disk-spacer test."
    )
    parser.add_argument("campaign", type=Path)
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output directory; default: <campaign>/analysis/disk_spacer_variants",
    )
    parser.add_argument(
        "--halfwidth-mm",
        type=float,
        default=3.0,
        help="half-width of the plotted local x window around the spacer center",
    )
    args = parser.parse_args()

    region = load_stored_region(args.campaign, require_complete=True)
    if len(region.points) != 2:
        raise ValueError(
            f"disk spacer comparison expects exactly two completed points, got {len(region.points)}"
        )
    if args.halfwidth_mm <= 0.0:
        raise ValueError("--halfwidth-mm must be positive")

    output = args.out or (args.campaign / "analysis" / "disk_spacer_variants")
    output.mkdir(parents=True, exist_ok=True)

    deviations = [_reduced_field_deviation_pct(point) for point in region.points]
    local_values = [
        _local_values(point, deviation, args.halfwidth_mm)
        for point, deviation in zip(region.points, deviations)
    ]
    limit = max(float(np.max(np.abs(values))) for values in local_values)
    limit = max(limit, 1e-12)
    norm = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)

    figure, axes = plt.subplots(1, 2, figsize=(12.0, 4.8), sharex=True, sharey=True)
    mesh = None
    for axis, point, deviation in zip(axes, region.points, deviations):
        x_nodes_mm = np.asarray(point.final_state["x_nodes_m"], dtype=float) * 1e3
        z_nodes_mm = np.asarray(point.final_state["z_nodes_m"], dtype=float) * 1e3
        mesh = axis.pcolormesh(
            x_nodes_mm,
            z_nodes_mm,
            deviation,
            shading="flat",
            cmap="seismic",
            norm=norm,
        )
        center_mm = _spacer_center_mm(point)
        axis.set_xlim(center_mm - args.halfwidth_mm, center_mm + args.halfwidth_mm)
        axis.set_xlabel("x [mm]")
        axis.set_title(_point_label(point))
        axis.set_aspect("equal", adjustable="box")
    axes[0].set_ylabel("z [mm]")
    colorbar = figure.colorbar(mesh, ax=axes, shrink=0.92)
    colorbar.set_label(r"$100\,(|E|/E_0-1)$ [%]")
    figure.suptitle(
        f"{region.manifest.get('region_id', args.campaign.name)}: local reduced-field comparison\n"
        "white = nominal field; shared scale across both points"
    )
    figure.savefig(
        output / "local_reduced_field_shared_scale.png",
        dpi=230,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(figure)

    metrics = {
        "campaign": str(args.campaign),
        "halfwidth_mm": float(args.halfwidth_mm),
        "shared_abs_color_limit_pct": float(limit),
        "points": [
            _metrics(point, values)
            for point, values in zip(region.points, local_values)
        ],
    }
    (output / "local_reduced_field_metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(output / "local_reduced_field_shared_scale.png")
    print(output / "local_reduced_field_metrics.json")


if __name__ == "__main__":
    main()
