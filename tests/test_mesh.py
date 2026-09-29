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
