from __future__ import annotations

"""Reusable reductions of primitive simulation outputs.

Everything here is analysis: means, extrema, derived current summaries and
DataFrame formatting. None of these choices participates in the simulation.
Analysis never reruns a point to recover missing outputs: required histories must
be declared through the point's RecordingPolicy before execution.
"""

import numpy as np
import pandas as pd

from mrpc_sim.rate_loading import deposited_charge_per_event_C


def field_state_metrics(model, potential_V) -> dict[str, object]:
    """Return study-level effective-gap-field metrics for one solved state."""

    effective = np.abs(model.gap_effective_fields(potential_V)) / 1e5
    active = ~model.blocked_columns
    _, jmap = model.source_vector(potential_V)
    return {
        "effective_E_kVcm": effective,
        "active": active,
        "mean_E_kVcm": float(np.mean(effective[active])),
        "median_E_kVcm": float(np.median(effective[active])),
        "std_E_kVcm": float(np.std(effective[active])),
        "min_E_kVcm": float(np.min(effective[active])),
        "max_E_kVcm": float(np.max(effective[active])),
        "mean_abs_loading_j_nAcm2": float(np.mean(np.abs(jmap[active])) / 1e-9),
    }


def passive_current_metrics(model, potential_V) -> dict[str, float]:
    """Return bulk gas/spacer passive-current summaries for one solved state."""

    Ex, Ez, _ = model.field_elements(potential_V)
    passive_j = model.sigma_elem * np.hypot(Ex, Ez)
    gas_j = passive_j[model.gas_elem]
    spacer_j = passive_j[model.spacer_elem]
    return {
        "mean_passive_gas_j_A_m2": float(np.mean(gas_j)) if gas_j.size else 0.0,
        "max_passive_gas_j_A_m2": float(np.max(gas_j)) if gas_j.size else 0.0,
        "mean_passive_spacer_j_A_m2": (
            float(np.mean(spacer_j)) if spacer_j.size else 0.0
        ),
        "max_passive_spacer_j_A_m2": (
            float(np.max(spacer_j)) if spacer_j.size else 0.0
        ),
    }


def temporal_history_dataframe(result) -> pd.DataFrame:
    """Build the historical temporal summary from explicitly recorded histories."""

    if result.gap_effective_fields_V_m is None:
        raise ValueError(
            "temporal field history was not recorded; launch the point with "
            "RecordingPolicy.temporal_analysis() or full_state_history()"
        )
    if result.gap_current_density_A_cm2 is None:
        raise ValueError(
            "temporal current-density history was not recorded; launch the point "
            "with RecordingPolicy.temporal_analysis() or full_state_history()"
        )

    model = result.model
    active = ~model.blocked_columns
    local_flux = model.local_flux_Hz_cm2
    source_widths = model.deposition_wx
    weighted_mean_flux = float(
        np.sum(local_flux * source_widths) / np.sum(source_widths)
    )

    rows: list[dict[str, object]] = []
    for i, time_s in enumerate(result.times_s):
        E_abs_V_m = np.abs(result.gap_effective_fields_V_m[i])
        E_kV_cm = E_abs_V_m / 1e5
        q_dep = deposited_charge_per_event_C(E_abs_V_m / model.E0, model.cfg)
        j = result.gap_current_density_A_cm2[i]
        rows.append(
            {
                "time_s": float(time_s),
                "mean_effective_gap_E_kVcm": float(np.mean(E_kV_cm[active])),
                "median_effective_gap_E_kVcm": float(np.median(E_kV_cm[active])),
                "std_effective_gap_E_kVcm": float(np.std(E_kV_cm[active])),
                "min_effective_gap_E_kVcm": float(np.min(E_kV_cm[active])),
                "max_effective_gap_E_kVcm": float(np.max(E_kV_cm[active])),
                "incident_flux_Hz_cm2": float(model.flux_Hz_cm2),
                "irradiation_profile": model.irradiation_profile_name,
                "irradiation_normalization": model.irradiation_normalization,
                "incident_flux_weighted_mean_Hz_cm2": weighted_mean_flux,
                "incident_flux_peak_Hz_cm2": float(np.max(local_flux)),
                "mean_q_dep_pC": float(np.mean(q_dep[active]) * 1e12),
                "mean_abs_j_nAcm2": float(np.mean(np.abs(j[active])) / 1e-9),
                "accepted_dt_s": float(result.accepted_dt_s[i]),
                "max_gap_field_change_fraction": float(
                    result.max_gap_field_change_fraction[i]
                ),
            }
        )
    return pd.DataFrame(rows)
