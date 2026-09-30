from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from .physics import efficiency_from_gap_fields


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


def save_results(results, cfg, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    profiles, summaries, histories, snapshots = [], [], [], []
    for case_results in results.values():
        for result in case_results.values():
            p, s = result_to_tables(result, cfg)
            profiles.append(p); summaries.append(s)
            h = result.history.copy()
            h.insert(0, "layout", result.layout)
            h.insert(0, "label", result.label)
            h.insert(0, "case", result.case)
            histories.append(h)
            snapshots.append(snapshots_to_table(result))
    pd.concat(profiles, ignore_index=True).to_csv(outdir / "equilibrium_local_field_per_gap.csv", index=False)
    pd.concat(summaries, ignore_index=True).to_csv(outdir / "equilibrium_summary.csv", index=False)
    pd.concat(histories, ignore_index=True).to_csv(outdir / "time_history.csv", index=False)
    pd.concat(snapshots, ignore_index=True).to_csv(
        outdir / "time_snapshots_local_field_per_gap.csv", index=False
    )
