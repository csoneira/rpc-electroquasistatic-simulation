#!/usr/bin/env python3
from __future__ import annotations

"""Compare an insulating disk spacer with the same spacer containing an isolated conductive core.

The inserted core is not connected to either resistive plate or to an external
voltage source. It is represented as a finite-conductivity material completely
inside the ordinary rectangular disk-spacer cross-section. This is a controlled
2D surrogate for a floating conductor: the core conductivity should be high
enough that its internal potential span becomes negligible on the simulated
time scale, but no ideal floating-electrode constraint is introduced.

The script writes canonical raw point stores plus text CSV/JSON summaries so the
results can be committed to GitHub and inspected without rerunning the physics.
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
from mrpc_sim.physics import EPS0
from mrpc_sim.result_store import save_point_result
from mrpc_sim.rpc_world import RPCWorldSetup, build_rpc_world_setup
from mrpc_sim.step_2_eqs_evolution.simulation import FixedTimeStop, RecordingPolicy, spec_from_case
from mrpc_sim.world import WorldBounds2D, WorldRegion2D
from mrpc_sim.world_mesh import EQSMaterial2D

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


STUDY_ID = "embedded_conductor_vs_insulating_disk"
CORE_MATERIAL_ID = "__study_embedded_spacer_conductor__"
CORE_ROLE = "spacer_conductor"


def load_base_config(path: Path, charge_model: str) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["rate_loading"]["deposited_charge_model"] = charge_model
    cfg["deposition"] = {"backend": ZERO_SPREAD_BACKEND}
    return cfg


def embedded_conductor_setup(
    cfg: dict,
    *,
    layout: str,
    rho_ohm_cm: float,
    core_width_mm: float,
    dielectric_clearance_mm: float,
    core_sigma_S_m: float,
    core_epsilon_r: float,
) -> RPCWorldSetup:
    """Embed one isolated conductive rectangle inside every ordinary disk spacer."""

    disk_width_mm = float(cfg["geometry"]["spacer_width_mm"])
    gap_mm = float(cfg["geometry"]["gap_mm"])
    core_width_mm = float(core_width_mm)
    dielectric_clearance_mm = float(dielectric_clearance_mm)
    core_sigma_S_m = float(core_sigma_S_m)
    core_epsilon_r = float(core_epsilon_r)

    if not 0.0 < core_width_mm < disk_width_mm:
        raise ValueError("core width must be positive and smaller than the disk width")
    if not 0.0 < dielectric_clearance_mm < 0.5 * gap_mm:
        raise ValueError("dielectric clearance must lie strictly between 0 and gap/2")
    if not np.isfinite(core_sigma_S_m) or core_sigma_S_m <= 0.0:
        raise ValueError("core conductivity must be finite and positive")
    if not np.isfinite(core_epsilon_r) or core_epsilon_r <= 0.0:
        raise ValueError("core epsilon_r must be finite and positive")

    setup = build_rpc_world_setup(
        cfg,
        layout,
        "disk",
        float(rho_ohm_cm) / 100.0,
    )
    materials = dict(setup.materials)
    materials[CORE_MATERIAL_ID] = EQSMaterial2D(
        CORE_MATERIAL_ID,
        epsilon_r=core_epsilon_r,
        sigma_S_m=core_sigma_S_m,
        kind="embedded_floating_conductor_surrogate",
        metadata={
            "study": STUDY_ID,
            "electrically_connected": False,
            "interpretation": "finite-conductivity surrogate for an isolated conductor",
        },
    )

    regions = list(setup.world.regions)
    detector_ids = list(setup.detector.region_ids)
    spacer_regions = [region for region in setup.world.regions if region.role == "spacer"]
    for spacer in spacer_regions:
        b = spacer.bounds
        center_x = 0.5 * (b.x_min_m + b.x_max_m)
        half_core = 0.5 * core_width_mm * 1e-3
        clearance = dielectric_clearance_mm * 1e-3
        core_id = f"{spacer.region_id}_conductive_core"
        core_bounds = WorldBounds2D(
            center_x - half_core,
            center_x + half_core,
            b.z_min_m + clearance,
            b.z_max_m - clearance,
        )
        if not b.contains(core_bounds):
            raise ValueError("embedded core must remain inside the insulating spacer")
        metadata = dict(spacer.metadata)
        metadata.update(
            {
                "study": STUDY_ID,
                "core_width_mm": core_width_mm,
                "dielectric_clearance_mm": dielectric_clearance_mm,
                "core_sigma_S_m": core_sigma_S_m,
                "core_epsilon_r": core_epsilon_r,
                "electrically_connected": False,
            }
        )
        regions.append(
            WorldRegion2D(
                region_id=core_id,
                material_id=CORE_MATERIAL_ID,
                object_id=spacer.object_id,
                bounds=core_bounds,
                role=CORE_ROLE,
                geometry={"type": "box"},
                metadata=metadata,
                priority=spacer.priority + 100,
            )
        )
        detector_ids.append(core_id)

    world = replace_detector_regions(
        setup.world,
        regions,
        detector_ids,
        detector_metadata_updates={
            "study_embedded_conductor": True,
            "core_width_mm": core_width_mm,
            "dielectric_clearance_mm": dielectric_clearance_mm,
            "core_sigma_S_m": core_sigma_S_m,
            "core_epsilon_r": core_epsilon_r,
        },
    )
    return replace(setup, world=world, materials=materials)


def _variant_config(
    base: dict,
    *,
    variant: str,
    core_width_mm: float,
    clearance_mm: float,
    sigma_S_m: float | None,
    epsilon_r: float,
) -> dict:
    cfg = copy.deepcopy(base)
    cfg["study_geometry_variant"] = {
        "study": STUDY_ID,
        "variant": variant,
        "disk_width_mm": float(cfg["geometry"]["spacer_width_mm"]),
        "core_width_mm": float(core_width_mm),
        "dielectric_clearance_mm": float(clearance_mm),
        "core_sigma_S_m": None if sigma_S_m is None else float(sigma_S_m),
        "core_epsilon_r": float(epsilon_r),
        "electrically_connected": False,
        "deposition_backend": ZERO_SPREAD_BACKEND,
    }
    return cfg


def _core_regions(result) -> list[WorldRegion2D]:
    return [region for region in result.model.world.regions if region.role == CORE_ROLE]


def _require_mesh_conforming_core(result) -> None:
    """Fail rather than silently rasterizing a requested core on partial cells."""

    for region in _core_regions(result):
        b = region.bounds
        for value, nodes, label in (
            (b.x_min_m, result.model.x, "x_min"),
            (b.x_max_m, result.model.x, "x_max"),
            (b.z_min_m, result.model.z, "z_min"),
            (b.z_max_m, result.model.z, "z_max"),
        ):
            if not np.any(np.isclose(nodes, value, rtol=0.0, atol=1e-14)):
                raise RuntimeError(
                    f"core {label}={value:.9g} m is not a mesh node; choose core width/clearance aligned with the configured disk mesh"
                )


def _core_diagnostics(result, V: np.ndarray) -> dict[str, float]:
    core_regions = _core_regions(result)
    if not core_regions:
        return {
            "core_potential_span_max_V": float("nan"),
            "core_max_field_V_m": float("nan"),
            "core_max_field_over_E0": float("nan"),
        }

    spans = []
    for region in core_regions:
        b = region.bounds
        x_nodes = np.where((result.model.x >= b.x_min_m - 1e-14) & (result.model.x <= b.x_max_m + 1e-14))[0]
        z_nodes = np.where((result.model.z >= b.z_min_m - 1e-14) & (result.model.z <= b.z_max_m + 1e-14))[0]
        indices = np.asarray(
            [result.model.node(int(j), int(i)) for j in z_nodes for i in x_nodes],
            dtype=int,
        )
        values = np.asarray(V, dtype=float)[indices]
        spans.append(float(np.max(values) - np.min(values)))

    _, _, magnitude = result.model.field_elements(V)
    core_mask = result.model.world_role_elem == CORE_ROLE
    core_fields = magnitude[core_mask]
    max_field = float(np.max(core_fields)) if core_fields.size else float("nan")
    return {
        "core_potential_span_max_V": float(np.max(spans)),
        "core_max_field_V_m": max_field,
        "core_max_field_over_E0": max_field / float(result.model.E0),
    }


def _difference_rows(results: dict[str, object], *, case: str, layout: str, near_window_mm: float) -> list[dict[str, object]]:
    baseline = results["insulator"]
    base_values = reduced_gap_percent(baseline)
    rows: list[dict[str, object]] = []
    half_window_m = float(near_window_mm) * 1e-3
    for variant, result in results.items():
        if variant == "insulator":
            continue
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
                    "variant_minus_insulator": variant,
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


def _checkpoint_rows(results: dict[str, object], *, case: str, layout: str, snapshots: tuple[float, ...]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for variant, result in results.items():
        for time_s in snapshots:
            V = result.snapshots[float(time_s)]
            reduced = 100.0 * (np.abs(result.model.gap_effective_fields(V)) / result.model.E0 - 1.0)
            active = ~result.model.blocked_columns
            diagnostic = _core_diagnostics(result, V)
            rows.append(
                {
                    "study": STUDY_ID,
                    "variant": variant,
                    "case": case,
                    "layout": layout,
                    "time_s": float(time_s),
                    "active_mean_reduced_percent": float(np.mean(reduced[active])),
                    "active_min_reduced_percent": float(np.min(reduced[active])),
                    "active_max_reduced_percent": float(np.max(reduced[active])),
                    **diagnostic,
                }
            )
    return rows


def _plot_profiles(results: dict[str, object], path: Path) -> None:
    baseline = results["insulator"]
    fig, axes = plt.subplots(baseline.model.n_gaps, 1, figsize=(9.0, 8.0))
    axes = np.atleast_1d(axes)
    for gap, ax in enumerate(axes):
        centers = [
            float(c)
            for c in baseline.model.spacer_centers_by_gap[gap]
            if baseline.model.detector_x_min_m <= c <= baseline.model.detector_x_max_m
        ]
        for variant, result in results.items():
            values = reduced_gap_percent(result)[gap].astype(float).copy()
            values[result.model.blocked_columns[gap]] = np.nan
            ax.plot(result.model.x * 1e3, values, label=variant)
        if centers:
            center_mm = centers[0] * 1e3
            ax.set_xlim(center_mm - 4.0, center_mm + 4.0)
        ax.set_ylabel(f"Gap {gap + 1}\nΔE/E0 [%]")
        ax.grid(True, alpha=0.25)
    axes[0].legend()
    axes[-1].set_xlabel("x [mm]")
    fig.suptitle("Insulating disk versus embedded isolated conductive core")
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _parse_snapshots(text: str) -> tuple[float, ...]:
    values = tuple(sorted(set(float(v) for v in text.split(",") if v.strip())))
    if any(value < 0.0 for value in values):
        raise ValueError("snapshot times must be non-negative")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=REPO / "configs" / "default.json")
    parser.add_argument("--output", type=Path, default=REPO / "results" / "embedded_conductor_spacer_study" / "manual")
    parser.add_argument("--core-width-mm", type=float, default=0.5)
    parser.add_argument("--dielectric-clearance-mm", type=float, default=0.025)
    parser.add_argument("--core-sigma-S-m", nargs="+", type=float, default=[1e-4], help="one or more finite conductivities for convergence toward an equipotential core")
    parser.add_argument("--core-epsilon-r", type=float, default=1.0)
    parser.add_argument("--cases", nargs="+", default=["lowR_hi", "highR_hi"])
    parser.add_argument("--layouts", nargs="+", choices=("aligned", "staggered"), default=["aligned", "staggered"])
    parser.add_argument("--charge-model", default="lippmann_riegler_qEg_lut")
    parser.add_argument("--near-window-mm", type=float, default=4.0)
    parser.add_argument("--snapshots", default="0,0.01,0.1,1,10,100,300")
    args = parser.parse_args()

    snapshots = _parse_snapshots(args.snapshots)
    base = load_base_config(args.config, args.charge_model)
    args.output.mkdir(parents=True, exist_ok=True)
    summary_rows: list[dict[str, object]] = []
    difference_rows: list[dict[str, object]] = []
    profile_rows: list[dict[str, object]] = []
    local_rows: list[dict[str, object]] = []
    checkpoint_rows: list[dict[str, object]] = []
    core_rows: list[dict[str, object]] = []

    for case in args.cases:
        end_time = case_end_time(base, case)
        if snapshots and snapshots[-1] > end_time + 1e-12:
            raise ValueError(
                f"snapshot {snapshots[-1]:g} s exceeds end time {end_time:g} s for {case}"
            )
        for layout in args.layouts:
            pair_dir = args.output / case / layout
            pair_dir.mkdir(parents=True, exist_ok=True)
            results = {}

            baseline_cfg = _variant_config(
                base,
                variant="insulator",
                core_width_mm=args.core_width_mm,
                clearance_mm=args.dielectric_clearance_mm,
                sigma_S_m=None,
                epsilon_r=args.core_epsilon_r,
            )
            baseline_spec = spec_from_case(baseline_cfg, case, layout, "disk")
            baseline_spec = replace(
                baseline_spec,
                point_id=f"{case}__{layout}__insulator",
                label=f"{case} / {layout} / insulating disk",
            )
            baseline_setup = build_rpc_world_setup(
                baseline_cfg,
                layout,
                "disk",
                float(baseline_spec.rho_ohm_cm) / 100.0,
            )
            baseline_simulation = PreparedWorldRPCSimulation(baseline_spec, baseline_setup)
            baseline = baseline_simulation.run_transient(
                stop_policy=FixedTimeStop(end_time),
                recording_policy=RecordingPolicy.final_only(snapshot_times_s=snapshots),
            )
            save_point_result(baseline, pair_dir / "raw" / "insulator")
            results["insulator"] = baseline

            for sigma in args.core_sigma_S_m:
                variant = f"core_sigma_{float(sigma):.3g}"
                cfg = _variant_config(
                    base,
                    variant=variant,
                    core_width_mm=args.core_width_mm,
                    clearance_mm=args.dielectric_clearance_mm,
                    sigma_S_m=sigma,
                    epsilon_r=args.core_epsilon_r,
                )
                spec = spec_from_case(cfg, case, layout, "disk")
                spec = replace(
                    spec,
                    point_id=f"{case}__{layout}__{variant}",
                    label=f"{case} / {layout} / {variant}",
                )
                setup = embedded_conductor_setup(
                    cfg,
                    layout=layout,
                    rho_ohm_cm=spec.rho_ohm_cm,
                    core_width_mm=args.core_width_mm,
                    dielectric_clearance_mm=args.dielectric_clearance_mm,
                    core_sigma_S_m=sigma,
                    core_epsilon_r=args.core_epsilon_r,
                )
                simulation = PreparedWorldRPCSimulation(spec, setup)
                result = simulation.run_transient(
                    stop_policy=FixedTimeStop(end_time),
                    recording_policy=RecordingPolicy.final_only(snapshot_times_s=snapshots),
                )
                _require_mesh_conforming_core(result)
                save_point_result(result, pair_dir / "raw" / variant)
                results[variant] = result
                final_diag = _core_diagnostics(result, result.V)
                core_rows.append(
                    {
                        "study": STUDY_ID,
                        "variant": variant,
                        "case": case,
                        "layout": layout,
                        "core_sigma_S_m": float(sigma),
                        "core_epsilon_r": float(args.core_epsilon_r),
                        "dielectric_relaxation_time_s": float(EPS0 * args.core_epsilon_r / sigma),
                        **final_diag,
                    }
                )

            for variant, result in results.items():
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
            checkpoint_rows.extend(
                _checkpoint_rows(
                    results,
                    case=case,
                    layout=layout,
                    snapshots=snapshots,
                )
            )
            _plot_profiles(results, pair_dir / "effective_gap_profiles.png")

    write_csv_rows(args.output / "summary.csv", summary_rows)
    write_csv_rows(args.output / "differences_vs_insulator.csv", difference_rows)
    write_csv_rows(args.output / "effective_gap_profiles.csv", profile_rows)
    write_csv_rows(args.output / "local_gas_field_maps.csv", local_rows)
    write_csv_rows(args.output / "checkpoint_summary.csv", checkpoint_rows)
    write_csv_rows(args.output / "core_equipotential_diagnostics.csv", core_rows)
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
            "disk_width_mm": float(base["geometry"]["spacer_width_mm"]),
            "core_width_mm": float(args.core_width_mm),
            "dielectric_clearance_mm": float(args.dielectric_clearance_mm),
            "core_sigma_S_m": [float(value) for value in args.core_sigma_S_m],
            "core_epsilon_r": float(args.core_epsilon_r),
            "snapshot_times_s": list(snapshots),
            "near_window_mm": float(args.near_window_mm),
            "physical_model_notes": [
                "The core is electrically isolated and is not assigned a Dirichlet potential.",
                "The finite conductivity is a numerical/physical surrogate for a floating conductor; inspect core_equipotential_diagnostics.csv before interpreting it as an ideal conductor.",
                "The ordinary insulating disk remains around the core on the x and z sides in the 2D cross-section.",
                "The 2D x-z model is extruded through unit out-of-plane depth, so the core is an infinite strip in the suppressed direction rather than a finite 3D cylindrical inclusion.",
                "Step 1 remains the zero-spread/local K model and the full disk footprint remains avalanche-inactive; the comparison isolates the passive EQS effect of the conductive inclusion.",
            ],
            "upload_for_interpretation": [
                "study_metadata.json",
                "summary.csv",
                "differences_vs_insulator.csv",
                "checkpoint_summary.csv",
                "core_equipotential_diagnostics.csv",
                "effective_gap_profiles.csv",
                "local_gas_field_maps.csv",
                "<case>/<layout>/raw/*/manifest.json",
                "<case>/<layout>/raw/*/diagnostics.npz",
                "<case>/<layout>/raw/*/final_state.npz",
                "<case>/<layout>/raw/*/snapshots.npz",
            ],
        },
    )
    print(f"Wrote embedded-conductor study to {args.output}")


if __name__ == "__main__":
    main()
