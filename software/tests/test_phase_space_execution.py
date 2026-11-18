from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import EquilibriumStop, FixedTimeStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point

ROOT = Path(__file__).resolve().parents[2]


def _cfg() -> dict:
    cfg = deepcopy(load_shared_default_config())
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
    return cfg


def _point():
    cfg = _cfg()
    return WorldRPCSpec(
        cfg=cfg,
        point_id="lowR_cos_aligned_disk",
        label="lowR_cos/aligned/disk",
        rho_ohm_cm=float(cfg["electrical"]["rho_low_ohm_cm"]),
        rate_hz_cm2=float(cfg["avalanche"]["rate_cosmic_Hz_cm2"]),
        layout="aligned",
        spacer_shape="disk",
    )


def test_equilibrium_stop_reports_completion_reason():
    point = _point()
    result = execute_point(
        point,
        EquilibriumStop(
            residual_inf_A=1e-5,
            min_time_s=0.0,
            max_time_s=0.01,
            consecutive_steps=1,
        ),
    )
    assert result.completed
    assert result.stop_reason == "equilibrium_reached"
    assert result.end_time_s <= 0.01
    assert result.supersteps >= 1


def test_fixed_time_point_can_record_only_selected_snapshots():
    point = _point()
    result = execute_point(
        point,
        FixedTimeStop(0.004),
        recording_policy=RecordingPolicy.final_only(snapshot_times_s=(0.002, 0.004)),
    )
    assert result.completed
    assert sorted(result.snapshots) == [0.002, 0.004]
    assert result.potential_history_V is None
