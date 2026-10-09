from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_analysis.store import load_stored_region
import mrpc_sim.campaign as campaign_module
from mrpc_sim.campaign import execute_scan_plan_to_store
from mrpc_sim.config import load_config
from mrpc_sim.phase_space import NumericalPolicy
from mrpc_sim.scan_region import ScanRegionPlan
from mrpc_sim.simulation import FixedTimeStop, PhaseSpaceRegion, WorldRPCSpec

ROOT = Path(__file__).resolve().parents[1]


def _tiny_plan() -> ScanRegionPlan:
    cfg = deepcopy(load_config(ROOT / "configs" / "default.json"))
    cfg["geometry"].update(
        {
            "n_gaps": 1,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.7,
            "spacer_width_mm": 0.0,
            "domain_mm": 1.0,
            "aligned_offset_mm": 10.0,
            "stagger_offsets_mm": [10.0],
        }
    )
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    cfg["rate_loading"]["reference_charge"] = {"source": "fixed_pC", "value_pC": 0.0}
    cfg["temporal2d"].setdefault("adaptive_time", {}).update(
        {
            "dt_min_s": 0.001,
            "dt_initial_s": 0.001,
            "dt_max_s": 0.002,
            "growth_factor": 2.0,
            "shrink_factor": 0.5,
            "max_gap_field_change_fraction": 0.05,
            "grow_below_fraction": 0.001,
        }
    )
    point = WorldRPCSpec(
        cfg=cfg,
        point_id="p0001",
        label="tiny/p0001",
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=1.0,
        layout="aligned",
        spacer_shape="disk",
    )
    return ScanRegionPlan(
        scan_id="tiny",
        region=PhaseSpaceRegion("tiny", (point,)),
        physical_coordinates_by_point={
            "p0001": {
                "rate_Hz_cm2": 1.0,
                "rho_ohm_cm": 2.1e10,
                "layout": "aligned",
                "spacer_shape": "disk",
                "gap_mm": 0.25,
                "glass_thickness_mm": 0.7,
                "voltage_per_gap_V": 3000.0,
            }
        },
        numerical_policy=NumericalPolicy(
            mesh=cfg["temporal2d"]["mesh"],
            time_integration=cfg["temporal2d"]["adaptive_time"],
            coupling={"mode": "implicit_newton"},
            solver=cfg["temporal2d"]["newton"],
        ),
        base_config_path=ROOT / "configs" / "default.json",
        stop_policy=FixedTimeStop(0.002),
    )


def test_campaign_persists_final_point_then_hands_off_to_analysis(tmp_path):
    campaign = execute_scan_plan_to_store(_tiny_plan(), tmp_path)
    assert campaign.completed
    assert len(campaign.point_directories) == 1

    point_dir = campaign.point_directories[0]
    assert (tmp_path / "region_manifest.json").exists()
    assert (point_dir / "manifest.json").exists()
    assert (point_dir / "final_state.npz").exists()
    assert (point_dir / "diagnostics.npz").exists()
    assert not (point_dir / "history.npz").exists()
    assert not (point_dir / "snapshots.npz").exists()

    region_manifest = json.loads(
        (tmp_path / "region_manifest.json").read_text(encoding="utf-8")
    )
    assert region_manifest["stop_policy"]["type"] == "FixedTimeStop"
    assert region_manifest["stop_policy"]["end_time_s"] == 0.002
    assert region_manifest["execution"]["status"] == "completed"
    assert region_manifest["execution"]["completed_point_ids"] == ["p0001"]
    assert region_manifest["execution"]["completed_points"] == 1
    assert region_manifest["execution"]["total_points"] == 1

    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["execution"]["completed"] is True
    assert manifest["execution"]["stop_reason"] == "fixed_time_reached"
    assert manifest["execution"]["step3_status"] == "idle"
    assert manifest["execution"]["initial_state_source"] == "model_default"

    stored_region = load_stored_region(tmp_path)
    assert len(stored_region.points) == 1
    stored = stored_region.points[0]
    assert stored.point_id == "p0001"
    assert stored.completed
    assert stored.history is None
    assert stored.snapshots is None
    assert stored.final_state["potential_V"].ndim == 1
    assert stored.final_state["gap_effective_fields_V_m"].shape[0] == 1
    assert (
        stored.final_state["deposition_current_A"].shape
        == stored.final_state["potential_V"].shape
    )


def test_campaign_executes_and_persists_each_point_before_starting_next(tmp_path, monkeypatch):
    plan = _tiny_plan()
    p1 = plan.region.points[0]
    p2 = replace(p1, point_id="p0002", label="tiny/p0002", rate_hz_cm2=2.0)
    two_point_plan = replace(
        plan,
        region=PhaseSpaceRegion("tiny-two", (p1, p2)),
        physical_coordinates_by_point={
            **plan.physical_coordinates_by_point,
            "p0002": {
                **plan.physical_coordinates_by_point["p0001"],
                "rate_Hz_cm2": 2.0,
            },
        },
    )

    events: list[tuple[str, str]] = []

    def fake_execute_point(point, stop_policy, *, recording_policy, progress=None):
        events.append(("execute", point.point_id))
        return SimpleNamespace(
            point_id=point.point_id,
            completed=True,
            stop_reason="fixed_time_reached",
        )

    def fake_save_point_result(result, directory):
        events.append(("persist", result.point_id))
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    monkeypatch.setattr(campaign_module, "execute_point", fake_execute_point)
    monkeypatch.setattr(campaign_module, "save_point_result", fake_save_point_result)

    campaign = campaign_module.execute_scan_plan_to_store(two_point_plan, tmp_path)

    assert campaign.completed
    assert events == [
        ("execute", "p0001"),
        ("persist", "p0001"),
        ("execute", "p0002"),
        ("persist", "p0002"),
    ]
    assert "mrpc_analysis" not in (ROOT / "src" / "mrpc_sim" / "campaign.py").read_text(
        encoding="utf-8"
    )


def test_region_analysis_requires_completed_campaign_by_default(tmp_path):
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(
            {
                "execution": {"status": "running"},
                "point_order": [],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="analysis requires a completed campaign"):
        load_stored_region(tmp_path)

    partial = load_stored_region(tmp_path, require_complete=False)
    assert partial.points == ()
    assert partial.manifest["execution"]["status"] == "running"
