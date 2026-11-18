"""Compatibility facade for reduced-order 1D mesh helpers.

The implementation lives in :mod:`mrpc_sim_legacy.reduced_order_1d.mesh1d`. Production 2D meshing uses
:mod:`mrpc_sim.stage0_setup.mesh2d` and :mod:`mrpc_sim.stage0_setup.world_mesh`.
"""

from mrpc_sim_legacy.reduced_order_1d.mesh1d import build_nonuniform_mesh, build_uniform_mesh

__all__ = ["build_nonuniform_mesh", "build_uniform_mesh"]
