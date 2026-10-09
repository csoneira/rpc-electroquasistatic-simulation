from __future__ import annotations

"""Persistence of primitive simulation outputs, separate from scientific analysis.

A completed point is written immediately in a stable raw layout so large
phase-space campaigns do not need to retain every model/result in memory. This
module does not compute study metrics or plots.
"""

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

import numpy as np

from .fingerprint import world_point_physical_fingerprint
from .simulation import (
    DirectRPC2DSpec,
    LayeredGlassRPC2DSpec,
    PointResult,
    WorldRPCSpec,
)

SCHEMA_VERSION = 1


def _jsonable(value: Any):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _spec_manifest(spec) -> dict[str, Any]:
    common = {
        "point_id": spec.point_id,
        "label": spec.label,
        "layout": spec.layout,
        "spacer_shape": spec.spacer_shape,
        "cfg": _jsonable(spec.cfg),
    }
    if isinstance(spec, WorldRPCSpec):
        return {
            "type": "WorldRPCSpec",
            **common,
            "physical_fingerprint": world_point_physical_fingerprint(spec),
            "rho_ohm_cm": float(spec.rho_ohm_cm),
            "rate_hz_cm2": float(spec.rate_hz_cm2),
        }
    if isinstance(spec, DirectRPC2DSpec):
        return {
            "type": "DirectRPC2DSpec",
            **common,
            "x_nodes_m": _jsonable(spec.x_nodes_m),
            "z_nodes_m": _jsonable(spec.z_nodes_m),
            "rho_ohm_m": float(spec.rho_ohm_m),
            "rate_hz_cm2": float(spec.rate_hz_cm2),
        }
    if isinstance(spec, LayeredGlassRPC2DSpec):
        return {
            "type": "LayeredGlassRPC2DSpec",
            **common,
            "x_nodes_m": _jsonable(spec.x_nodes_m),
            "z_nodes_m": _jsonable(spec.z_nodes_m),
            "plate_thicknesses_mm": _jsonable(spec.plate_thicknesses_mm),
            "plate_rho_ohm_cm": _jsonable(spec.plate_rho_ohm_cm),
            "rate_hz_cm2": float(spec.rate_hz_cm2),
        }
    raise TypeError(f"unsupported point spec {type(spec)!r}")


def save_point_result(result: PointResult, directory: str | Path) -> Path:
    """Persist one completed/incomplete point without introducing analysis choices."""

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    model = result.model

    # Final primitive observables are always persisted once, even when temporal
    # histories were not requested. This is the stable handoff to downstream
    # analysis and costs only one final-state evaluation per point.
    final_gap_E = np.asarray(model.gap_effective_fields(result.V), dtype=float)
    final_dep = model.deposition_result(result.V)
    final_j = np.asarray(final_dep.gap_current_density_A_cm2, dtype=float)

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "point": _spec_manifest(result.spec),
        "execution": {
            "completed": bool(result.completed),
            "stop_reason": result.stop_reason,
            "end_time_s": float(result.end_time_s),
            "supersteps": int(result.supersteps),
            "step3_status": result.step3_status,
            "initial_state_source": result.initial_state_source,
            "recording_policy": _jsonable(asdict(result.recording_policy)),
        },
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    np.savez_compressed(
        directory / "final_state.npz",
        potential_V=np.asarray(result.V, dtype=float),
        x_nodes_m=np.asarray(model.x, dtype=float),
        z_nodes_m=np.asarray(model.z, dtype=float),
        region_elem=np.asarray(model.region_elem),
        gap_index_elem=np.asarray(model.gap_index_elem),
        blocked_columns=np.asarray(model.blocked_columns),
        gap_effective_fields_V_m=final_gap_E,
        gap_current_density_A_cm2=final_j,
        deposition_current_A=np.asarray(final_dep.current_A, dtype=float),
    )

    diagnostics = {
        "time_s": np.asarray(result.times_s, dtype=float),
        "accepted_dt_s": np.asarray(result.accepted_dt_s, dtype=float),
        "max_gap_field_change_fraction": np.asarray(
            result.max_gap_field_change_fraction, dtype=float
        ),
    }
    if result.stationary_residual_inf_A is not None:
        diagnostics["stationary_residual_inf_A"] = np.asarray(
            result.stationary_residual_inf_A, dtype=float
        )
    np.savez_compressed(directory / "diagnostics.npz", **diagnostics)

    history = {}
    if result.potential_history_V is not None:
        history["potential_V"] = np.asarray(result.potential_history_V, dtype=float)
    if result.gap_effective_fields_V_m is not None:
        history["gap_effective_fields_V_m"] = np.asarray(
            result.gap_effective_fields_V_m, dtype=float
        )
    if result.gap_current_density_A_cm2 is not None:
        history["gap_current_density_A_cm2"] = np.asarray(
            result.gap_current_density_A_cm2, dtype=float
        )
    if history:
        history["time_s"] = np.asarray(result.times_s, dtype=float)
        np.savez_compressed(directory / "history.npz", **history)

    if result.snapshots:
        snapshot_times = np.asarray(sorted(result.snapshots), dtype=float)
        snapshot_V = np.stack(
            [np.asarray(result.snapshots[t], dtype=float) for t in snapshot_times],
            axis=0,
        )
        np.savez_compressed(
            directory / "snapshots.npz",
            time_s=snapshot_times,
            potential_V=snapshot_V,
        )

    return directory


def load_manifest(directory: str | Path) -> dict[str, Any]:
    """Load point provenance/status without loading large numerical arrays."""

    directory = Path(directory)
    return json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
