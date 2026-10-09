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


def load_stored_region(directory: str | Path) -> StoredRegionResult:
    directory = Path(directory)
    manifest = json.loads(
        (directory / "region_manifest.json").read_text(encoding="utf-8")
    )
    points = tuple(
        load_stored_point(directory / "points" / str(point_id))
        for point_id in manifest["point_order"]
    )
    return StoredRegionResult(
        directory=directory,
        manifest=manifest,
        points=points,
    )
