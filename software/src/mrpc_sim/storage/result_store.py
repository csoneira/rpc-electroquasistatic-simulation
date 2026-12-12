from __future__ import annotations

"""Persistence of primitive simulation outputs, separate from scientific analysis.

A completed point is written immediately in a stable raw layout so large
phase-space proposals do not need to retain every model/result in memory. This
module does not compute study metrics or plots.
"""

from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import shutil
import tempfile
from typing import Any
from uuid import uuid4

import numpy as np

from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.storage.fingerprint import (
    resolved_execution_signature, world_point_physical_fingerprint,
)
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.operations import final_operation_scales
from mrpc_sim.shared.results import SimulationResult
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TERMINAL_HISTORY_KEYS, TERMINAL_ID_KEY
from mrpc_sim.shared.storage_contracts import FIXED_EXPERIMENT_STORE_SCHEMA_VERSION
from mrpc_sim.storage.potential_history import load_history_memmap
from mrpc_sim.shared.payload_integrity import point_payload_checksums, verify_point_payloads, sha256_file
from mrpc_sim.shared.atomic_json import atomic_write_json
from mrpc_sim.shared.store_paths import managed_path, region_point_ids, safe_component
from mrpc_sim.shared.execution_identity import verify_point_parent_region
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, interpolate_split_states

SCHEMA_VERSION = FIXED_EXPERIMENT_STORE_SCHEMA_VERSION


def _spec_manifest(spec) -> dict[str, Any]:
    return backend_for_dimension(spec.dimension).point_manifest(spec)


def _stored_domain_matches(point_manifest: dict[str, Any], point: WorldRPCSpec) -> bool:
    """DOMAIN is computational, but different cut regions cannot share results."""
    stored_cfg = point_manifest.get("cfg", {})
    return jsonable(stored_cfg.get("domain")) == jsonable(point.cfg.get("domain"))


