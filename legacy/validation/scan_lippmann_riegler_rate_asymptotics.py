from __future__ import annotations

"""Scan the stationary planar Lippmann-Riegler RPC over irradiation rate.

Purpose
-------
Study whether the self-consistent field-dependent avalanche closure produces an
asymptotic/high-rate floor in the average gas field.

This uses the same 0.3 mm pressure-mapped Lippmann-Riegler q(E) data used by the
Fig. 3b validation. In the planar stationary limit the validated EQS solver is
identical to the DC equation, so the equilibrium can be solved directly and
very cheaply for a dense rate grid.

Important extrapolation convention
----------------------------------
The repository's tabulated closure holds the endpoint charge constant outside
the tabulated E/E0 range. Results are therefore tagged as either inside or
outside the digitized q(E) field domain. The latter must not be interpreted as
physical predictions.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from mrpc_sim.step_1_deposition.lippmann_riegler_lut import SOURCE_CSV


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
SOURCE = SOURCE_CSV
OUT_CSV = REF / "lippmann_riegler_rate_asymptotics_scan.csv"
OUT_FIELD = REF / "lippmann_riegler_rate_asymptotics_field.svg"
OUT_CHARGE = REF / "lippmann_riegler_rate_asymptotics_charge.svg"

PRESSURE_MICRO_MBAR = 970.0
PRESSURE_RATE_MBAR = 1013.0
E0_KV_CM = 100.0

KEY_RATES = {
    "cosmic": 0.013,
    "Riegler-Lippmann 300 Hz/cm2": 300.0,
    "CBM Inner ToF 50 kHz/cm2": 50_000.0,
    "extreme 1 MHz/cm2": 1_000_000.0,
}


def load_pressure_mapped_curve():
    raw = np.genfromtxt(SOURCE, delimiter=",", names=True)
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970_kV_mm = raw["field_kV_per_mm"][sel]
    q_pC = raw["mean_total_signal_charge_pC"][sel]
    field_1013_kV_cm = (
        field_970_kV_mm * (PRESSURE_RATE_MBAR / PRESSURE_MICRO_MBAR) * 10.0
    )
    return field_1013_kV_cm, q_pC


def q_of_E_pC(E_kV_cm, field_kV_cm, q_pC):
    """Repository-compatible endpoint-clamped tabulated q(E)."""
    return np.interp(
        E_kV_cm,
        field_kV_cm,
        q_pC,
        left=q_pC[0],
        right=q_pC[-1],
    )


def equilibrium_field(phi_hz_cm2, field_kV_cm, q_pC):
    """Solve E = E0 - 0.01 Phi q(E) for the validated planar geometry."""
    if phi_hz_cm2 == 0.0:
        return E0_KV_CM

    def residual(E):
        return (
            E
            - E0_KV_CM
            + 0.01 * phi_hz_cm2 * q_of_E_pC(E, field_kV_cm, q_pC)
        )

    lo, hi = -200.0, E0_KV_CM
    if residual(lo) > 0.0 or residual(hi) < 0.0:
        return np.nan

    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if residual(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def main():
    field_table, q_table = load_pressure_mapped_curve()

    rates = np.logspace(-3, 10, 700)
    fields = np.array(
        [equilibrium_field(r, field_table, q_table) for r in rates]
    )
    charges = np.array(
        [q_of_E_pC(E, field_table, q_table) for E in fields]
    )

    table_min_field = float(field_table[0])
    table_min_q = float(q_table[0])
    inside = fields >= table_min_field

    output = pd.DataFrame(
        {
            "flux_Hz_cm2": rates,
            "equilibrium_E_kV_cm": fields,
            "q_pC_per_event": charges,
            "inside_digitized_qE_field_range": inside,
        }
    )
    output.to_csv(OUT_CSV, index=False)

    key_rows = []
    for label, rate in KEY_RATES.items():
        E = equilibrium_field(rate, field_table, q_table)
        q = q_of_E_pC(E, field_table, q_table)
        key_rows.append((label, rate, E, q))

    valid = inside & np.isfinite(fields)
    extrap = (~inside) & np.isfinite(fields)

    fig, ax = plt.subplots(figsize=(8.4, 5.4))
    ax.plot(rates[valid], fields[valid], linewidth=2.0,
            label="within digitized q(E) field range")
    if np.any(extrap):
        ax.plot(rates[extrap], fields[extrap], linestyle="--", linewidth=1.5,
                label="endpoint-clamped extrapolation")
    key_rate_values = np.array([row[1] for row in key_rows])
    key_field_values = np.array([row[2] for row in key_rows])
    ax.scatter(key_rate_values, key_field_values, s=38, zorder=4,
               label="key project rates")
    for label, rate, E, _ in key_rows:
        ax.annotate(
            f"{label}\n{E:.2f} kV/cm",
            (rate, E),
            xytext=(6, 7),
            textcoords="offset points",
            fontsize=8.0,
        )
    ax.axhline(
        table_min_field,
        linestyle=":",
        linewidth=1.2,
        label=f"lowest digitized field: {table_min_field:.2f} kV/cm",
    )
    ax.set_xscale("log")
    ax.set_xlabel("Irradiation rate [Hz/cm2]")
    ax.set_ylabel("Self-consistent equilibrium field [kV/cm]")
    ax.set_title("Lippmann-Riegler planar RPC: high-rate equilibrium-field scan")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(frameon=False, fontsize=8.3)
    fig.tight_layout()
    fig.savefig(OUT_FIELD)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 5.4))
    ax.plot(rates[valid], charges[valid], linewidth=2.0,
            label="self-consistent q(E)")
    if np.any(extrap):
        ax.plot(rates[extrap], charges[extrap], linestyle="--", linewidth=1.5,
                label="endpoint-clamped extrapolation")
    ax.scatter(
        key_rate_values,
        np.array([row[3] for row in key_rows]),
        s=38,
        zorder=4,
        label="key project rates",
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Irradiation rate [Hz/cm2]")
    ax.set_ylabel("Mean deposited charge q(E) [pC/event]")
    ax.set_title("Charge suppression driving the apparent high-rate plateau")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(frameon=False, fontsize=8.3)
    fig.tight_layout()
    fig.savefig(OUT_CHARGE)
    plt.close(fig)

    rate_at_table_edge = (
        (E0_KV_CM - table_min_field) / (0.01 * table_min_q)
    )

    print("key operating points")
    for label, rate, E, q in key_rows:
        print(f"  {label:30s} rate={rate:g}  E={E:.6f} kV/cm  q={q:.6g} pC")
    print(f"lowest digitized field: {table_min_field:.6f} kV/cm")
    print(f"rate reaching table edge: {rate_at_table_edge:.6e} Hz/cm2")
    print(OUT_CSV)
    print(OUT_FIELD)
    print(OUT_CHARGE)


if __name__ == "__main__":
    main()
