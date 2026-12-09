from __future__ import annotations

"""Reusable reductions of primitive simulation outputs.

Everything here is analysis: means, extrema, derived current summaries and
DataFrame formatting. None of these choices participates in the simulation.
Analysis never reruns a point to recover missing outputs: required histories must
be declared through the point's RecordingPolicy before execution.
"""

import numpy as np
import pandas as pd

from .operating_state import final_scales, history_scales, restore_scales
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState


def _source_weights(model, shape):
    geometry = getattr(model, "_deposition_geometry", None)
    if geometry is None:
        geometry = model.deposition_geometry
    return np.where(geometry.blocked_columns, 0.0, geometry.patch_area_m2).reshape(shape)


def _weighted_summary(values, weights):
    """Spatial mean, median, standard deviation and extrema on physical patches."""
    values, weights = np.asarray(values), np.asarray(weights)
    valid = weights > 0.0
    values, weights = values[valid], weights[valid]
    if not values.size:
        raise ValueError("no active area for spatial statistics")
    mean = np.average(values, weights=weights)
    order = np.argsort(values)
    sorted_weights = weights[order]
    coordinates = (np.cumsum(sorted_weights) - 0.5 * sorted_weights) / sorted_weights.sum()
    return (float(mean),
            float(np.interp(0.5, coordinates, values[order])),
            float(np.sqrt(np.average((values - mean)**2, weights=weights))),
            float(values.min()), float(values.max()))


def _require_ordinary_model_state(model):
    """A model configured for split evolution must receive its actual pair."""
    cfg = getattr(model, "cfg", {})
    dimension = "3d" if hasattr(model, "y") else "2d"
    if cfg.get(f"temporal{dimension}", {}).get("newton", {}).get(
        "potential_representation"
    ) == "split":
        raise ValueError("split electrical metrics require an authoritative SplitVoltageState")


def field_state_metrics(model, potential_V) -> dict[str, object]:
    """Return study-level effective-gap-field metrics for one solved state."""

    if isinstance(potential_V, SplitVoltageState):
        solver = SplitEQSSolver(model)
        # Deposition geometry flattens x-y patches in 3D internally.
        # The public metric must retain the ordinary spatial grid contract.
        shape = ((model.n_gaps, model.ny, model.nx) if hasattr(model, "y")
                 else (model.n_gaps, model.nx))
        fields = solver.fields(potential_V).reshape(shape)
        deposition = model.deposition_from_gap_fields(fields)
    else:
        _require_ordinary_model_state(model)
        fields = model.gap_effective_fields(potential_V)
        deposition = model.deposition_result(potential_V)
    effective = np.abs(fields) / 1e5
    weights = _source_weights(model, effective.shape)
    active = weights > 0.0
    jmap = deposition.gap_current_density_A_cm2.reshape(effective.shape)
    mean, median, std, minimum, maximum = _weighted_summary(effective, weights)
    return {
        "effective_E_kVcm": effective,
        "active": active,
        "mean_E_kVcm": mean,
        "median_E_kVcm": median,
        "std_E_kVcm": std,
        "min_E_kVcm": minimum,
        "max_E_kVcm": maximum,
        "mean_abs_loading_j_nAcm2": float(np.average(np.abs(jmap), weights=weights) / 1e-9),
    }


def passive_current_metrics(model, potential_V) -> dict[str, float]:
    """Return bulk gas/spacer passive-current summaries for one solved state."""

    if isinstance(potential_V, SplitVoltageState):
        # Difference each stored component before combining field components.
        reference = model.field_elements(potential_V.reference_V)
        correction = model.field_elements(potential_V.correction_V)
        field_magnitude = np.sqrt(sum((a+b)**2 for a, b in zip(
            reference[:-1], correction[:-1]
        )))
    else:
        _require_ordinary_model_state(model)
        field_magnitude = model.field_elements(potential_V)[-1]
    passive_j = model.sigma_elem * field_magnitude
    if hasattr(model, "y"):
        volumes = model.dz[:, None, None] * model.dy[None, :, None] * model.dx[None, None, :]
        masks = (model.role_elem == "gas_gap", model.role_elem == "spacer")
    else:
        volumes = model.depth * model.dz[:, None] * model.dx[None, :]
        masks = (model.gas_elem, model.spacer_elem)
    out = {}
    for name, mask in zip(("gas", "spacer"), masks):
        values = passive_j[mask]
        out[f"mean_passive_{name}_j_A_m2"] = (
            float(np.average(values, weights=volumes[mask])) if values.size else 0.0
        )
        out[f"max_passive_{name}_j_A_m2"] = float(values.max()) if values.size else 0.0
    return out


def temporal_history_dataframe(result) -> pd.DataFrame:
    """Build the historical temporal summary from explicitly recorded histories."""

    if result.potential_history_V is None:
        raise ValueError(
            "potential history was not recorded; launch the point with "
            "RecordingPolicy.temporal_analysis() or full_state_history()"
        )

    if (getattr(result, "potential_reference_V", None) is not None
            or getattr(result, "potential_correction_V", None) is not None):
        raise ValueError(
            "split potential history is a rounded visualization view; "
            "authoritative historical current diagnostics are unavailable"
        )

    model = result.model
    schedule = result.operation_schedule.as_dict() if result.operation_schedule is not None else None
    events = result.applied_operation_events
    operations = history_scales(schedule, events, result.times_s, result.accepted_dt_s)
    if len(operations) != len(result.potential_history_V):
        raise ValueError("potential history and recorded operating states have different lengths")
    rows: list[dict[str, object]] = []
    try:
        for i, (time_s, potential_V, operation) in enumerate(
            zip(result.times_s, result.potential_history_V, operations)
        ):
            restore_scales(model, operation)
            fields = np.abs(model.gap_effective_fields(potential_V)) / 1e5
            weights = _source_weights(model, fields.shape)
            deposition = model.deposition_result(potential_V)
            mean, median, std, minimum, maximum = _weighted_summary(fields, weights)
            flux = float(model._flux_Hz_cm2)
            if hasattr(model, "local_flux_Hz_cm2"):
                local_flux = model.local_flux_Hz_cm2
                source_widths = model.deposition_wx
                weighted_mean_flux = float(np.average(local_flux, weights=source_widths))
                peak_flux = float(np.max(local_flux))
            else:
                local_flux = flux
                weighted_mean_flux = peak_flux = flux
            rows.append({
                "time_s": float(time_s),
                "mean_effective_gap_E_kVcm": mean,
                "median_effective_gap_E_kVcm": median,
                "std_effective_gap_E_kVcm": std,
                "min_effective_gap_E_kVcm": minimum,
                "max_effective_gap_E_kVcm": maximum,
                "incident_flux_Hz_cm2": flux,
                "irradiation_profile": getattr(model, "irradiation_profile_name", "uniform"),
                "irradiation_normalization": getattr(model, "irradiation_normalization", "uniform"),
                "incident_flux_weighted_mean_Hz_cm2": weighted_mean_flux,
                "incident_flux_peak_Hz_cm2": peak_flux,
                "mean_q_dep_pC": float(np.average(deposition.charge_C_per_event, weights=weights) * 1e12),
                "mean_abs_j_nAcm2": float(np.average(np.abs(deposition.gap_current_density_A_cm2), weights=weights) / 1e-9),
                "accepted_dt_s": float(result.accepted_dt_s[i]),
                "max_gap_field_change_fraction": float(result.max_gap_field_change_fraction[i]),
            })
    finally:
        restore_scales(model, final_scales(schedule, events))
    return pd.DataFrame(rows)