def load_final_state_seed(
    directory: str | Path, point: WorldRPCSpec, *, operation_schedule=None
) -> dict[str, Any]:
    """Load a completed 2D point with compatible actual operating conditions."""
    if str(point.dimension).upper() != "2D":
        raise ValueError("final-state seed currently supports 2D only")

    directory = Path(directory)
    manifest_path = directory / "manifest.json"
    state_path = directory / "final_state.npz"
    if not manifest_path.is_file() or not state_path.is_file():
        raise FileNotFoundError(f"missing final-state seed files in {directory}")
    source_manifest_sha256 = sha256_file(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verify_point_parent_region(directory, manifest)
    source_point = manifest.get("point", {})
    if manifest.get("schema_version") not in {2, SCHEMA_VERSION}:
        raise ValueError(f"unsupported final-state seed schema in {directory}")
    verify_point_payloads(directory, manifest, selected={"final_state.npz"})
    if source_point.get("type") != "WorldRPCSpec":
        raise ValueError(f"final-state seed is not a WORLD point: {directory}")
    if not manifest.get("execution", {}).get("completed"):
        raise ValueError(f"final-state seed point is incomplete: {directory}")
    if source_point.get("physical_fingerprint") != world_point_physical_fingerprint(point):
        raise ValueError(
            f"final-state seed does not match the physical point {point.point_id!r}"
        )
    if not _stored_domain_matches(source_point, point):
        raise ValueError("final-state seed uses a different computational DOMAIN")
    execution = manifest.get("execution", {})
    source_scales = final_operation_scales(
        execution.get("operation_schedule"), execution.get("applied_operation_events", ())
    )
    target_scales = final_operation_scales(operation_schedule.as_dict() if operation_schedule else None)
    if (not np.isclose(source_scales[0], target_scales[0], rtol=0.0, atol=1e-12)
            or not np.isclose(source_scales[1] * point.rate_hz_cm2,
                              target_scales[1] * point.rate_hz_cm2, rtol=1e-12, atol=0.0)):
        raise ValueError(
            f"final-state seed operating state does not match target initial conditions: "
            f"source HV/flux scales={source_scales}, target={target_scales}"
        )
    with np.load(state_path, allow_pickle=False) as stored:
        required = {"potential_V", "x_nodes_m", "z_nodes_m"}
        if not required <= set(stored.files):
            raise ValueError(f"final-state seed lacks 2D mesh data: {directory}")
        seed = {key: np.asarray(stored[key], dtype=float).copy() for key in required}
        split_state = SplitVoltageState.from_stored(stored)
    if any(np.any(~np.isfinite(values)) for values in seed.values()):
        raise ValueError(f"final-state seed contains non-finite values: {directory}")
    axes = [seed["x_nodes_m"], seed["z_nodes_m"]]
    if (any(axis.ndim != 1 or len(axis) < 2 or np.any(np.diff(axis) <= 0) for axis in axes)
            or seed["potential_V"].shape != (axes[0].size * axes[1].size,)):
        raise ValueError("final-state seed mesh/potential shapes are incompatible")
    if sha256_file(manifest_path) != source_manifest_sha256:
        raise RuntimeError("final-state seed changed while loading")
    seed["provenance"] = {
        "method": "exact",
        "source_points": [{
            "point_id": source_point.get("point_id", directory.name),
            "directory": str(directory.resolve()),
            "manifest_sha256": source_manifest_sha256,
            "simulation_input_digest": manifest.get("simulation_input_digest"),
            "nominal_rate_Hz_cm2": float(point.rate_hz_cm2),
            "hv_scale": source_scales[0],
            "flux_scale": source_scales[1],
            "weight": 1.0,
        }],
        "target_initial_hv_scale": target_scales[0],
        "target_initial_flux_scale": target_scales[1],
        "potential_representation": "split" if split_state is not None else "absolute",
    }
    if split_state is not None:
        seed["split_state"] = split_state
    return seed


def load_final_state_seed_for_point(
    run_directory: str | Path, point: WorldRPCSpec, *, operation_schedule=None
) -> dict[str, Any]:
    """Load an exact seed or interpolate matching endpoint seeds in log-rate."""

    run_directory = Path(run_directory)
    safe_component(point.point_id, "point ID")
    region_path = managed_path(run_directory, "region_manifest.json")
    points_directory = managed_path(run_directory, "points")
    if region_path.is_file():
        region = json.loads(region_path.read_text(encoding="utf-8"))
        if region.get("execution", {}).get("status") != "completed":
            raise ValueError("final-state seed run is not complete")
        declared_ids = region_point_ids(region)
        candidate_directories = [
            managed_path(points_directory, point_id) for point_id in declared_ids
        ]
    else:
        # Standalone historical endpoint stores have no campaign marker.
        # Bound points still require their parent identity in the loader.
        declared_ids = None
        candidate_directories = sorted(points_directory.iterdir())
    source_point_dir = managed_path(points_directory, point.point_id)
    if ((declared_ids is None or point.point_id in declared_ids)
            and managed_path(source_point_dir, "manifest.json").is_file()):
        source_manifest = json.loads(
            (source_point_dir / "manifest.json").read_text(encoding="utf-8")
        )
        if source_manifest.get("point", {}).get(
            "physical_fingerprint"
        ) == world_point_physical_fingerprint(point):
            return load_final_state_seed(source_point_dir, point, operation_schedule=operation_schedule)

    if point.rate_hz_cm2 <= 0.0:
        raise ValueError("log-rate initial-state interpolation requires positive rates")
    point_setup_id = point.point_id.rsplit("__p", 1)[0]
    candidates: list[tuple[float, Path]] = []
    for candidate_dir in candidate_directories:
        if not candidate_dir.is_dir() or not candidate_dir.name.startswith(
            point_setup_id + "__p"
        ):
            continue
        candidate_dir = managed_path(points_directory, candidate_dir.name)
        manifest_path = managed_path(candidate_dir, "manifest.json")
        if not manifest_path.is_file():
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        candidate_manifest = manifest.get("point", {})
        if candidate_manifest.get("type") != "WorldRPCSpec":
            continue
        candidate_rate = float(candidate_manifest.get("rate_hz_cm2", 0.0))
        if not np.isfinite(candidate_rate) or candidate_rate <= 0.0:
            continue
        candidate_point = replace(point, rate_hz_cm2=candidate_rate)
        if candidate_manifest.get("physical_fingerprint") != world_point_physical_fingerprint(
            candidate_point
        ):
            continue
        candidates.append((candidate_rate, candidate_dir))

    candidates.sort(key=lambda item: item[0])
    if len({rate for rate, _ in candidates}) != len(candidates):
        raise ValueError("ambiguous final-state seed: duplicate nominal rates")
    def load_candidate(rate, directory):
        return load_final_state_seed(directory, replace(point, rate_hz_cm2=rate),
                                     operation_schedule=operation_schedule)

    exact = [(rate, directory) for rate, directory in candidates if rate == point.rate_hz_cm2]
    if exact:
        return load_candidate(*exact[0])
    lower = [(rate, seed) for rate, seed in candidates if rate < point.rate_hz_cm2]
    upper = [(rate, seed) for rate, seed in candidates if rate > point.rate_hz_cm2]
    if not lower or not upper:
        raise ValueError(
            f"no matching seed rates bracket {point.rate_hz_cm2:g} Hz/cm² "
            f"for point {point.point_id!r} in {run_directory}"
        )
    low_rate, low_path = lower[-1]
    high_rate, high_path = upper[0]
    low_seed = load_candidate(low_rate, low_path)
    high_seed = load_candidate(high_rate, high_path)
    for key in ("x_nodes_m", "z_nodes_m"):
        if low_seed[key].shape != high_seed[key].shape or not np.allclose(
            low_seed[key], high_seed[key], rtol=0.0, atol=1e-12
        ):
            raise ValueError("rate-scan endpoint seeds use different 2D meshes")
    fraction = (np.log(point.rate_hz_cm2) - np.log(low_rate)) / (
        np.log(high_rate) - np.log(low_rate)
    )
    provenance = {
        **low_seed["provenance"],
        "method": "log_rate_interpolation",
        "source_points": [
            {**low_seed["provenance"]["source_points"][0], "weight": float(1.0 - fraction)},
            {**high_seed["provenance"]["source_points"][0], "weight": float(fraction)},
        ],
    }
    split_state = None
    if "split_state" in low_seed or "split_state" in high_seed:
        low = low_seed.get("split_state") or SplitVoltageState.from_reference(low_seed["potential_V"])
        high = high_seed.get("split_state") or SplitVoltageState.from_reference(high_seed["potential_V"])
        split_state = interpolate_split_states(low, high, fraction)
        provenance["potential_representation"] = "split"
    return {
        "provenance": provenance,
        **({"split_state": split_state} if split_state is not None else {}),
        "potential_V": (
            split_state.rounded_potential_V() if split_state is not None else
            (1.0 - fraction) * low_seed["potential_V"] + fraction * high_seed["potential_V"]
        ),
        "x_nodes_m": low_seed["x_nodes_m"],
        "z_nodes_m": low_seed["z_nodes_m"],
    }


def save_point_result(result: SimulationResult, directory: str | Path, *,
                      proposal_execution_identity: str | None = None) -> Path:
    """Persist one completed/incomplete point without introducing analysis choices.

    Write a complete sibling store before replacing the old directory. A
    previous committed point remains readable after any staging failure. A
    backup sibling can be recovered after interruption between publication
    renames with :func:`recover_interrupted_point_publication`.
    """

    producing_digest = result.simulation_input_digest
    if producing_digest is not None and producing_digest != simulation_code_digest():
        raise RuntimeError("simulation inputs changed since execution; refusing to mislabel the result")
    producing_signature = result.resolved_execution_signature
    if producing_signature is not None and producing_signature != resolved_execution_signature(result.spec, result.model):
        raise RuntimeError("resolved configuration changed since execution; refusing to mislabel the result")
    directory = Path(directory)
    if directory.is_symlink():
        raise ValueError(f"point store must not be a symbolic link: {directory}")
    for name in ("manifest.json", "final_state.npz", "diagnostics.npz",
                 "history.npz", "snapshots.npz", "checkpoint.json"):
        managed_path(directory, name)
    if directory.exists():
        allowed = {"manifest.json", "final_state.npz", "diagnostics.npz",
                   "history.npz", "snapshots.npz", "checkpoint.json"}
        unexpected = {path.name for path in directory.iterdir()} - allowed
        if unexpected:
            raise ValueError(f"point store contains unmanaged entries: {sorted(unexpected)}")
    directory.parent.mkdir(parents=True, exist_ok=True)
    if _publication_backups(directory):
        raise RuntimeError("unresolved point publication backup; recover or inspect before writing")
    stage = Path(tempfile.mkdtemp(prefix=f".{directory.name}.stage-", dir=directory.parent))
    try:
        _write_staged_point_result(result, stage, proposal_execution_identity)
        backup = directory.parent / f".{directory.name}.backup-{uuid4().hex}"
        if directory.exists():
            os.replace(directory, backup)
            try:
                os.replace(stage, directory)
            except BaseException:
                # The backup remains available even if rollback itself fails.
                os.replace(backup, directory)
                raise
            shutil.rmtree(backup)
        else:
            os.replace(stage, directory)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return directory


def recover_interrupted_point_publication(directory: str | Path) -> Path:
    """Restore a backup left when publication stopped between directory renames.

    Call only while holding the proposal writer lock, with no active writer.
    A present point directory is never overwritten by recovery.
    """
    directory = Path(directory)
    if directory.exists() or directory.is_symlink():
        raise RuntimeError("point directory already exists; refusing backup recovery")
    backups = _publication_backups(directory)
    if len(backups) != 1 or backups[0].is_symlink() or not backups[0].is_dir():
        raise RuntimeError("expected exactly one regular point publication backup")
    backup = backups[0]
    for name in ("manifest.json", "final_state.npz", "diagnostics.npz",
                 "history.npz", "snapshots.npz", "checkpoint.json"):
        managed_path(backup, name)
    manifest_path = backup / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verify_point_payloads(backup, manifest)
    os.replace(backup, directory)
    return directory


def _publication_backups(directory: Path) -> list[Path]:
    if not directory.parent.is_dir():
        return []
    prefix = f".{directory.name}.backup-"
    return [path for path in directory.parent.iterdir() if path.name.startswith(prefix)]


def _write_staged_point_result(result: SimulationResult, directory: Path,
                               proposal_execution_identity: str | None) -> None:
    producing_digest = result.simulation_input_digest
    history_path = directory / "history.npz"
    history_compressed = bool(
        getattr(result.spec, "cfg", {}).get("storage", {}).get(
            "history_compressed", True
        )
    )
    snapshots_path = directory / "snapshots.npz"
    checkpoint_path = directory / "checkpoint.json"

    backend = backend_for_dimension(result.spec.dimension)
    spatial_arrays = backend.primitive_spatial_arrays(result.model)

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "simulation_input_digest": producing_digest,
        "execution_environment": jsonable(result.execution_environment),
        "point": _spec_manifest(result.spec),
        "execution": {
            "completed": bool(result.completed),
            "stop_reason": result.stop_reason,
            "effective_solver_settings": jsonable(result.effective_solver_settings),
            "end_time_s": float(result.end_time_s),
            "supersteps": int(result.supersteps),
            "step3_status": result.step3_status,
            "initial_state_source": result.initial_state_source,
            "initial_seed_provenance": jsonable(result.initial_seed_provenance),
            "recording_policy": jsonable(asdict(result.recording_policy)),
            "history_compressed": history_compressed,
            "operation_schedule": (
                result.operation_schedule.as_dict()
                if result.operation_schedule is not None
                else None
            ),
            "applied_operation_events": jsonable(
                list(result.applied_operation_events)
            ),
            "resume_checkpoint": jsonable(result.resume_checkpoint),
        },
    }

    if proposal_execution_identity is not None:
        manifest["proposal_execution_identity"] = proposal_execution_identity

    final_state = {"potential_V": np.asarray(result.V, dtype=float)}
    if result.potential_reference_V is not None:
        final_state["potential_reference_V"] = result.potential_reference_V
        final_state["potential_correction_V"] = result.potential_correction_V
    final_state.update(spatial_arrays)
    np.savez_compressed(directory / "final_state.npz", **final_state)

    diagnostics = {
        "time_s": np.asarray(result.times_s, dtype=float),
        "accepted_dt_s": np.asarray(result.accepted_dt_s, dtype=float),
        "max_gap_field_change_fraction": np.asarray(
            result.max_gap_field_change_fraction, dtype=float
        ),
    }
    if result.recording_policy.record_terminal_reaction_history:
        history = result.terminal_reaction_history
        if history is None or not TERMINAL_HISTORY_KEYS <= history.keys():
            raise ValueError("requested terminal reaction history is missing")
        diagnostics.update({name: history[name] for name in TERMINAL_HISTORY_KEYS})
        if TERMINAL_ID_KEY in history:
            diagnostics[TERMINAL_ID_KEY] = history[TERMINAL_ID_KEY]
    np.savez_compressed(directory / "diagnostics.npz", **diagnostics)

    history = {}
    if result.potential_history_V is not None:
        history["potential_V"] = np.asarray(result.potential_history_V, dtype=float)
    if result.stability_correction_history_V is not None:
        history["stability_correction_V"] = np.asarray(
            result.stability_correction_history_V, dtype=float
        )
    if history:
        history["time_s"] = np.asarray(result.times_s, dtype=float)
        save_history = np.savez_compressed if history_compressed else np.savez
        save_history(history_path, **history)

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

    if result.resume_checkpoint is not None:
        checkpoint_path.write_text(
            json.dumps(jsonable(result.resume_checkpoint), indent=2, sort_keys=True),
            encoding="utf-8",
        )

    # Publish the checksum-bearing commit marker atomically, after payloads.
    manifest["payload_sha256"] = point_payload_checksums(directory)
    atomic_write_json(directory / "manifest.json", manifest)


