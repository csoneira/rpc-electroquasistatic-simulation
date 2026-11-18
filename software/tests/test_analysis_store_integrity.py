from __future__ import annotations

import json

import numpy as np
import pytest

from mrpc_analysis.shared.store import load_stored_region


def _write_point(root, point_id: str, *, completed: bool = True) -> None:
    directory = root / "points" / point_id
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "point": {"point_id": point_id},
                "execution": {
                    "completed": completed,
                    "stop_reason": "fixed_time_reached" if completed else "safety_horizon_reached",
                },
            }
        ),
        encoding="utf-8",
    )
    np.savez_compressed(directory / "final_state.npz", potential_V=np.array([0.0]))
    np.savez_compressed(directory / "diagnostics.npz", time_s=np.array([0.0]))


def _write_region(root, point_ids, *, status: str = "completed") -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "region_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 6,
                "point_order": list(point_ids),
                "execution": {
                    "status": status,
                    "completed_point_ids": list(point_ids),
                    "completed_points": len(point_ids),
                    "total_points": len(point_ids),
                },
            }
        ),
        encoding="utf-8",
    )


def test_completed_region_requires_every_declared_point(tmp_path):
    _write_region(tmp_path, ["p0", "p1"])
    _write_point(tmp_path, "p0")

    with pytest.raises(RuntimeError, match="missing declared point"):
        load_stored_region(tmp_path)


def test_completed_region_rejects_incomplete_declared_point(tmp_path):
    _write_region(tmp_path, ["p0"])
    _write_point(tmp_path, "p0", completed=False)

    with pytest.raises(RuntimeError, match="incomplete point"):
        load_stored_region(tmp_path)


def test_partial_region_can_be_loaded_explicitly_for_debugging(tmp_path):
    _write_region(tmp_path, ["p0", "p1"], status="running")
    _write_point(tmp_path, "p0")

    stored = load_stored_region(tmp_path, require_complete=False)

    assert [point.point_id for point in stored.points] == ["p0"]
