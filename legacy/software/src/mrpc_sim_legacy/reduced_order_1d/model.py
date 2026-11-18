"""Compatibility facade for the retained reduced-order 1D detector model.

The implementation lives in :mod:`mrpc_sim_legacy.reduced_order_1d.model1d`. New production work must
use :mod:`mrpc_sim.stage1_run.step_2_eqs_evolution.simulation` and the full x-z nodal model instead.
"""

from mrpc_sim_legacy.reduced_order_1d.model1d import RPC1DVariableMesh

__all__ = ["RPC1DVariableMesh"]
