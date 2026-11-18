from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "legacy" / "studies"))

from mrpc_sim.config import load_config
from mrpc_sim.rpc_world import build_rpc_world_setup
from mrpc_sim.step_2_eqs_evolution.simulation import spec_from_case

from compare_embedded_conductor import (
    CORE_MATERIAL_ID,
    CORE_ROLE,
    embedded_conductor_setup,
)
from spacer_variant_tools import PreparedWorldRPCSimulation


def test_embedded_conductor_stays_inside_disk_and_preserves_step1_footprint():
    cfg = load_config("configs/global/defaults/default.json")
    sigma = 1e-4
    width_mm = 0.5
    clearance_mm = 0.025
    setup = embedded_conductor_setup(
        cfg,
        layout="aligned",
        rho_ohm_cm=float(cfg["electrical"]["rho_low_ohm_cm"]),
        core_width_mm=width_mm,
        dielectric_clearance_mm=clearance_mm,
        core_sigma_S_m=sigma,
        core_epsilon_r=1.0,
    )

    cores = [region for region in setup.world.regions if region.role == CORE_ROLE]
    spacers = [region for region in setup.world.regions if region.role == "spacer"]
    assert len(cores) == len(spacers) == int(cfg["geometry"]["n_gaps"])
    assert setup.materials[CORE_MATERIAL_ID].sigma_S_m == sigma

    spacer_by_gap = {int(region.metadata["gap_index"]): region for region in spacers}
    for core in cores:
        spacer = spacer_by_gap[int(core.metadata["gap_index"])]
        assert spacer.bounds.contains(core.bounds)
        assert core.bounds.x_min_m > spacer.bounds.x_min_m
        assert core.bounds.x_max_m < spacer.bounds.x_max_m
        assert core.bounds.z_min_m > spacer.bounds.z_min_m
        assert core.bounds.z_max_m < spacer.bounds.z_max_m

    spec = spec_from_case(cfg, "lowR_hi", "aligned", "disk")
    core_model = PreparedWorldRPCSimulation(spec, setup).model
    assert np.any(core_model.world_role_elem == CORE_ROLE)

    for core in cores:
        for value, nodes in (
            (core.bounds.x_min_m, core_model.x),
            (core.bounds.x_max_m, core_model.x),
            (core.bounds.z_min_m, core_model.z),
            (core.bounds.z_max_m, core_model.z),
        ):
            assert np.any(np.isclose(nodes, value, rtol=0.0, atol=1e-14))

    baseline_setup = build_rpc_world_setup(
        cfg,
        "aligned",
        "disk",
        float(spec.rho_ohm_cm) / 100.0,
    )
    baseline_model = PreparedWorldRPCSimulation(spec, baseline_setup).model
    assert np.array_equal(core_model.blocked_columns, baseline_model.blocked_columns)
