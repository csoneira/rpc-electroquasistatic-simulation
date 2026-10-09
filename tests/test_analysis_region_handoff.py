from __future__ import annotations

import json

import pytest

from mrpc_analysis.store import load_stored_region


def test_analysis_rejects_incomplete_region_by_default(tmp_path):
    manifest = {
        "schema_version": 1,
        "region_id": "partial",
        "point_order": [],
        "execution": {
            "status": "running",
            "completed_point_ids": [],
            "completed_points": 0,
            "total_points": 2,
        },
    }
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="analysis requires a completed campaign"):
        load_stored_region(tmp_path)

    diagnostic = load_stored_region(tmp_path, require_complete=False)
    assert diagnostic.manifest["execution"]["status"] == "running"
    assert diagnostic.points == ()
