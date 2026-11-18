from __future__ import annotations

"""Backwards-compatible facade for the historical 1D runner.

Shared operating-point metadata is defined in :mod:`mrpc_sim_legacy.operating_points`.
The reduced-order solver itself lives in :mod:`mrpc_sim_legacy.reduced_order_1d.runner1d`. New code
should import the explicit module it needs instead of treating ``runner`` as a
canonical execution entry point.
"""

from mrpc_sim_legacy.operating_points import case_definitions, case_end_time, default_snapshot_times


def choose_dt(*args, **kwargs):
    from mrpc_sim_legacy.reduced_order_1d.runner1d import choose_dt as implementation

    return implementation(*args, **kwargs)


def run_case(*args, **kwargs):
    from mrpc_sim_legacy.reduced_order_1d.runner1d import run_case as implementation

    return implementation(*args, **kwargs)


def run_four_corners(*args, **kwargs):
    from mrpc_sim_legacy.reduced_order_1d.runner1d import run_four_corners as implementation

    return implementation(*args, **kwargs)
