"""Unused physics helpers retained during production cleanup.

These functions have no callers in the active simulation or analysis pipeline.
They remain here only for historical reference and are not imported by
``mrpc_sim``.
"""

from __future__ import annotations

import numpy as np

from mrpc_sim.shared.physics import logistic, toy_avalanche_reference_charge_C


def avalanche_charge_per_gap_C(cfg: dict) -> float:
    """Former backward-compatible alias for the toy avalanche charge."""

    return toy_avalanche_reference_charge_C(cfg)


def current_response_derivative(E_over_E0, cfg: dict):
    """Unused derivative of the exploratory sigmoid efficiency response."""

    avalanche = cfg["avalanche"]
    e50 = float(avalanche["current_response_E50_over_E0"])
    width = float(avalanche["current_response_width_over_E0"])
    normalization = logistic((1.0 - e50) / width)
    response = logistic((E_over_E0 - e50) / width)
    raw = response / normalization
    derivative = (response * (1.0 - response) / width) / normalization
    return np.where((raw <= 0.0) | (raw >= 1.0), 0.0, derivative)
