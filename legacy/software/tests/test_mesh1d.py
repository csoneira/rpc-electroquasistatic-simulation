import numpy as np

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim_legacy.reduced_order_1d.mesh1d import build_nonuniform_mesh


def test_nonuniform_mesh_refines_near_spacer():
    cfg = load_shared_default_config()
    edges, centers, dx = build_nonuniform_mesh(
        80.0, [22.5, 40.0, 57.5], cfg["mesh"], 2.0
    )
    assert np.isclose(edges[0], 0.0)
    assert np.isclose(edges[-1], 0.08)
    near = np.abs(centers - 0.04) < 0.002
    far = np.abs(centers - 0.04) > 0.01
    assert dx[near].min() <= 0.100001e-3
    assert dx[far].max() >= 0.499e-3


def test_default_nonuniform_mesh_has_no_spurious_remainder_cells():
    cfg = load_shared_default_config()
    _, _, dx = build_nonuniform_mesh(
        80.0, [22.5, 40.0, 57.5], cfg["mesh"], 2.0
    )
    widths_mm = set(np.round(dx * 1e3, 9))
    assert widths_mm == {0.1, 0.25, 0.5}


def test_fine_nonuniform_mesh_has_only_configured_widths():
    cfg = load_shared_default_config()
    cfg["mesh"].update(
        fine_dx_mm=0.05,
        medium_dx_mm=0.125,
        coarse_dx_mm=0.25,
        fine_halfwidth_mm=2,
        medium_halfwidth_mm=5,
    )
    _, _, dx = build_nonuniform_mesh(
        80.0, [22.5, 40.0, 57.5], cfg["mesh"], 2.0
    )
    widths_mm = set(np.round(dx * 1e3, 9))
    assert widths_mm == {0.05, 0.125, 0.25}


def test_thinner_mesh_adds_extra_refinement_at_spacer_edges():
    cfg = load_shared_default_config()
    cfg["mesh"].update(
        fine_dx_mm=0.025,
        medium_dx_mm=0.0625,
        coarse_dx_mm=0.125,
        spacer_edge_dx_mm=0.01,
        spacer_edge_halfwidth_mm=0.25,
        fine_halfwidth_mm=2,
        medium_halfwidth_mm=5,
    )
    _, centers, dx = build_nonuniform_mesh(
        80.0, [22.5, 40.0, 57.5], cfg["mesh"], 2.0
    )
    centers_mm = centers * 1e3
    widths_mm = set(np.round(dx * 1e3, 9))
    edge_positions_mm = (21.5, 23.5, 39.0, 41.0, 56.5, 58.5)
    near_an_edge = np.zeros(len(centers), dtype=bool)
    for edge_mm in edge_positions_mm:
        near_an_edge |= np.abs(centers_mm - edge_mm) < 0.25

    assert widths_mm == {0.01, 0.025, 0.0625, 0.125}
    assert np.allclose(dx[near_an_edge] * 1e3, 0.01)
