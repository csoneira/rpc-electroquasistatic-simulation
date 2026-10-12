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

from .eqs_solver import final_electrical_diagnostics
from .fingerprint import world_point_physical_fingerprint
from .simulation import (
    DirectRPC2DSpec,
    LayeredGlassRPC2DSpec,
    PointResult,
    RecordingPolicy,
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
    """Persist one completed/incomplete point without introducing analysis choices.

    Numerical payloads are written before ``manifest.json``. The manifest is the
    point-store commit marker: downstream reuse/analysis never treats a partially
    written new payload as a completed point merely because a new manifest was
    published too early.
    """

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    history_path = directory / "history.npz"
    snapshots_path = directory / "snapshots.npz"

    # A point directory must describe exactly this execution. Remove optional
    # payloads from an older, richer run before writing the new result so a
    # final-only rerun cannot expose stale temporal data downstream.
    history_path.unlink(missing_ok=True)
    snapshots_path.unlink(missing_ok=True)

    model = result.model

    # Final primitive observables are always persisted once, even when temporal
    # histories were not requested. This is the stable handoff to downstream
    # analysis and costs only one final-state evaluation per point.
    final_gap_E = np.asarray(model.gap_effective_fields(result.V), dtype=float)
    final_Ex, final_Ez, final_Emag = model.field_elements(result.V)
    final_dep = model.deposition_result(result.V)
    final_j = np.asarray(final_dep.gap_current_density_A_cm2, dtype=float)
    final_eqs = final_electrical_diagnostics(model, result.V)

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
        "deposition": {
            "closure_id": str(final_dep.closure_id),
            "backend_id": str(final_dep.kernel.backend_id),
            "component_ids": list(final_dep.kernel.component_ids),
            "receiver_surface_ids": list(final_dep.kernel.receiver_surface_ids),
            "receiver_kinds": list(final_dep.kernel.receiver_kinds),
            "receiver_metadata": [
                _jsonable(dict(metadata))
                for metadata in final_dep.kernel.receiver_metadata
            ],
        },
    }

    np.savez_compressed(
        directory / "final_state.npz",
        potential_V=np.asarray(result.V, dtype=float),
        x_nodes_m=np.asarray(model.x, dtype=float),
        z_nodes_m=np.asarray(model.z, dtype=float),
        region_elem=np.asarray(model.region_elem),
        gap_index_elem=np.asarray(model.gap_index_elem),
        blocked_columns=np.asarray(model.blocked_columns),
        element_Ex_V_m=np.asarray(final_Ex, dtype=float),
        element_Ez_V_m=np.asarray(final_Ez, dtype=float),
        element_E_magnitude_V_m=np.asarray(final_Emag, dtype=float),
        gap_effective_fields_V_m=final_gap_E,
        gap_current_density_A_cm2=final_j,
        deposition_current_A=np.asarray(final_dep.current_A, dtype=float),
        receiver_current_A=np.asarray(final_dep.receiver_current_A, dtype=float),
        receiver_area_m2=np.asarray(final_dep.kernel.receiver_area_m2, dtype=float),
        receiver_nodes=np.asarray(final_dep.kernel.receiver_nodes, dtype=int),
    )

    diagnostics = {
        "time_s": np.asarray(result.times_s, dtype=float),
        "accepted_dt_s": np.asarray(result.accepted_dt_s, dtype=float),
        "max_gap_field_change_fraction": np.asarray(
            result.max_gap_field_change_fraction, dtype=float
        ),
    }
    diagnostics.update(
        {
            f"final_{name}": np.asarray(value, dtype=float)
            for name, value in final_eqs.items()
        }
    )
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
        np.savez_compressed(history_path, **history)

    if result.snapshots:
        snapshot_times = np.asarray(sorted(result.snapshots), dtype=float)
        snapshot_V = np.stack(
            [np.asarray(result.snapshots[t], dtype=float) for t in snapshot_times],
            axis=0,
        )
        np.savez_compressed(
            snapshots_path,
            time_s=snapshot_times,
            potential_V=snapshot_V,
        )

    # Publish the manifest last: it is the commit marker for this point store.
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return directory


def load_manifest(directory: str | Path) -> dict[str, Any]:
    """Load point provenance/status without loading large numerical arrays."""

    directory = Path(directory)
    return json.loads((directory / "manifest.json").read_text(encoding="utf-8"))


def stored_world_point_is_reusable(
    directory: str | Path,
    point: WorldRPCSpec,
    recording_policy: RecordingPolicy,
) -> bool:
    """Return whether a stored WorldRPC point safely satisfies a new request.

    This is intentionally only the point-level part of resume validation. The
    campaign layer must separately require matching implementation revision,
    numerical policy and stop policy before reusing any point.
    """

    if not isinstance(point, WorldRPCSpec):
        return False

    directory = Path(directory)
    manifest_path = directory / "manifest.json"
    final_path = directory / "final_state.npz"
    diagnostics_path = directory / "diagnostics.npz"
    history_path = directory / "history.npz"
    snapshots_path = directory / "snapshots.npz"
    if not manifest_path.exists() or not final_path.exists() or not diagnostics_path.exists():
        return False

    try:
        manifest = load_manifest(directory)
        point_manifest = manifest["point"]
        execution = manifest["execution"]
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return False

    if manifest.get("schema_version") != SCHEMA_VERSION:
        return False
    if point_manifest.get("type") != "WorldRPCSpec":
        return False
    if not bool(execution.get("completed")):
        return False
    if execution.get("initial_state_source") != "model_default":
        return False
    if point_manifest.get("physical_fingerprint") != world_point_physical_fingerprint(point):
        return False
    if execution.get("recording_policy") != _jsonable(asdict(recording_policy)):
        return False

    history_keys: set[str] = set()
    if history_path.exists():
        try:
            with np.load(history_path, allow_pickle=False) as history:
                history_keys = set(history.files)
        except (OSError, ValueError):
            return False

    required_history = {
        name
        for enabled, name in (
            (recording_policy.record_potential_history, "potential_V"),
            (recording_policy.record_gap_field_history, "gap_effective_fields_V_m"),
            (recording_policy.record_current_density_history, "gap_current_density_A_cm2"),
        )
        if enabled
    }
    if not required_history <= history_keys:
        return False

    try:
        with np.load(diagnostics_path, allow_pickle=False) as diagnostics:
            diagnostic_keys = set(diagnostics.files)
    except (OSError, ValueError):
        return False
    if (
        recording_policy.record_stationary_residual_history
        and "stationary_residual_inf_A" not in diagnostic_keys
    ):
        return False

    if recording_policy.snapshot_times_s:
        if not snapshots_path.exists():
            return False
        try:
            with np.load(snapshots_path, allow_pickle=False) as snapshots:
                stored_times = np.asarray(snapshots["time_s"], dtype=float)
        except (OSError, ValueError, KeyError):
            return False
        for requested in recording_policy.snapshot_times_s:
            if not np.any(np.isclose(stored_times, requested, rtol=0.0, atol=1e-12)):
                return False

    return True
