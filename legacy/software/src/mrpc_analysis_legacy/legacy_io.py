from __future__ import annotations

"""Tabular outputs for the retained reduced-order 1D reference workflow.

These helpers consume completed reference-model results and build pandas tables.
They belong to :mod:`mrpc_analysis`; they do not advance simulation physics.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from .legacy_efficiency import efficiency_from_gap_fields


def result_to_tables(result, cfg):
    m = result.model
    E = np.abs(m.all_gap_fields(result.V)) / 1e5
    meanE = np.mean(E, axis=0)
    eff = efficiency_from_gap_fields(m.all_gap_fields(result.V), m.spacer_mask, cfg)
    rows = []
    for g in range(m.n_gaps):
        for ix, x in enumerate(m.x * 1e3):
            rows.append({
                "case": result.case,
                "label": result.label,
                "layout": result.layout,
                "equilibrium_time_s": result.end_time_s,
                "gap": g + 1,
                "x_mm": x,
                "dx_mm": m.dx[ix] * 1e3,
                "E_kVcm": E[g, ix],
                "is_spacer": bool(m.spacer_mask[g, ix]),
                "mean_E_over_gaps_kVcm": meanE[ix],
                "mean_reduced_deviation_percent": 100.0 * (meanE[ix] / (m.E0 / 1e5) - 1.0),
                "efficiency": eff[ix],
            })
    profile = pd.DataFrame(rows)
    active = ~m.spacer_mask
    summary = pd.DataFrame([{
        "case": result.case,
        "label": result.label,
        "layout": result.layout,
        "equilibrium_time_s": result.end_time_s,
        "nx": m.nx,
        "mean_active_E_kVcm": float(np.mean(E[active])),
        "median_active_E_kVcm": float(np.median(E[active])),
        "std_active_E_kVcm": float(np.std(E[active])),
        "min_active_E_kVcm": float(np.min(E[active])),
        "max_active_E_kVcm": float(np.max(E[active])),
        "median_meanE_kVcm": float(np.median(meanE)),
        "median_meanE_deviation_percent": float(100.0 * (np.median(meanE) / (m.E0 / 1e5) - 1.0)),
        "mean_efficiency": float(np.mean(eff)),
        "min_efficiency": float(np.min(eff)),
    }])
    return profile, summary


def snapshots_to_table(result):
    m = result.model
    rows = []
    for time_s, voltage in sorted(result.snapshots.items()):
        fields = np.abs(m.all_gap_fields(voltage)) / 1e5
        mean_field = np.mean(fields, axis=0)
        for gap_idx in range(m.n_gaps):
            for ix, x_mm in enumerate(m.x * 1e3):
                rows.append(
                    {
                        "case": result.case,
                        "label": result.label,
                        "layout": result.layout,
                        "time_s": time_s,
                        "gap": gap_idx + 1,
                        "x_mm": x_mm,
                        "dx_mm": m.dx[ix] * 1e3,
                        "E_kVcm": fields[gap_idx, ix],
                        "is_spacer": bool(m.spacer_mask[gap_idx, ix]),
                        "mean_E_over_gaps_kVcm": mean_field[ix],
                    }
                )
    return pd.DataFrame(rows)


def glass_charge_to_table(result):
    """Return equilibrium capacitive node charge per glass-face area."""
    m = result.model
    node_charge_c = np.asarray(m.C @ result.V).ravel()
    rows = []
    for plate in range(m.n_plates):
        for face, face_name in ((0, "lower"), (1, "upper")):
            for ix, x_mm in enumerate(m.x * 1e3):
                charge_c = node_charge_c[m.node(plate, face, ix)]
                sigma_c_m2 = charge_c / m.cell_area[ix]
                rows.append(
                    {
                        "case": result.case,
                        "label": result.label,
                        "layout": result.layout,
                        "equilibrium_time_s": result.end_time_s,
                        "plate": plate + 1,
                        "face": face_name,
                        "x_mm": x_mm,
                        "dx_mm": m.dx[ix] * 1e3,
                        "node_charge_C": charge_c,
                        "surface_charge_density_nC_cm2": sigma_c_m2 * 1e5,
                    }
                )
    return pd.DataFrame(rows)


def glass_current_to_table(result):
    """Return the equilibrium conductive current-density components in glass.

    The distributed-RC model has two lateral conductor chains per plate and a
    through-thickness branch joining them. ``Jx_lower`` and ``Jx_upper`` are
    obtained from the voltage gradients on those chains; ``Jz`` is the
    through-glass branch current divided by cell area. These are reduced-order
    x-z components per unit area, not a 2D/3D field-solver reconstruction.
    """
    m = result.model
    sigma_s_m = 1.0 / m.rho
    rows = []
    for plate in range(m.n_plates):
        lower_v = m.surface(result.V, plate, 0)
        upper_v = m.surface(result.V, plate, 1)
        edge_order = 2 if m.nx > 2 else 1
        jx_lower = -sigma_s_m * np.gradient(lower_v, m.x, edge_order=edge_order)
        jx_upper = -sigma_s_m * np.gradient(upper_v, m.x, edge_order=edge_order)
        jz = -sigma_s_m * (upper_v - lower_v) / m.glass_t
        for ix, x_mm in enumerate(m.x * 1e3):
            rows.append(
                {
                    "case": result.case,
                    "label": result.label,
                    "layout": result.layout,
                    "equilibrium_time_s": result.end_time_s,
                    "plate": plate + 1,
                    "x_mm": x_mm,
                    "dx_mm": m.dx[ix] * 1e3,
                    "Jx_lower_A_m2": jx_lower[ix],
                    "Jx_upper_A_m2": jx_upper[ix],
                    "Jz_A_m2": jz[ix],
                }
            )
    return pd.DataFrame(rows)


def save_results(results, cfg, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    profiles, summaries, histories, snapshots = [], [], [], []
    glass_charges, glass_currents = [], []
    for case_results in results.values():
        for result in case_results.values():
            p, s = result_to_tables(result, cfg)
            profiles.append(p)
            summaries.append(s)
            h = result.history.copy()
            h.insert(0, "layout", result.layout)
            h.insert(0, "label", result.label)
            h.insert(0, "case", result.case)
            histories.append(h)
            snapshots.append(snapshots_to_table(result))
            glass_charges.append(glass_charge_to_table(result))
            glass_currents.append(glass_current_to_table(result))
    pd.concat(profiles, ignore_index=True).to_csv(
        outdir / "equilibrium_local_field_per_gap.csv", index=False
    )
    pd.concat(summaries, ignore_index=True).to_csv(
        outdir / "equilibrium_summary.csv", index=False
    )
    pd.concat(histories, ignore_index=True).to_csv(
        outdir / "time_history.csv", index=False
    )
    pd.concat(snapshots, ignore_index=True).to_csv(
        outdir / "time_snapshots_local_field_per_gap.csv", index=False
    )
    pd.concat(glass_charges, ignore_index=True).to_csv(
        outdir / "equilibrium_glass_charge_density.csv", index=False
    )
    pd.concat(glass_currents, ignore_index=True).to_csv(
        outdir / "equilibrium_glass_current_density.csv", index=False
    )
