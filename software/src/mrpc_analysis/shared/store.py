from __future__ import annotations

"""Analysis-side access to persisted primitive phase-space results.

This module reads the raw store produced by :mod:`mrpc_sim.storage.result_store` without
rebuilding or advancing the simulator. Scientific reductions/plots can therefore
operate entirely downstream of a completed proposal run.
"""

from dataclasses import dataclass
import json
import warnings
from pathlib import Path
from typing import Mapping

import numpy as np

from mrpc_sim.shared.storage_contracts import (
    PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION,
    SUPPORTED_FIXED_EXPERIMENT_STORE_SCHEMA_VERSIONS,
)


from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.shared.execution_identity import verify_point_parent_region
from mrpc_sim.shared.store_paths import managed_path, region_point_ids
from .provenance import analysis_implementation_digest
from mrpc_sim.storage.timing_log import simulation_code_digest


STORE_SCHEMA_VERSION = PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION
POINT_STORE_SCHEMA_VERSIONS = SUPPORTED_FIXED_EXPERIMENT_STORE_SCHEMA_VERSIONS


@dataclass(frozen=True)
class StoredPointResult:
    directory: Path
    manifest: Mapping[str, object]
    final_state: Mapping[str, np.ndarray]
    derived_state: Mapping[str, np.ndarray]
    diagnostics: Mapping[str, np.ndarray]
    history: Mapping[str, np.ndarray] | None
    derived_history: Mapping[str, np.ndarray] | None
    snapshots: Mapping[str, np.ndarray] | None

    @property
    def point_id(self) -> str:
        return str(self.manifest["point"]["point_id"])

    @property
    def completed(self) -> bool:
        return bool(self.manifest["execution"]["completed"])

    @property
    def stop_reason(self) -> str:
        return str(self.manifest["execution"]["stop_reason"])


@dataclass(frozen=True)
class StoredRegionResult:
    directory: Path
    manifest: Mapping[str, object]
    points: tuple[StoredPointResult, ...]

    def by_id(self) -> Mapping[str, StoredPointResult]:
        return {point.point_id: point for point in self.points}


def fixed_experiment_ids_for_dimension(
    run_directory: str | Path, dimension: str
) -> frozenset[str]:
    """Return fixed-experiment IDs for one dimension from a proposal run."""
    manifest_path = Path(run_directory) / "region_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    experiments = manifest.get("fixed_experiments", {})
    if not isinstance(experiments, Mapping) or not experiments:
        raise RuntimeError("proposal-run manifest has no fixed_experiments")
    return frozenset(
        str(experiment_id)
        for experiment_id, entry in experiments.items()
        if str(entry.get("computational_dimension", "2D")).upper()
        == str(dimension).upper()
    )


def _load_npz(
    path: Path, keys: set[str] | frozenset[str] | None = None
) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as source:
        selected = source.files if keys is None else sorted(keys)
        missing = set(selected) - set(source.files)
        if missing:
            raise KeyError(f"{path.name} does not contain requested array(s): {sorted(missing)}")
        return {key: np.asarray(source[key]) for key in selected}


def stored_point_uses_split(directory: str | Path, manifest: Mapping) -> bool:
    """Identify a split store from its configuration, execution, or array names.

    Inspect only archive member names, not large potential vectors. Treat an
    incomplete pair as split too: it cannot authorize ordinary analysis.
    """
    point = manifest.get("point", {})
    configured_solver = point.get("cfg", {}).get(
        f"temporal{str(point.get('dimension', '2D')).lower()}", {}
    ).get("newton", {})
    if (
        (manifest.get("execution", {}).get("effective_solver_settings") or {}).get(
            "potential_representation") == "split"
        or configured_solver.get("potential_representation") == "split"
    ):
        return True
    with np.load(Path(directory) / "final_state.npz", allow_pickle=False) as raw:
        return bool({"potential_reference_V", "potential_correction_V"} & set(raw.files))


