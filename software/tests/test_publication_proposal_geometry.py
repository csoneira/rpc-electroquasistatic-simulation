from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel
from mrpc_sim.proposal.expansion import resolve_setup_configs
from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup
from mrpc_sim.proposal.plan import build_proposal_plan


def test_microgap_proposal_pairs_line_clearances_and_dimensions():
    expected_um = (50.0, 25.0, 10.0, 5.0)
    plans = {}
    for dimension in ("2d", "3d"):
        plan = build_proposal_plan(
            ROOT / "configs" / "specific" / "proposals",
            "microgap_field_redistribution",
            abstract_experiment_ids={"lower_contact_line"},
            dimensions={dimension.upper()},
        )
        plans[dimension] = plan
        assert len(plan.region.points) == len(expected_um)
        assert {point.dimension for point in plan.region.points} == {
            dimension.upper()
        }

    expected_diameters_mm = (0.2, 0.225, 0.24, 0.245)
    for point, diameter_mm, clearance_um in zip(
        plans["2d"].region.points, expected_diameters_mm, expected_um
    ):
        cfg = point.cfg
        assert cfg["temporal2d"]["fishing_line_diameter_mm"] == diameter_mm
        setup = build_rpc_world_setup(
            cfg,
            point.layout,
            point.spacer_shape,
            point.rho_ohm_cm / 100.0,
        )
        spacer = next(region for region in setup.world.regions if region.role == "spacer")
        gap_upper = setup.world.object("rpc_detector_0").metadata["gap_bounds_z_m"][0][1]
        assert np.isclose((gap_upper - spacer.bounds.z_max_m) * 1e6, clearance_um)


def test_dfh_3d_proposal_defines_distinct_disk_centers_in_every_gap():
    proposal_dir = ROOT / "configs" / "specific" / "proposals" / "dfh_aligned_staggered"
    configs = {
        layout: resolve_setup_configs(
            proposal_dir,
            {
                "physical_setup": f"setups/physical/dfh_{layout}_3d.json",
                "computational_setup": f"setups/computational/dfh_{layout}_3d.json",
            },
        )[2]
        for layout in ("aligned", "staggered")
    }
    centers = {}
    for layout, cfg in configs.items():
        model = RPC3DSpatialModel.__new__(RPC3DSpatialModel)
        model.cfg = cfg
        centers[layout] = [
            model._disk_spacer_centers_m(gap_index)
            for gap_index in range(int(cfg["geometry"]["n_gaps"]))
        ]
        assert [len(layer) for layer in centers[layout]] == [9] * 5

    aligned_first = np.asarray(centers["aligned"][0])
    aligned_last = np.asarray(centers["aligned"][-1])
    staggered_first = np.asarray(centers["staggered"][0])
    staggered_last = np.asarray(centers["staggered"][-1])
    assert np.array_equal(aligned_first, aligned_last)
    assert not np.array_equal(staggered_first, staggered_last)


def test_hades_proposal_is_separate_and_has_nine_direct_points():
    import csv

    plan = build_proposal_plan(ROOT / "configs/specific/proposals",
                               "lip_monogap_rpc_2d_hades_70", dimensions={"2D"})
    points = plan.region.points
    assert len(points) == 9
    assert all(p.rate_hz_cm2 == 70 for p in points)
    assert len({p.point_id.split("__p")[0] for p in points}) == 3
    assert all(p.cfg["temporal2d"]["newton"]["potential_representation"] == "split" for p in points)
    with (ROOT / "results/hades_reference_70_hz_cm2/direct/comparison.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert {row["point_id"] for row in rows} == {p.point_id for p in points}
    for row in rows:
        assert row["stop_reason"] == "equilibrium_reached"
        assert float(row["last_10s_potential_excursion_V"]) <= 0.1
        assert np.isclose(float(row["absolute_coating_drop_V"]) - float(row["interpolated_drop_V"]),
                          float(row["difference_from_interpolation_V"]), atol=1e-12, rtol=0)
