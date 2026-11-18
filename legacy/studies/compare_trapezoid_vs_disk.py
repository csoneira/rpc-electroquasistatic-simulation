#!/usr/bin/env python3
from __future__ import annotations

"""Compare ordinary rectangular-profile disk spacers with trapezoidal profiles.

This is an exploratory geometry study. The production EQS/time-integration
implementation is reused unchanged. A trapezoid is represented as a staircase
of thin rectangular spacer slices across the 0.25 mm gas gap; increasing
``--slices`` reduces that geometric rasterization error.

Step 1 deliberately retains the ordinary disk's full projected footprint and
uses the zero-spread/local K backend. Therefore this study isolates the passive
EQS effect of the spacer profile. It does not claim to include finite-width
charge transport onto the sloping spacer faces.
"""

import argparse
import copy
import json
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrpc_sim.step_1_deposition.deposition import ZERO_SPREAD_BACKEND
from mrpc_sim.operating_points import case_end_time
from mrpc_sim.result_store import save_point_result
from mrpc_sim.rpc_world import RPCWorldSetup, build_rpc_world_setup
from mrpc_sim.step_2_eqs_evolution.simulation import FixedTimeStop, RecordingPolicy, spec_from_case
from mrpc_sim.world import WorldBounds2D, WorldRegion2D

from spacer_variant_tools import (
    PreparedWorldRPCSimulation,
    active_field_summary,
    final_profile_rows,
    git_revision,
    local_gas_field_rows,
    reduced_gap_percent,
    replace_detector_regions,
    write_csv_rows,
    write_json,
)


STUDY_ID = "trapezoid_vs_disk"


def load_base_config(path: Path, charge_model: str) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["rate_loading"]["deposited_charge_model"] = charge_model
    cfg["deposition"] = {"backend": ZERO_SPREAD_BACKEND}
    return cfg


def trapezoid_setup(
    cfg: dict,
    *,
    layout: str,
    rho_ohm_cm: float,
    bottom_width_mm: float,
    top_width_mm: float,
    slices: int,
) -> RPCWorldSetup:
    """Replace each rectangular disk profile by a staircase trapezoid."""

    if slices < 2:
        raise ValueError("trapezoid study requires at least two z slices")
    nominal_width_mm = float(cfg["geometry"]["spacer_width_mm"])
    bottom_width_mm = float(bottom_width_mm)
    top_width_mm = float(top_width_mm)
    if not (0.0 < bottom_width_mm <= nominal_width_mm):
        raise ValueError("bottom trapezoid width must lie in (0, spacer_width_mm]")
    if not (0.0 < top_width_mm <= nominal_width_mm):
        raise ValueError("top trapezoid width must lie in (0, spacer_width_mm]")
    if np.isclose(bottom_width_mm, top_width_mm):
        raise ValueError("trapezoid widths must differ")

    setup = build_rpc_world_setup(
        cfg,
        layout,
        "disk",
        float(rho_ohm_cm) / 100.0,
    )
    replacement_ids: dict[str, list[str]] = {}
    regions: list[WorldRegion2D] = []

    for region in setup.world.regions:
        if region.role != "spacer":
            regions.append(region)
            continue

        b = region.bounds
        center_x = 0.5 * (b.x_min_m + b.x_max_m)
        gap_height = b.z_max_m - b.z_min_m
        replacement_ids[region.region_id] = []
        for index in range(slices):
            z_lo = b.z_min_m + gap_height * index / slices
            z_hi = b.z_min_m + gap_height * (index + 1) / slices
            fraction = (index + 0.5) / slices
            width_mm = bottom_width_mm + fraction * (top_width_mm - bottom_width_mm)
            half_m = 0.5 * width_mm * 1e-3
            x_lo = max(center_x - half_m, b.x_min_m)
            x_hi = min(center_x + half_m, b.x_max_m)
            slice_id = f"{region.region_id}_trapezoid_{index:02d}"
            replacement_ids[region.region_id].append(slice_id)
            metadata = dict(region.metadata)
            metadata.update(
                {
                    "study_profile": "trapezoid_staircase",
                    "trapezoid_slice_index": index,
                    "trapezoid_slices": slices,
                    "bottom_width_mm": bottom_width_mm,
                    "top_width_mm": top_width_mm,
                }
            )
            regions.append(
                WorldRegion2D(
                    region_id=slice_id,
                    material_id=region.material_id,
                    object_id=region.object_id,
                    bounds=WorldBounds2D(x_lo, x_hi, z_lo, z_hi),
                    role=region.role,
                    geometry={"type": "box"},
                    metadata=metadata,
                    priority=region.priority,
                )
            )

    detector_ids: list[str] = []
    for region_id in setup.detector.region_ids:
        detector_ids.extend(replacement_ids.get(region_id, [region_id]))

    world = replace_detector_regions(
        setup.world,
        regions,
        detector_ids,
        detector_metadata_updates={
            "study_disk_profile": "trapezoid_staircase",
            "trapezoid_bottom_width_mm": bottom_width_mm,
            "trapezoid_top_width_mm": top_width_mm,
            "trapezoid_slices": slices,
        },
    )
    return replace(setup, world=world)


