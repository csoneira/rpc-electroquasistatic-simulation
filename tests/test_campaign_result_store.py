from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest

from mrpc_analysis.store import load_stored_region
from mrpc_sim.campaign import execute_scan_plan_to_store
from mrpc_sim.config import load_config
from mrpc_sim.phase_space import NumericalPolicy
from mrpc_sim.scan_region import ScanRegionPlan
from mrpc_sim.simulation import (
    FixedTimeStop,
    PhaseSpaceRegion,
    RecordingPolicy,
    WorldRPCSpec,
)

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

    element_shape = stored.final_state["region_elem"].shape
    for name in (
        "element_Ex_V_m",
        "element_Ez_V_m",
        "element_E_magnitude_V_m",
    ):
        assert stored.final_state[name].shape == element_shape
        assert np.isfinite(stored.final_state[name]).all()

    expected_final_diagnostics = {
        "final_stationary_residual_inf_A",
        "final_stationary_residual_rel_gap_current",
        "final_net_deposition_current_A",
        "final_bottom_electrode_current_A_per_m_depth",
        "final_top_electrode_current_A_per_m_depth",
        "final_electrode_balance_rel",
        "final_gap_current_spread_rel",
    }
    assert expected_final_diagnostics <= set(stored.diagnostics)
    for name in expected_final_diagnostics:
        assert np.isfinite(stored.diagnostics[name]).all()
    assert abs(float(stored.diagnostics["final_net_deposition_current_A"])) < 1e-18


def test_rerun_with_lighter_recording_removes_stale_optional_outputs(tmp_path):
    plan = _tiny_plan()
    rich = RecordingPolicy.temporal_analysis(snapshot_times_s=(0.001, 0.002))
    first = execute_scan_plan_to_store(plan, tmp_path, recording_policy=rich)
    point_dir = first.point_directories[0]
    assert (point_dir / "history.npz").exists()
    assert (point_dir / "snapshots.npz").exists()

    second = execute_scan_plan_to_store(
        plan,
        tmp_path,
        recording_policy=RecordingPolicy.final_only(),
    )
    assert second.completed
    assert not (point_dir / "history.npz").exists()
    assert not (point_dir / "snapshots.npz").exists()


def test_region_analysis_requires_completed_campaign_by_default(tmp_path):
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "execution": {
                    "status": "running",
                    "completed_point_ids": [],
                    "completed_points": 0,
                    "total_points": 1,
                },
                "point_order": ["p0001"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="analysis requires a completed campaign"):
        load_stored_region(tmp_path)

    partial = load_stored_region(tmp_path, require_complete=False)
    assert partial.points == ()
    assert partial.manifest["execution"]["status"] == "running"
