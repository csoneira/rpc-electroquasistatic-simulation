from __future__ import annotations

"""Shared utilities for exploratory spacer-geometry studies.

The studies in this directory alter only the physical WORLD handed to the
production nodal EQS model. They deliberately reuse the canonical transient
superstep implementation rather than implementing a study-specific Newton or
time-integration loop.
"""

import csv
import json
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Iterable, Mapping

import numpy as np

from mrpc_sim.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.rpc_environment import build_rpc_world_environment
from mrpc_sim.rpc_world import RPC_OBJECT_ID, RPCWorldSetup, build_rpc_world_mesh
from mrpc_sim.simulation import PointResult, SlowRPCSimulation, WorldRPCSpec
from mrpc_sim.world import World2D, WorldRegion2D


class PreparedWorldRPCSimulation(SlowRPCSimulation):
    """Canonical slow simulation using an explicitly prepared WORLD setup."""

    def __init__(self, spec: WorldRPCSpec, setup: RPCWorldSetup):
        if not isinstance(spec, WorldRPCSpec):
            raise TypeError("prepared WORLD studies currently require WorldRPCSpec")

        self.spec = spec
        materials = dict(setup.materials)
        environment = build_rpc_world_environment(setup.world, materials, spec.cfg)
        world = replace(setup.world, environment=environment)
        prepared = replace(setup, world=world, materials=materials)
        x_nodes, z_nodes = build_rpc_world_mesh(
            spec.cfg,
            prepared,
            spec.layout,
            spec.spacer_shape,
        )
        rho_ohm_m = float(spec.rho_ohm_cm) / 100.0
        self.model = RPC2DNodalTemporal(
            x_nodes,
            z_nodes,
            spec.layout,
            spec.spacer_shape,
            rho_ohm_m,
            float(spec.rate_hz_cm2),
            spec.cfg,
            world=world,
            materials=materials,
        )


def replace_detector_regions(
    world: World2D,
    regions: Iterable[WorldRegion2D],
    detector_region_ids: Iterable[str],
    *,
    detector_metadata_updates: Mapping[str, object] | None = None,
) -> World2D:
    """Return WORLD with a replaced detector-region list and consistent object IDs."""

    detector = world.object(RPC_OBJECT_ID)
    metadata = dict(detector.metadata)
    if detector_metadata_updates:
        metadata.update(dict(detector_metadata_updates))
    replacement = replace(
        detector,
        region_ids=tuple(str(value) for value in detector_region_ids),
        metadata=metadata,
    )
    objects = tuple(
        replacement if obj.object_id == RPC_OBJECT_ID else obj
        for obj in world.objects
    )
    return replace(world, regions=tuple(regions), objects=objects)


def reduced_gap_percent(result: PointResult) -> np.ndarray:
    """Return final effective-gap field change, 100*(|E_eff|/E0 - 1)."""

    return 100.0 * (
        np.abs(result.model.gap_effective_fields(result.V)) / result.model.E0 - 1.0
    )


def final_profile_rows(
    result: PointResult,
    *,
    study: str,
    variant: str,
    case: str,
    layout: str,
) -> list[dict[str, object]]:
    values = reduced_gap_percent(result)
    rows: list[dict[str, object]] = []
    for gap in range(result.model.n_gaps):
        for ix, x_m in enumerate(result.model.x):
            rows.append(
                {
                    "study": study,
                    "variant": variant,
                    "case": case,
                    "layout": layout,
                    "gap_index": gap,
                    "x_mm": float(x_m * 1e3),
                    "blocked": bool(result.model.blocked_columns[gap, ix]),
                    "reduced_effective_gap_field_percent": float(values[gap, ix]),
                }
            )
    return rows


def local_gas_field_rows(
    result: PointResult,
    *,
    study: str,
    variant: str,
    case: str,
    layout: str,
    half_window_mm: float = 4.0,
) -> list[dict[str, object]]:
    """Export gas-element |E| around every physical spacer as text-friendly rows."""

    _, _, magnitude = result.model.field_elements(result.V)
    reduced = 100.0 * (magnitude / result.model.E0 - 1.0)
    x_mid = 0.5 * (result.model.x[:-1] + result.model.x[1:])
    z_mid = 0.5 * (result.model.z[:-1] + result.model.z[1:])
    rows: list[dict[str, object]] = []
    half_window_m = float(half_window_mm) * 1e-3

    for gap, centers in enumerate(result.model.spacer_centers_by_gap):
        gas_gap = result.model.gas_elem & (result.model.gap_index_elem == gap)
        for spacer_index, center_m in enumerate(centers):
            if center_m < result.model.detector_x_min_m or center_m > result.model.detector_x_max_m:
                continue
            x_mask = np.abs(x_mid - center_m) <= half_window_m
            jj, ii = np.where(gas_gap & x_mask[None, :])
            for j, i in zip(jj, ii):
                rows.append(
                    {
                        "study": study,
                        "variant": variant,
                        "case": case,
                        "layout": layout,
                        "gap_index": gap,
                        "spacer_index": spacer_index,
                        "spacer_center_x_mm": float(center_m * 1e3),
                        "x_center_mm": float(x_mid[i] * 1e3),
                        "z_center_mm": float(z_mid[j] * 1e3),
                        "reduced_local_field_percent": float(reduced[j, i]),
                    }
                )
    return rows


def active_field_summary(
    result: PointResult,
    *,
    study: str,
    variant: str,
    case: str,
    layout: str,
    near_half_window_mm: float = 4.0,
) -> list[dict[str, object]]:
    values = reduced_gap_percent(result)
    rows: list[dict[str, object]] = []
    half_window_m = float(near_half_window_mm) * 1e-3
    for gap, centers in enumerate(result.model.spacer_centers_by_gap):
        active = ~result.model.blocked_columns[gap]
        detector = (
            (result.model.x >= result.model.detector_x_min_m - 1e-15)
            & (result.model.x <= result.model.detector_x_max_m + 1e-15)
        )
        active &= detector
        near = np.zeros_like(active)
        for center_m in centers:
            if result.model.detector_x_min_m <= center_m <= result.model.detector_x_max_m:
                near |= np.abs(result.model.x - center_m) <= half_window_m
        near &= active
        global_values = values[gap, active]
        near_values = values[gap, near]
        rows.append(
            {
                "study": study,
                "variant": variant,
                "case": case,
                "layout": layout,
                "gap_index": gap,
                "mean_reduced_percent": float(np.mean(global_values)),
                "min_reduced_percent": float(np.min(global_values)),
                "max_reduced_percent": float(np.max(global_values)),
                "near_spacer_mean_reduced_percent": (
                    float(np.mean(near_values)) if near_values.size else float("nan")
                ),
                "near_spacer_min_reduced_percent": (
                    float(np.min(near_values)) if near_values.size else float("nan")
                ),
                "near_spacer_max_reduced_percent": (
                    float(np.max(near_values)) if near_values.size else float("nan")
                ),
                "end_time_s": float(result.end_time_s),
                "supersteps": int(result.supersteps),
                "completed": bool(result.completed),
                "stop_reason": result.stop_reason,
            }
        )
    return rows


def write_csv_rows(path: str | Path, rows: list[Mapping[str, object]]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def git_revision(repo_root: str | Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(repo_root),
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return completed.stdout.strip() or "unknown"


def write_json(path: str | Path, payload: Mapping[str, object]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return path