def _variant_config(base: dict, *, variant: str, bottom_mm: float, top_mm: float, slices: int) -> dict:
    cfg = copy.deepcopy(base)
    cfg["study_geometry_variant"] = {
        "study": STUDY_ID,
        "variant": variant,
        "profile": "rectangular" if variant == "disk" else "trapezoid_staircase",
        "bottom_width_mm": float(bottom_mm),
        "top_width_mm": float(top_mm),
        "slices": int(slices),
        "step1_blocked_footprint_mm": float(cfg["geometry"]["spacer_width_mm"]),
        "deposition_backend": ZERO_SPREAD_BACKEND,
    }
    return cfg


def _plot_profiles(results: dict[str, object], path: Path) -> None:
    baseline = results["disk"]
    fig, axes = plt.subplots(baseline.model.n_gaps, 1, figsize=(9.0, 8.0))
    axes = np.atleast_1d(axes)
    labels = {
        "disk": "rectangular disk",
        "wide_bottom": "trapezoid: wide bottom",
        "wide_top": "trapezoid: wide top",
    }
    for gap, ax in enumerate(axes):
        centers = [
            float(c)
            for c in baseline.model.spacer_centers_by_gap[gap]
            if baseline.model.detector_x_min_m <= c <= baseline.model.detector_x_max_m
        ]
        for variant, result in results.items():
            values = reduced_gap_percent(result)[gap].astype(float).copy()
            values[result.model.blocked_columns[gap]] = np.nan
            ax.plot(result.model.x * 1e3, values, label=labels[variant])
        if centers:
            center_mm = centers[0] * 1e3
            ax.set_xlim(center_mm - 4.0, center_mm + 4.0)
        ax.set_ylabel(f"Gap {gap + 1}\nΔE/E0 [%]")
        ax.grid(True, alpha=0.25)
    axes[0].legend()
    axes[-1].set_xlabel("x [mm]")
    fig.suptitle("Disk versus trapezoidal spacer profile")
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _difference_rows(results: dict[str, object], *, case: str, layout: str, near_window_mm: float) -> list[dict[str, object]]:
    baseline = results["disk"]
    base_values = reduced_gap_percent(baseline)
    rows: list[dict[str, object]] = []
    half_window_m = float(near_window_mm) * 1e-3
    for variant in ("wide_bottom", "wide_top"):
        result = results[variant]
        values = reduced_gap_percent(result)
        diff = values - base_values
        for gap, centers in enumerate(baseline.model.spacer_centers_by_gap):
            active = ~baseline.model.blocked_columns[gap]
            detector = (
                (baseline.model.x >= baseline.model.detector_x_min_m - 1e-15)
                & (baseline.model.x <= baseline.model.detector_x_max_m + 1e-15)
            )
            active &= detector
            near = np.zeros_like(active)
            for center in centers:
                if baseline.model.detector_x_min_m <= center <= baseline.model.detector_x_max_m:
                    near |= np.abs(baseline.model.x - center) <= half_window_m
            near &= active
            d = diff[gap, active]
            dn = diff[gap, near]
            rows.append(
                {
                    "study": STUDY_ID,
                    "variant_minus_disk": variant,
                    "case": case,
                    "layout": layout,
                    "gap_index": gap,
                    "mean_difference_pp": float(np.mean(d)),
                    "mean_abs_difference_pp": float(np.mean(np.abs(d))),
                    "rms_difference_pp": float(np.sqrt(np.mean(d**2))),
                    "max_abs_difference_pp": float(np.max(np.abs(d))),
                    "near_spacer_mean_difference_pp": float(np.mean(dn)) if dn.size else float("nan"),
                    "near_spacer_max_abs_difference_pp": float(np.max(np.abs(dn))) if dn.size else float("nan"),
                }
            )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=REPO / "configs" / "default.json")
    parser.add_argument("--output", type=Path, default=REPO / "results" / "trapezoid_spacer_study" / "manual")
    parser.add_argument("--top-width-mm", type=float, default=1.0, help="narrow face width; baseline disk width remains the wide face")
    parser.add_argument("--slices", type=int, default=10, help="staircase slices across each gas gap")
    parser.add_argument("--cases", nargs="+", default=["lowR_hi", "highR_hi"])
    parser.add_argument("--layouts", nargs="+", choices=("aligned", "staggered"), default=["aligned", "staggered"])
    parser.add_argument("--charge-model", default="lippmann_riegler_qEg_lut")
    parser.add_argument("--near-window-mm", type=float, default=4.0)
    args = parser.parse_args()

    base = load_base_config(args.config, args.charge_model)
    wide_mm = float(base["geometry"]["spacer_width_mm"])
    narrow_mm = float(args.top_width_mm)
    if not 0.0 < narrow_mm < wide_mm:
        raise ValueError("--top-width-mm must be positive and smaller than spacer_width_mm")

    args.output.mkdir(parents=True, exist_ok=True)
    summary_rows: list[dict[str, object]] = []
    difference_rows: list[dict[str, object]] = []
    profile_rows: list[dict[str, object]] = []
    local_rows: list[dict[str, object]] = []

    for case in args.cases:
        for layout in args.layouts:
            pair_dir = args.output / case / layout
            pair_dir.mkdir(parents=True, exist_ok=True)
            results = {}
            definitions = {
                "disk": (wide_mm, wide_mm),
                "wide_bottom": (wide_mm, narrow_mm),
                "wide_top": (narrow_mm, wide_mm),
            }
            for variant, (bottom_mm, top_mm) in definitions.items():
                cfg = _variant_config(
                    base,
                    variant=variant,
                    bottom_mm=bottom_mm,
                    top_mm=top_mm,
                    slices=args.slices,
                )
                spec = spec_from_case(cfg, case, layout, "disk")
                spec = replace(
                    spec,
                    point_id=f"{case}__{layout}__{variant}",
                    label=f"{case} / {layout} / {variant}",
                )
                if variant == "disk":
                    setup = build_rpc_world_setup(
                        cfg,
                        layout,
                        "disk",
                        float(spec.rho_ohm_cm) / 100.0,
                    )
                else:
                    setup = trapezoid_setup(
                        cfg,
                        layout=layout,
                        rho_ohm_cm=spec.rho_ohm_cm,
                        bottom_width_mm=bottom_mm,
                        top_width_mm=top_mm,
                        slices=args.slices,
                    )
                simulation = PreparedWorldRPCSimulation(spec, setup)
                result = simulation.run_transient(
                    stop_policy=FixedTimeStop(case_end_time(cfg, case)),
                    recording_policy=RecordingPolicy.final_only(),
                )
                save_point_result(result, pair_dir / "raw" / variant)
                results[variant] = result
                summary_rows.extend(
                    active_field_summary(
                        result,
                        study=STUDY_ID,
                        variant=variant,
                        case=case,
                        layout=layout,
                        near_half_window_mm=args.near_window_mm,
                    )
                )
                profile_rows.extend(
                    final_profile_rows(
                        result,
                        study=STUDY_ID,
                        variant=variant,
                        case=case,
                        layout=layout,
                    )
                )
                local_rows.extend(
                    local_gas_field_rows(
                        result,
                        study=STUDY_ID,
                        variant=variant,
                        case=case,
                        layout=layout,
                        half_window_mm=args.near_window_mm,
                    )
                )

            difference_rows.extend(
                _difference_rows(
                    results,
                    case=case,
                    layout=layout,
                    near_window_mm=args.near_window_mm,
                )
            )
            _plot_profiles(results, pair_dir / "effective_gap_profiles.png")

    write_csv_rows(args.output / "summary.csv", summary_rows)
    write_csv_rows(args.output / "differences_vs_disk.csv", difference_rows)
    write_csv_rows(args.output / "effective_gap_profiles.csv", profile_rows)
    write_csv_rows(args.output / "local_gas_field_maps.csv", local_rows)
    write_json(
        args.output / "study_metadata.json",
        {
            "study": STUDY_ID,
            "repository_revision": git_revision(REPO),
            "config": str(args.config),
            "cases": list(args.cases),
            "layouts": list(args.layouts),
            "charge_model": args.charge_model,
            "deposition_backend": ZERO_SPREAD_BACKEND,
            "disk_width_mm": wide_mm,
            "narrow_face_width_mm": narrow_mm,
            "trapezoid_slices": int(args.slices),
            "near_window_mm": float(args.near_window_mm),
            "physical_model_notes": [
                "The 2D x-z trapezoid is extruded through the implicit unit out-of-plane depth; it is a wedge surrogate for a 3D tapered disk/frustum.",
                "The sloping profile is represented by rectangular z slices; increase --slices to test geometric convergence.",
                "Step 1 uses the ordinary disk projected footprint and the zero-spread/local K backend, so finite-width deposition onto sloping spacer faces is not included.",
                "wide_bottom and wide_top are both run because taper orientation relative to the HV direction may matter.",
            ],
            "upload_for_interpretation": [
                "study_metadata.json",
                "summary.csv",
                "differences_vs_disk.csv",
                "effective_gap_profiles.csv",
                "local_gas_field_maps.csv",
                "<case>/<layout>/raw/*/manifest.json",
                "<case>/<layout>/raw/*/diagnostics.npz",
                "<case>/<layout>/raw/*/final_state.npz",
            ],
        },
    )
    print(f"Wrote trapezoid study to {args.output}")


if __name__ == "__main__":
    main()
