import numpy as np
from mrpc_sim.mesh import build_nonuniform_mesh
from mrpc_sim.config import load_config


def test_nonuniform_mesh_refines_near_spacer():
    cfg=load_config("configs/default.json")
    edges,centers,dx=build_nonuniform_mesh(80.0,[22.5,40.0,57.5],cfg["mesh"],2.0)
    assert np.isclose(edges[0],0.0)
    assert np.isclose(edges[-1],0.08)
    near=np.abs(centers-0.04)<0.002
    far=np.abs(centers-0.04)>0.01
    assert dx[near].min() <= 0.100001e-3
    assert dx[far].max() >= 0.499e-3


def test_default_nonuniform_mesh_has_no_spurious_remainder_cells():
    cfg = load_config("configs/default.json")
    _, _, dx = build_nonuniform_mesh(
        80.0, [22.5, 40.0, 57.5], cfg["mesh"], 2.0
    )
    widths_mm = set(np.round(dx * 1e3, 9))
    assert widths_mm == {0.1, 0.25, 0.5}


def test_fine_nonuniform_mesh_has_only_configured_widths():
    cfg = load_config("configs/fine_nonuniform.json")
    _, _, dx = build_nonuniform_mesh(
        80.0, [22.5, 40.0, 57.5], cfg["mesh"], 2.0
    )
    widths_mm = set(np.round(dx * 1e3, 9))
    assert widths_mm == {0.05, 0.125, 0.25}
