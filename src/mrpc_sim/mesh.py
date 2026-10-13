"""Compatibility facade for reduced-order 1D mesh helpers.

The implementation lives in :mod:`mrpc_sim.mesh1d`. Production 2D meshing uses
:mod:`mrpc_sim.mesh2d` and :mod:`mrpc_sim.world_mesh`.
"""

from .mesh1d import build_nonuniform_mesh, build_uniform_mesh

__all__ = ["build_nonuniform_mesh", "build_uniform_mesh"]
