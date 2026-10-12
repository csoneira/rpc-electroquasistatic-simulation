from __future__ import annotations

from copy import deepcopy

import numpy as np

from mrpc_analysis.store import load_stored_region
from mrpc_sim.campaign import execute_scan_plan_to_store
from mrpc_sim.config import load_config
from mrpc_sim.phase_space import NumericalPolicy
from mrpc_sim.scan_region import ScanRegionPlan
from mrpc_sim.simulation import FixedTimeStop, PhaseSpaceRegion, WorldRPCSpec


def test_persisted_receiver_accounting_matches_manifest(tmp_path):
    cfg = deepcopy(load_config("configs/default.json"))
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
    cfg["rate_loading"]["reference_charge"] = {"source": "fixed_pC", "value_pC": 1.0}
    cfg["temporal2d"].setdefault("adaptive_time", {}).update(
        {
            "dt_min_s": 0.001,
            "dt_initial_s": 0.001,
            "dt_max_s": 0.001,
            "growth_factor": 2.0,
            "shrink_factor": 0.5,
            "max_gap_field_change_fraction": 1.0,
            "grow_below_fraction": 0.0,
        }
    )

    point = WorldRPCSpec(
        cfg=cfg,
        point_id="p0001",
        label="receiver accounting",
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=10.0,
        layout="aligned",
        spacer_shape="disk",
    )
    plan = ScanRegionPlan(
        scan_id="receiver-accounting",
        region=PhaseSpaceRegion("receiver-accounting", (point,)),
        physical_coordinates_by_point={"p0001": {}},
        numerical_policy=NumericalPolicy(
            mesh=cfg["temporal2d"]["mesh"],
            time_integration=cfg["temporal2d"]["adaptive_time"],
            coupling={"mode": "implicit_newton"},
            solver=cfg["temporal2d"]["newton"],
        ),
        base_config_path="configs/default.json",
        stop_policy=FixedTimeStop(0.001),
    )

    execute_scan_plan_to_store(plan, tmp_path)
    stored = load_stored_region(tmp_path).points[0]

    receiver_current = stored.final_state["receiver_current_A"]
    receiver_area = stored.final_state["receiver_area_m2"]
    receiver_nodes = stored.final_state["receiver_nodes"]
    deposition = stored.manifest["deposition"]

    n_receivers = len(receiver_current)
    assert receiver_area.shape == (n_receivers,)
    assert receiver_nodes.shape == (n_receivers,)
    assert len(deposition["receiver_surface_ids"]) == n_receivers
    assert len(deposition["receiver_kinds"]) == n_receivers
    assert len(deposition["receiver_metadata"]) == n_receivers
    assert np.isfinite(receiver_current).all()
    assert np.isfinite(receiver_area).all()
    assert np.isclose(
        np.sum(receiver_current),
        float(stored.diagnostics["final_net_deposition_current_A"]),
        atol=1e-18,
    )
