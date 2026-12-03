"""Replay actual operating events without changing persisted potentials."""
from __future__ import annotations

import numpy as np


def final_scales(schedule, events):
    if events:
        return float(events[-1]["hv_scale"]), float(events[-1]["flux_scale"])
    schedule = schedule or {}
    return (float(schedule.get("initial_hv_scale", 1.0)),
            float(schedule.get("initial_flux_scale", 1.0)))


def history_scales(schedule, events, times, accepted_dt):
    """Match the initial row and zero-duration post-event rows in order.

    A positive-duration row at an event timestamp is the pre-event state.
    Applied events, rather than the planned schedule, include dynamic cutoffs.
    """
    times = np.asarray(times, dtype=float)
    accepted_dt = np.asarray(accepted_dt, dtype=float)
    if times.shape != accepted_dt.shape or times.ndim != 1:
        raise ValueError("incompatible recorded times and accepted timesteps")
    hv, flux = final_scales(schedule, ())
    index = 0
    scales = []
    for row, (time, dt) in enumerate(zip(times, accepted_dt)):
        if row and dt == 0.0:
            if index >= len(events) or not np.isclose(
                time, events[index]["time_s"], rtol=0.0, atol=1e-12
            ):
                raise ValueError("history cannot be matched to applied operating events")
            hv, flux = final_scales(None, (events[index],))
            index += 1
        scales.append((hv, flux))
    if index != len(events):
        raise ValueError("history is missing applied operating events")
    return scales


def restore_scales(model, scales):
    """Set the model's parameters, never simulate an HV transition."""
    if hasattr(model, "apply_operations"):
        model.apply_operations(hv_scale=scales[0], flux_scale=scales[1],
                               potential_V=None)
    elif scales != (1.0, 1.0):
        raise ValueError("model cannot restore non-nominal operating conditions")
