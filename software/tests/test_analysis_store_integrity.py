from __future__ import annotations

import json

import numpy as np
import pytest

from mrpc_sim.shared.storage_contracts import PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION
from mrpc_analysis.shared.store import (
    iter_stored_region_points,
    load_stored_point,
    load_stored_region,
)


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
                "schema_version": PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION,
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


def test_point_reader_can_skip_history_and_snapshots_and_select_final_fields(tmp_path):
    point_dir = tmp_path / "point"
    point_dir.mkdir()
    (point_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "point": {"point_id": "p0"},
                "execution": {"completed": True, "stop_reason": "complete"},
            }
        ),
        encoding="utf-8",
    )
    np.savez_compressed(
        point_dir / "final_state.npz",
        potential_V=np.array([1.0, 2.0]),
        x_nodes_m=np.array([0.0, 1.0]),
    )
    np.savez_compressed(point_dir / "diagnostics.npz", time_s=np.array([0.0]))
    np.savez_compressed(
        point_dir / "history.npz",
        time_s=np.array([0.0, 1.0]),
        potential_V=np.array([[1.0, 2.0], [2.0, 3.0]]),
    )
    np.savez_compressed(
        point_dir / "snapshots.npz",
        time_s=np.array([1.0]),
        potential_V=np.array([[2.0, 3.0]]),
    )

    stored = load_stored_point(
        point_dir,
        final_state_fields={"potential_V"},
        load_history=False,
        load_snapshots=False,
    )

    assert set(stored.final_state) == {"potential_V"}
    assert stored.history is None
    assert stored.snapshots is None


def test_region_reader_can_select_points_and_iterate_with_history_fields(tmp_path):
    _write_region(tmp_path, ["p0", "p1"])
    for point_id in ("p0", "p1"):
        _write_point(tmp_path, point_id)
        point_dir = tmp_path / "points" / point_id
        np.savez_compressed(
            point_dir / "history.npz",
            time_s=np.array([0.0, 1.0]),
            potential_V=np.array([[0.0], [1.0]]),
        )

    stored = load_stored_region(
        tmp_path,
        point_ids={"p1"},
        load_history=False,
        load_snapshots=False,
    )
    streamed = list(
        iter_stored_region_points(
            tmp_path,
            point_ids={"p1"},
            history_fields={"time_s"},
            load_snapshots=False,
        )
    )

    assert [point.point_id for point in stored.points] == ["p1"]
    assert stored.points[0].history is None
    assert [point.point_id for point in streamed] == ["p1"]
    assert set(streamed[0].history) == {"time_s"}


@pytest.mark.parametrize("kind", ["ordinary", "configured", "effective", "pair", "incomplete"])
def test_ordinary_history_guard_detects_split_even_without_selected_arrays(tmp_path, kind):
    from mrpc_analysis.shared.store import require_ordinary_history, stored_point_uses_split

    manifest = {"point": {"dimension": "2D", "cfg": {}}, "execution": {}}
    arrays = {"potential_V": np.array([2000., 2000.])}
    if kind == "configured":
        manifest["point"]["cfg"]["temporal2d"] = {"newton": {"potential_representation": "split"}}
    elif kind == "effective":
        manifest["execution"]["effective_solver_settings"] = {"potential_representation": "split"}
    elif kind in {"pair", "incomplete"}:
        arrays["potential_reference_V"] = arrays["potential_V"].copy()
        if kind == "pair":
            arrays["potential_correction_V"] = np.array([0., 1e-18])
    np.savez(tmp_path / "final_state.npz", **arrays)
    assert stored_point_uses_split(tmp_path, manifest) == (kind != "ordinary")
    if kind == "ordinary":
        require_ordinary_history(tmp_path, manifest)
    else:
        with pytest.raises(ValueError, match="authoritative split history"):
            require_ordinary_history(tmp_path, manifest)