def load_manifest(directory: str | Path) -> dict[str, Any]:
    """Load point provenance/status without loading large numerical arrays."""

    directory = Path(directory)
    return json.loads((directory / "manifest.json").read_text(encoding="utf-8"))


def stored_world_point_is_reusable(
    directory: str | Path,
    point: WorldRPCSpec,
    recording_policy: RecordingPolicy,
    operation_schedule=None,
) -> bool:
    """Return whether a stored WorldRPC point safely satisfies a new request.

    This is intentionally only the point-level part of resume validation. The
    proposal run must separately require matching implementation revision,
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
        verify_point_payloads(directory, manifest)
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
    if not _stored_domain_matches(point_manifest, point):
        return False
    if execution.get("recording_policy") != jsonable(asdict(recording_policy)):
        return False
    expected_operations = (
        operation_schedule.as_dict() if operation_schedule is not None else None
    )
    if execution.get("operation_schedule") != expected_operations:
        return False

    try:
        with np.load(final_path, allow_pickle=False) as final:
            potential = np.asarray(final["potential_V"], dtype=float)
            axes = [np.asarray(final[f"{axis}_nodes_m"], dtype=float)
                    for axis in ("xyz" if point.dimension.upper() == "3D" else "xz")]
            if (potential.ndim != 1 or not np.all(np.isfinite(potential))
                    or any(axis.ndim != 1 or axis.size < 2
                           or not np.all(np.isfinite(axis))
                           or np.any(np.diff(axis) <= 0) for axis in axes)
                    or potential.size != np.prod([axis.size for axis in axes])):
                return False
    except (OSError, ValueError, KeyError, TypeError):
        return False

    history_keys: set[str] = set()
    if history_path.exists():
        try:
            with np.load(history_path, allow_pickle=False) as history:
                history_keys = set(history.files)
        except (OSError, ValueError):
            return False

    requires_potential_history = any(
        (
            recording_policy.record_potential_history,
            recording_policy.record_gap_field_history,
            recording_policy.record_current_density_history,
            recording_policy.record_stationary_residual_history,
        )
    )
    required_history = {"potential_V"} if requires_potential_history else set()
    if not required_history <= history_keys:
        return False

    try:
        with np.load(diagnostics_path, allow_pickle=False) as diagnostics:
            diagnostic_keys = set(diagnostics.files)
    except (OSError, ValueError):
        return False
    if not {"time_s", "accepted_dt_s", "max_gap_field_change_fraction"} <= diagnostic_keys:
        return False

    if recording_policy.record_terminal_reaction_history and not TERMINAL_HISTORY_KEYS <= diagnostic_keys:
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


def load_wall_clock_resume_state(
    directory: str | Path,
    point: WorldRPCSpec,
    recording_policy: RecordingPolicy,
    operation_schedule=None,
) -> dict[str, Any] | None:
    """Load a candidate wall-clock checkpoint, including its original mesh.

    The transient driver checks the persisted coordinates against the actual
    reconstructed model before restoring the state; no second model is built.
    """

    if not isinstance(point, WorldRPCSpec):
        return None
    directory = Path(directory)
    manifest_path = directory / "manifest.json"
    checkpoint_path = directory / "checkpoint.json"
    final_path = directory / "final_state.npz"
    diagnostics_path = directory / "diagnostics.npz"
    if not all(path.is_file() for path in (manifest_path, checkpoint_path, final_path, diagnostics_path)):
        return None
    try:
        manifest = load_manifest(directory)
        verify_point_payloads(directory, manifest)
        execution = manifest["execution"]
        point_manifest = manifest["point"]
        controller = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != SCHEMA_VERSION:
            return None
        if manifest.get("simulation_input_digest") != simulation_code_digest():
            return None
        if execution.get("completed") or execution.get("stop_reason") != "wall_clock_limit_reached":
            return None
        if not isinstance(controller, dict) or execution.get("resume_checkpoint") != controller:
            return None
        if (controller.get("initial_state_source") != execution.get("initial_state_source")
                or controller.get("initial_seed_provenance") != execution.get("initial_seed_provenance")
                or controller.get("applied_operation_events") != execution.get("applied_operation_events")):
            return None
        if controller.get("version") not in {1, 2, 3}:
            return None
        if point_manifest.get("physical_fingerprint") != world_point_physical_fingerprint(point):
            return None
        if not _stored_domain_matches(point_manifest, point):
            return None
        if execution.get("recording_policy") != jsonable(asdict(recording_policy)):
            return None
        expected_operations = operation_schedule.as_dict() if operation_schedule else None
        if execution.get("operation_schedule") != expected_operations:
            return None
        with np.load(final_path, allow_pickle=False) as stored:
            potential = np.asarray(stored["potential_V"], dtype=float)
            axes = ("x", "y", "z") if str(point.dimension).upper() == "3D" else ("x", "z")
            mesh_nodes = {
                f"{axis}_nodes_m": np.asarray(stored[f"{axis}_nodes_m"], dtype=float)
                for axis in axes
            }
            split = {key: np.asarray(stored[key], dtype=float)
                     for key in ("potential_reference_V", "potential_correction_V")} if controller["version"] in {2, 3} else {}
        with np.load(diagnostics_path, allow_pickle=False) as stored:
            diagnostics = {key: np.asarray(stored[key]).copy() for key in stored.files}
        times = np.asarray(diagnostics["time_s"], dtype=float)
        dts = np.asarray(diagnostics["accepted_dt_s"], dtype=float)
        changes = np.asarray(diagnostics["max_gap_field_change_fraction"], dtype=float)
        checkpoint_time = float(controller["time_s"])
        if (times.ndim != 1 or dts.shape != times.shape or changes.shape != times.shape
                or not len(times) or not np.all(np.isfinite(times))
                or not np.all(np.isfinite(dts)) or not np.all(np.isfinite(changes))
                or not np.isfinite(checkpoint_time)
                or not np.isclose(times[-1], checkpoint_time, rtol=0.0, atol=1e-12)
                or not np.isclose(float(execution["end_time_s"]), checkpoint_time, rtol=0.0, atol=1e-12)
                or int(controller["accepted_steps"]) != int(execution["supersteps"])
                or int(controller["accepted_steps"]) != int(np.count_nonzero(dts > 0.0))
                or not np.isfinite(float(controller["next_dt_s"]))
                or float(controller["next_dt_s"]) <= 0.0):
            return None
        history_path = directory / "history.npz"
        potential_history = None
        stability_history = None
        if history_path.is_file():
            if point.cfg.get("storage", {}).get("potential_history_buffer") == "disk":
                potential_history = load_history_memmap(history_path)
                if controller["version"] == 3:
                    stability_history = load_history_memmap(history_path, "stability_correction_V")
            else:
                with np.load(history_path, allow_pickle=False) as stored:
                    if "potential_V" in stored:
                        potential_history = stored["potential_V"]
                    if controller["version"] == 3:
                        stability_history = stored["stability_correction_V"]
        if controller["version"] == 3 and stability_history is None:
            return None
        snapshots_path = directory / "snapshots.npz"
        snapshots: dict[float, np.ndarray] = {}
        if snapshots_path.is_file():
            with np.load(snapshots_path, allow_pickle=False) as stored:
                snapshot_times = np.asarray(stored["time_s"], dtype=float)
                snapshot_values = np.asarray(stored["potential_V"], dtype=float)
            snapshots = {
                float(time_s): snapshot_values[index].copy()
                for index, time_s in enumerate(snapshot_times)
            }
        return {
            **split,
            "controller": controller,
            "mesh_nodes": mesh_nodes,
            "potential_V": potential,
            "times_s": diagnostics["time_s"],
            "accepted_dt_s": diagnostics["accepted_dt_s"],
            "max_gap_field_change_fraction": diagnostics[
                "max_gap_field_change_fraction"
            ],
            "potential_history_V": potential_history,
            "stability_correction_history_V": stability_history,
            "terminal_reaction_history": {key: diagnostics[key] for key in TERMINAL_HISTORY_KEYS | {TERMINAL_ID_KEY} if key in diagnostics},
            "snapshots": snapshots,
        }
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None
