from __future__ import annotations

"""Analysis-side access to persisted primitive phase-space results.

This module reads the raw store produced by :mod:`mrpc_sim.result_store` without
rebuilding or advancing the simulator. Scientific reductions/plots can therefore
operate entirely downstream of a completed campaign.
"""

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Mapping

import numpy as np


STORE_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class StoredPointResult:
    directory: Path
    manifest: Mapping[str, object]
    final_state: Mapping[str, np.ndarray]
    diagnostics: Mapping[str, np.ndarray]
    history: Mapping[str, np.ndarray] | None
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


def _load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as source:
        return {key: np.asarray(source[key]) for key in source.files}


def load_stored_point(directory: str | Path) -> StoredPointResult:
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    schema_version = manifest.get("schema_version")
    if schema_version != STORE_SCHEMA_VERSION:
        raise RuntimeError(
            f"unsupported point-store schema {schema_version!r}; "
            f"expected {STORE_SCHEMA_VERSION}"
        )
    final_state = _load_npz(directory / "final_state.npz")
    diagnostics = _load_npz(directory / "diagnostics.npz")
    history_path = directory / "history.npz"
    snapshots_path = directory / "snapshots.npz"
    return StoredPointResult(
        directory=directory,
        manifest=manifest,
        final_state=final_state,
        diagnostics=diagnostics,
        history=_load_npz(history_path) if history_path.exists() else None,
        snapshots=_load_npz(snapshots_path) if snapshots_path.exists() else None,
    )


def load_stored_region(
    directory: str | Path,
    *,
    require_complete: bool = True,
) -> StoredRegionResult:
    """Load one persisted phase-space region for downstream analysis.

    By default the handoff is strict: scientific analysis starts only after the
    campaign manifest reports ``status == "completed"`` *and* every declared
    point store exists and reports completion. Set ``require_complete=False``
    only for explicit debugging/inspection of a partially executed campaign;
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

    raw_order = manifest.get("point_order")
    if not isinstance(raw_order, list) or not raw_order:
        raise RuntimeError("region manifest has no non-empty point_order")
    point_order = tuple(str(point_id) for point_id in raw_order)
    if len(set(point_order)) != len(point_order):
        raise RuntimeError("region manifest point_order contains duplicate point IDs")

    execution = manifest.get("execution", {})
    status = str(execution.get("status", "unknown"))
    if require_complete and status != "completed":
        raise RuntimeError(
            f"phase-space region is not complete (status={status!r}); "
            "analysis requires a completed campaign"
        )

    points: list[StoredPointResult] = []
    missing: list[str] = []
    incomplete: list[str] = []
    for point_id in point_order:
        point_dir = directory / "points" / point_id
        if not (point_dir / "manifest.json").exists():
            missing.append(point_id)
            continue
        point = load_stored_point(point_dir)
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
