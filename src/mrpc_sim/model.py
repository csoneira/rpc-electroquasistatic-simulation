"""Compatibility facade for the retained reduced-order 1D detector model.

The implementation lives in :mod:`mrpc_sim.model1d`. New production work must
use :mod:`mrpc_sim.simulation` and the full x-z nodal model instead.
"""

from .model1d import RPC1DVariableMesh

__all__ = ["RPC1DVariableMesh"]
