from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "legacy" / "studies"))

from mrpc_sim.config import load_config
from mrpc_sim.rpc_world import build_rpc_world_setup
from mrpc_sim.step_2_eqs_evolution.simulation import spec_from_case

from compare_trapezoid_vs_disk import trapezoid_setup
from spacer_variant_tools import PreparedWorldRPCSimulation


def test_trapezoid_study_replaces_passive_spacer_without_changing_step1_footprint():
    cfg = load_config("configs/global/defaults/default.json")
    slices = 4
    setup = trapezoid_setup(
        cfg,
        layout="aligned",
        rho_ohm_cm=float(cfg["electrical"]["rho_low_ohm_cm"]),
        bottom_width_mm=2.0,
        top_width_mm=1.0,
        slices=slices,
    )

    spacer_regions = [region for region in setup.world.regions if region.role == "spacer"]
    assert len(spacer_regions) == int(cfg["geometry"]["n_gaps"]) * slices
    assert all(region.metadata.get("study_profile") == "trapezoid_staircase" for region in spacer_regions)

    first_gap = sorted(
        [region for region in spacer_regions if int(region.metadata["gap_index"]) == 0],
        key=lambda region: int(region.metadata["trapezoid_slice_index"]),
    )
    widths = np.asarray([region.bounds.width_m for region in first_gap])
    assert np.all(np.diff(widths) < 0.0)
    assert widths[0] < 2.0e-3
    assert widths[-1] > 1.0e-3

    spec = spec_from_case(cfg, "lowR_hi", "aligned", "disk")
    trapezoid_model = PreparedWorldRPCSimulation(spec, setup).model

    baseline_setup = build_rpc_world_setup(
        cfg,
        "aligned",
        "disk",
        float(spec.rho_ohm_cm) / 100.0,
    )
    baseline_model = PreparedWorldRPCSimulation(spec, baseline_setup).model

    assert np.array_equal(trapezoid_model.blocked_columns, baseline_model.blocked_columns)
    assert np.any(trapezoid_model.spacer_elem)
    assert not np.array_equal(
        trapezoid_model.world_region_id_elem,
        baseline_model.world_region_id_elem,
    )
