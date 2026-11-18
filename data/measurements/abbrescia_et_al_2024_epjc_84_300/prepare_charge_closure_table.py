#!/usr/bin/env python3
"""Prepare and plot the constant Abbrescia q(E,P,g) anchor table."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPOSITORY_ROOT = next(
    parent for parent in HERE.parents if (parent / "pyproject.toml").is_file()
)
sys.path.insert(0, str(REPOSITORY_ROOT / "software" / "src"))

from mrpc_analysis.shared.charge_closure_provenance import (  # noqa: E402
    plot_table_and_runtime,
)

PROVENANCE_JSON = HERE / "charge_closure_provenance.json"
EFFICIENCY_CSV = HERE / "fig12_alice_std_efficiency.csv"
CURRENT_CSV = HERE / "fig12_alice_std_current_raw.csv"
CURRENT_CALIBRATION_CSV = HERE / "fig12_current_axis_calibration.csv"
GAMMA_RATE_CSV = HERE / "fig14_alice_std_gamma_rate_vs_dose.csv"
TABLE_CSV = (
    REPOSITORY_ROOT
    / "configs"
    / "shared"
    / "charge_closures"
    / "abbrescia_2024_alice_std_anchor.csv"
)
PLOT_PNG = HERE / "charge_closure_preparation.png"


def prepare_table() -> tuple[list[tuple[float, float, float, float]], dict]:
    provenance = json.loads(PROVENANCE_JSON.read_text(encoding="utf-8"))
    anchor = provenance["anchor"]
    gamma_data = pd.read_csv(GAMMA_RATE_CSV)
    dose = float(anchor["dose_uGy_h"])
    index = int(np.argmin(np.abs(gamma_data["dose_uGy_h"].to_numpy() - dose)))
    row = gamma_data.iloc[index]
    if abs(float(row.dose_uGy_h) - dose) > 1e-6:
        raise ValueError("ABS=10 anchor dose is not present in the digitized Fig. 14 data")
    gamma_rate = float(row.gamma_cluster_rate_Hz_cm2)
    current_A = float(anchor["delta_voltage_V"]) / float(
        anchor["total_electrode_resistance_ohm"]
    )
    event_rate = gamma_rate * float(anchor["active_area_cm2"])
    q_pC = current_A / event_rate * 1.0e12
    gap_mm = float(provenance["reference_coordinates"]["gap_mm"])
    pressure_mbar = float(provenance["reference_coordinates"]["pressure_mbar"])
    fields = provenance["reference_coordinates"]["field_kV_cm"]
    rows = [(gap_mm, pressure_mbar, float(field), q_pC) for field in fields]
    anchor["gamma_rate_Hz_cm2"] = gamma_rate
    provenance["reference_charge"]["value_pC"] = q_pC
    provenance["derived_charge_pC_per_event_gap"] = q_pC
    provenance["derived_gamma_rate_Hz_cm2_from_digitized_fig14"] = gamma_rate
    provenance["preparation_script"] = (
        "data/measurements/abbrescia_et_al_2024_epjc_84_300/prepare_charge_closure_table.py"
    )
    provenance["preparation_plot"] = (
        "data/measurements/abbrescia_et_al_2024_epjc_84_300/charge_closure_preparation.png"
    )
    return rows, provenance


def write_table(rows: list[tuple[float, float, float, float]]) -> None:
    TABLE_CSV.parent.mkdir(parents=True, exist_ok=True)
    with TABLE_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            ["gap_mm", "pressure_mbar", "field_kV_cm", "q_pC_per_gap"]
        )
        writer.writerows(
            (format(gap, ".15g"), format(pressure, ".15g"),
             format(field, ".15g"), format(charge, ".17g"))
            for gap, pressure, field, charge in rows
        )


def plot_preparation(rows: list[tuple[float, float, float, float]]) -> None:
    efficiency = pd.read_csv(EFFICIENCY_CSV)
    current = pd.read_csv(CURRENT_CSV)
    calibration = pd.read_csv(CURRENT_CALIBRATION_CSV)
    gamma_rate = pd.read_csv(GAMMA_RATE_CSV)
    slope, intercept = np.polyfit(
        calibration["current_axis_raw"],
        calibration["current_density_uA_cm2"],
        1,
    )
    current["current_density_uA_cm2"] = (
        slope * current["current_axis_raw"] + intercept
    )

    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.3), constrained_layout=True)
    ax_current, ax_eff, ax_rate, ax_q = axes.flat
    colors = {"0": "#4C78A8", "10": "#F58518", "2.2": "#54A24B"}
    for setting, group in current.groupby("abs_setting", sort=False):
        key = str(int(float(setting))) if float(setting).is_integer() else str(setting)
        group = group.sort_values("HV_gas_V")
        ax_current.plot(
            group["HV_gas_V"],
            group["current_density_uA_cm2"],
            marker="o",
            markersize=3.5,
            linewidth=1.1,
            color=colors.get(key),
            label=f"ABS={key}",
        )
    ax_current.set(
        xlabel="Corrected gas voltage (V)",
        ylabel="Digitized current density (µA/cm²)",
        title="Original Fig. 12 current digitization",
    )
    ax_current.grid(True, alpha=0.23)
    ax_current.legend(frameon=False, fontsize=8)

    for setting, group in efficiency.groupby("abs_setting", sort=False):
        key = str(int(float(setting))) if float(setting).is_integer() else str(setting)
        group = group.sort_values("HV_gas_V")
        ax_eff.plot(
            group["HV_gas_V"],
            group["efficiency_percent"],
            marker="o",
            markersize=3.5,
            linewidth=1.1,
            color=colors.get(key),
            label=f"ABS={key}",
        )
    ax_eff.set(
        xlabel="Corrected gas voltage (V)",
        ylabel="Efficiency (%)",
        title="Original Fig. 12 efficiency digitization",
    )
    ax_eff.grid(True, alpha=0.23)
    ax_eff.legend(frameon=False, fontsize=8)

    ax_rate.scatter(
        gamma_rate["dose_uGy_h"],
        gamma_rate["gamma_cluster_rate_Hz_cm2"],
        color="#7A5195",
        marker="o",
        label="Digitized Fig. 14 points",
    )
    anchor = json.loads(PROVENANCE_JSON.read_text(encoding="utf-8"))["anchor"]
    ax_rate.scatter(
        [anchor["dose_uGy_h"]],
        [gamma_rate.iloc[np.argmin(np.abs(gamma_rate.dose_uGy_h - anchor["dose_uGy_h"]))]["gamma_cluster_rate_Hz_cm2"]],
        color="#E45756",
        marker="*",
        s=140,
        label="ABS=10 charge anchor",
        zorder=4,
    )
    ax_rate.set(
        xlabel="Digitized dose (µGy/h)",
        ylabel="Gamma-cluster rate (Hz/cm²)",
        title="Original Fig. 14 rate digitization",
    )
    ax_rate.grid(True, alpha=0.23)
    ax_rate.legend(frameon=False, fontsize=8)

    plot_table_and_runtime(
        ax_q,
        closure_id="abbrescia_2024_alice_std_anchor",
        table_path=TABLE_CSV,
        field_max_kV_cm=220.0,
        point_size=65.0,
    )
    q_pC = rows[0][3]
    ax_q.set(
        xlabel="Absolute gas field E (kV/cm)",
        ylabel="Deposited charge q (pC/event/gap)",
        title="Prepared constant closure and runtime lookup",
        xlim=(0.0, 220.0),
        ylim=(0.0, q_pC * 1.22),
    )
    ax_q.text(
        0.04,
        0.94,
        f"ABS=10 anchor: q = {q_pC:.5g} pC\n"
        "constant field, pressure and gap extension",
        transform=ax_q.transAxes,
        va="top",
        fontsize=8,
    )
    ax_q.grid(True, alpha=0.23)
    ax_q.legend(frameon=False, fontsize=7, loc="lower right")

    fig.suptitle("Abbrescia ALICE STD: source data to prepared q(E,P,g)")
    fig.savefig(PLOT_PNG, dpi=200)
    plt.close(fig)


def main() -> None:
    rows, provenance = prepare_table()
    write_table(rows)
    PROVENANCE_JSON.write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    plot_preparation(rows)
    print(f"Wrote {TABLE_CSV}")
    print(f"Saved preparation plot to {PLOT_PNG}")


if __name__ == "__main__":
    main()