def require_ordinary_history(directory: str | Path, manifest: Mapping) -> None:
    """Refuse quantitative temporal fields from a rounded split store."""
    if stored_point_uses_split(directory, manifest):
        raise ValueError(
            f"{directory}: quantitative history/snapshot analysis requires "
            "ordinary potentials; authoritative split history was not retained"
        )


def load_stored_point(
    directory: str | Path,
    *,
    final_state_fields: set[str] | frozenset[str] | None = None,
    history_fields: set[str] | frozenset[str] | None = None,
    load_history: bool = True,
    load_snapshots: bool = True,
) -> StoredPointResult:
    """Load one point, optionally reading only selected potentially large arrays.

    Defaults preserve the original full-load behavior. For compressed NPZ,
    selected members are decompressed independently, avoiding allocations for
    unrelated arrays in the same archive.
    """
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    schema_version = manifest.get("schema_version")
    if schema_version not in POINT_STORE_SCHEMA_VERSIONS:
        raise RuntimeError(
            f"unsupported point-store schema {schema_version!r}; "
            f"supported point schemas are {sorted(POINT_STORE_SCHEMA_VERSIONS)}"
        )
    verify_point_parent_region(directory, manifest)
    selected_payloads = {"final_state.npz", "diagnostics.npz"}
    if load_history:
        selected_payloads.add("history.npz")
    if load_snapshots:
        selected_payloads.add("snapshots.npz")
    verify_point_payloads(directory, manifest, selected=selected_payloads)
    final_state = _load_npz(directory / "final_state.npz", final_state_fields)
    raw_diagnostics = _load_npz(directory / "diagnostics.npz")
    analysis_directory = (
        directory.parent.parent / "analysis" / "common" / "points" / directory.name
    )
    # A derived file is valid only for the precise raw point commit marker.
    # Older, unlinked or partially replaced products are not silently reused.
    analysis_manifest_path = analysis_directory / "manifest.json"
    valid_derived = False
    if analysis_manifest_path.is_file():
        try:
            analysis_manifest = json.loads(analysis_manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            analysis_manifest = None
        if not isinstance(analysis_manifest, dict):
            analysis_manifest = {}
        provenance = analysis_manifest.get("input_provenance")
        valid_derived = (
            analysis_manifest.get("schema_version") == 7
            and analysis_manifest.get("analysis_implementation_digest") == analysis_implementation_digest()
            and isinstance(provenance, dict)
            and provenance.get("analysis_simulation_input_digest") == simulation_code_digest()
            and analysis_manifest.get("source_manifest_sha256") == sha256_file(directory / "manifest.json")
        )
        # Older split-run analysis used only the rounded companion state.
        # Raw provenance alone does not make those electrical products valid.
        split_run = stored_point_uses_split(directory, manifest)
        if split_run and (
            analysis_manifest.get("electrical_diagnostic_method") != "edge_differences_of_split_potentials"
            or analysis_manifest.get("schema_version", 0) < 6
        ):
            # Schema 5 preserved final precision but still derived rounded
            # histories. Require regeneration, never silently reuse them.
            valid_derived = False
    if not valid_derived and (analysis_directory / "derived_state.npz").is_file():
        warnings.warn(f"stale or unverified derived products for {directory.name}; rerun common analysis",
                      RuntimeWarning, stacklevel=2)
    if valid_derived:
        checksums = analysis_manifest.get("derived_payload_sha256", {})
        allowed = {"derived_state.npz", "diagnostics.npz", "derived_history.npz"}
        present = {name for name in allowed if (analysis_directory / name).is_file()}
        if (not isinstance(checksums, dict) or set(checksums) != present
                or not {"derived_state.npz", "diagnostics.npz"} <= present):
            raise ValueError("derived payload inventory differs from manifest")
        for name in sorted(present):
            if name == "derived_history.npz" and not load_history:
                continue
            if sha256_file(analysis_directory / name) != checksums[name]:
                raise ValueError(f"derived payload checksum mismatch: {name}")
    derived_state = _load_npz(analysis_directory / "derived_state.npz") if valid_derived else {}
    derived_diagnostics = _load_npz(analysis_directory / "diagnostics.npz") if valid_derived else {}
    if schema_version == 1:
        # Read older raw point stores while keeping their derived arrays
        # separate in the current analysis-facing object model.
        from .derived_point import DERIVED_STATE_KEYS

        legacy_derived_state = {
            key: value
            for key, value in final_state.items()
            if key in DERIVED_STATE_KEYS
        }
        if not derived_state:
            derived_state = legacy_derived_state
        final_state = {
            key: value
            for key, value in final_state.items()
            if key not in DERIVED_STATE_KEYS
        }
        legacy_derived_diagnostics = {
            key: value
            for key, value in raw_diagnostics.items()
            if key.startswith("final_") or key == "stationary_residual_inf_A"
        }
        if not derived_diagnostics:
            derived_diagnostics = legacy_derived_diagnostics
        raw_diagnostics = {
            key: value
            for key, value in raw_diagnostics.items()
            if key not in legacy_derived_diagnostics
        }
    diagnostics = {**raw_diagnostics, **derived_diagnostics}
    history_path = directory / "history.npz"
    snapshots_path = directory / "snapshots.npz"
    derived_history_path = analysis_directory / "derived_history.npz"
    derived_history = (
        _load_npz(derived_history_path)
        if valid_derived and load_history and derived_history_path.is_file()
        else None
    )
    history = (
        _load_npz(history_path, history_fields)
        if load_history and history_path.exists()
        else None
    )
    if schema_version == 1 and history is not None:
        derived_names = {"gap_effective_fields_V_m", "gap_current_density_A_cm2"}
        legacy_derived_history = {
            key: value for key, value in history.items() if key in derived_names
        }
        if derived_history is None and legacy_derived_history:
            derived_history = legacy_derived_history
        history = {key: value for key, value in history.items() if key not in derived_names}
    return StoredPointResult(
        directory=directory,
        manifest=manifest,
        final_state=final_state,
        derived_state=derived_state,
        diagnostics=diagnostics,
        history=history,
        derived_history=derived_history,
        snapshots=(
            _load_npz(snapshots_path)
            if load_snapshots and snapshots_path.exists()
            else None
        ),
    )


def load_stored_region(
    directory: str | Path,
    *,
    require_complete: bool = True,
    point_ids: set[str] | frozenset[str] | None = None,
    final_state_fields: set[str] | frozenset[str] | None = None,
    history_fields: set[str] | frozenset[str] | None = None,
    load_history: bool = True,
    load_snapshots: bool = True,
) -> StoredRegionResult:
    """Load one persisted phase-space region for downstream analysis.

    By default the handoff is strict: scientific analysis starts only after the
    proposal-run manifest reports ``status == "completed"`` *and* every declared
    point store exists and reports completion. Set ``require_complete=False``
    only for explicit debugging/inspection of a partially executed proposal run;
    this does not run or resume any simulation.
    """

    directory = Path(directory)
    manifest = json.loads(
        (directory / "region_manifest.json").read_text(encoding="utf-8")
    )
    schema_version = manifest.get("schema_version")
    if schema_version != STORE_SCHEMA_VERSION:
        raise RuntimeError(
            f"unsupported region-store schema {schema_version!r}; "
            f"expected {STORE_SCHEMA_VERSION}"
        )

    point_order = region_point_ids(manifest)

    execution = manifest.get("execution", {})
    status = str(execution.get("status", "unknown"))
    if require_complete and status != "completed":
        raise RuntimeError(
            f"phase-space region is not complete (status={status!r}); "
            "analysis requires a completed proposal run"
        )

    selected_ids = point_order if point_ids is None else tuple(
        point_id for point_id in point_order if point_id in set(point_ids)
    )
    unknown_ids = set(point_ids or ()) - set(point_order)
    if unknown_ids:
        raise KeyError(f"unknown fixed-experiment point IDs: {sorted(unknown_ids)}")
    if not selected_ids:
        raise ValueError("point_ids selected no fixed experiments")

    points: list[StoredPointResult] = []
    missing: list[str] = []
    incomplete: list[str] = []
    for point_id in selected_ids:
        point_dir = managed_path(directory, "points", point_id)
        if not (point_dir / "manifest.json").exists():
            missing.append(point_id)
            continue
        point = load_stored_point(
            point_dir,
            final_state_fields=final_state_fields,
            history_fields=history_fields,
            load_history=load_history,
            load_snapshots=load_snapshots,
        )
        if point.point_id != point_id:
            raise RuntimeError(
                f"point-store ID mismatch for {point_id!r}: manifest reports "
                f"{point.point_id!r}"
            )
        if not point.completed:
            incomplete.append(point_id)
        points.append(point)

    if require_complete:
        if missing:
            raise RuntimeError(
                "completed region store is missing declared point(s): "
                + ", ".join(missing)
            )
        if incomplete:
            raise RuntimeError(
                "completed region store contains incomplete point(s): "
                + ", ".join(incomplete)
            )
        completed_count = execution.get("completed_points")
        if completed_count is not None and int(completed_count) != len(point_order):
            raise RuntimeError(
                "completed region manifest has inconsistent completed_points: "
                f"{completed_count!r} for {len(point_order)} declared points"
            )
        completed_ids = execution.get("completed_point_ids")
        if completed_ids is not None and [str(x) for x in completed_ids] != list(point_order):
            raise RuntimeError(
                "completed region manifest completed_point_ids does not match point_order"
            )

    return StoredRegionResult(
        directory=directory,
        manifest=manifest,
        points=tuple(points),
    )


def iter_stored_region_points(
    directory: str | Path,
    *,
    require_complete: bool = True,
    point_ids: set[str] | frozenset[str] | None = None,
    final_state_fields: set[str] | frozenset[str] | None = None,
    history_fields: set[str] | frozenset[str] | None = None,
    load_history: bool = True,
    load_snapshots: bool = True,
):
    """Yield stored points one at a time to bound campaign-analysis memory."""

    directory = Path(directory)
    manifest = json.loads((directory / "region_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != STORE_SCHEMA_VERSION:
        raise RuntimeError("unsupported region-store schema")
    order = region_point_ids(manifest)
    selected_ids = order if point_ids is None else tuple(
        point_id for point_id in order if point_id in set(point_ids)
    )
    unknown_ids = set(point_ids or ()) - set(order)
    if unknown_ids:
        raise KeyError(f"unknown fixed-experiment point IDs: {sorted(unknown_ids)}")
    if not selected_ids:
        raise ValueError("point_ids selected no fixed experiments")
    status = str(manifest.get("execution", {}).get("status", "unknown"))
    if require_complete and status != "completed":
        raise RuntimeError(f"phase-space region is not complete (status={status!r})")
    execution = manifest.get("execution", {})
    completed_count = execution.get("completed_points")
    if require_complete and completed_count is not None and int(completed_count) != len(order):
        raise RuntimeError("completed region manifest has inconsistent completed_points")
    completed_ids = execution.get("completed_point_ids")
    if require_complete and completed_ids is not None and [str(x) for x in completed_ids] != list(order):
        raise RuntimeError("completed region manifest completed_point_ids does not match point_order")
    for point_id in selected_ids:
        point_dir = managed_path(directory, "points", point_id)
        if not (point_dir / "manifest.json").is_file():
            if require_complete:
                raise RuntimeError(f"completed region is missing point {point_id!r}")
            continue
        point = load_stored_point(
            point_dir,
            final_state_fields=final_state_fields,
            history_fields=history_fields,
            load_history=load_history,
            load_snapshots=load_snapshots,
        )
        if point.point_id != point_id:
            raise RuntimeError(f"point ID mismatch: expected {point_id!r}, got {point.point_id!r}")
        if require_complete and not point.completed:
            raise RuntimeError(f"completed region contains incomplete point {point_id!r}")
        yield point
