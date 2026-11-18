from __future__ import annotations

"""Small paper/data comparison primitives.

Paper-specific digitization, response functions and plotting remain in study
code; this module holds only reusable numerical comparison operations.
"""

import numpy as np


def interpolate_prediction(x_reference, x_model, y_model) -> np.ndarray:
    x_reference = np.asarray(x_reference, dtype=float)
    x_model = np.asarray(x_model, dtype=float)
    y_model = np.asarray(y_model, dtype=float)
    if x_model.ndim != 1 or y_model.shape != x_model.shape:
        raise ValueError("model coordinates and predictions must be matching 1D arrays")
    if np.any(np.diff(x_model) <= 0.0):
        raise ValueError("model coordinates must be strictly increasing")
    return np.interp(x_reference, x_model, y_model)


def rmse(predicted, observed) -> float:
    predicted = np.asarray(predicted, dtype=float)
    observed = np.asarray(observed, dtype=float)
    if predicted.shape != observed.shape:
        raise ValueError("predicted and observed arrays must have matching shape")
    if np.any(~np.isfinite(predicted)) or np.any(~np.isfinite(observed)):
        raise ValueError("RMSE inputs must be finite")
    return float(np.sqrt(np.mean((predicted - observed) ** 2)))
