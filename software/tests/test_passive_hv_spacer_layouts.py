from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_sim.proposal.plan import build_proposal_plan


CATALOG = REPO / "configs" / "specific" / "proposals"


def _setup_config(abstract_experiment_id, dimension):
    plan = build_proposal_plan(
        CATALOG,
        "passive_hv_turn_on",
        abstract_experiment_ids={abstract_experiment_id},
        dimensions={dimension},
    )
    return plan.region.points[0].cfg


def test_passive_hv_direct_and_external_feed_have_three_aligned_fishing_lines():
    expected_offsets = [[-5.0, 0.0, 5.0]]
    config_2d = _setup_config("external_feed_with_spacers", "2D")
    config_3d = _setup_config("external_feed_with_spacers", "3D")

    assert config_2d["geometry"]["spacer_center_offsets_mm_by_gap"] == expected_offsets
    assert config_3d["geometry"]["spacer_center_offsets_mm_by_gap"] == expected_offsets
    assert config_2d["temporal2d"]["fishing_line_diameter_mm"] == 1.0
    assert config_3d["geometry3d"]["spacer_length_mm"] == 18.0


def test_2d_disk_spacer_setup_matches_centerline_of_3d_array():
    config_2d = _setup_config("external_feed_with_disk_spacers", "2D")
    config_3d = _setup_config("external_feed_with_disk_spacers", "3D")

    assert config_2d["geometry"]["spacer_center_offsets_mm_by_gap"] == [
        [-5.0, 0.0, 5.0]
    ]
    assert config_2d["geometry3d"]["disk_spacer_diameter_mm"] == 2.0
    assert config_2d["geometry_slice_2d"] == {
        "theta_deg": 0.0,
        "b_mm": 0.0,
    }
    assert config_2d["electrical"]["sigma_gas_S_m"] > 0.0
    assert config_2d["electrical"]["sigma_spacer_S_m"] > 0.0
    assert config_2d["hv_feed"]["width_mm"] > 0.0

    expected_centers = [
        [x, y] for y in (-5.0, 0.0, 5.0) for x in (5.0, 10.0, 15.0)
    ]
    assert config_3d["geometry3d"]["disk_spacer_centers_xy_mm"] == expected_centers
    assert config_3d["geometry3d"]["disk_spacer_diameter_mm"] == 2.0
