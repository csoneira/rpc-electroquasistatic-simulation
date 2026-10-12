#!/usr/bin/env python3
from __future__ import annotations

"""Carboni qualitative validation with the canonical production EQS solver.

Physics points in this script are *not* generated from Vgap=V0-RI. Every
current is obtained by the same stationary Step-2 path exposed by
``SlowRPCSimulation`` and by evaluating imposed-HV Dirichlet reaction currents.
"""

from io import StringIO
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mrpc_sim.hv_reaction import backward_euler_reaction, direct_boundary_flux_reaction
from mrpc_sim.lippmann_riegler_lut import (
    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    low_field_support_edge_kV_cm,
)
from mrpc_sim.simulation import DirectRPC2DSpec, SlowRPCSimulation


# Carboni 2003 chamber scale: 2 mm gas, two 2 mm bakelite plates, 50 x 50 cm2.
GAP_MM = 2.0
PLATE_MM = 2.0
AREA_CM2 = 2500.0
AREA_M2 = AREA_CM2 * 1e-4
RHO_OHM_M = 6.0e9  # 6e11 ohm cm

# The production model has a fixed out-of-plane depth of 1 m. For this exactly
# planar problem, x=0.25 m and depth=1 m gives the historical 0.25 m2 area.
DOMAIN_M = AREA_M2


def config(V0_V: float) -> dict:
    return {
        "geometry": {
            "n_gaps": 1,
            "gap_mm": GAP_MM,
            "glass_thickness_mm": PLATE_MM,
            "domain_mm": DOMAIN_M * 1e3,
            "spacer_width_mm": 1.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        },
        "electrical": {
            "epsilon_r_glass": 5.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 1.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
            "voltage_per_gap_V": float(V0_V),
        },
        "temporal2d": {"fishing_line_diameter_mm": GAP_MM},
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
            "lippmann_riegler_qEg_lut": {
                "pressure_mbar": 1013.0,
                "low_field_turnoff_width_kV_cm": DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
                "derivative_step_kV_cm": 1e-3,
            },
        },
        "avalanche": {},
    }


def carboni_spec(V0_V: float, flux_Hz_cm2: float = 0.0) -> DirectRPC2DSpec:
    # Exact material interfaces are explicit z nodes: glass | gas | glass.
    return DirectRPC2DSpec(
        cfg=config(V0_V),
        point_id="carboni_2003",
        label="Carboni 2003 planar RPC",
        x_nodes_m=np.array([0.0, DOMAIN_M]),
        z_nodes_m=np.array([0.0, 0.002, 0.004, 0.006]),
        layout="aligned",
        spacer_shape="disk",
        rho_ohm_m=RHO_OHM_M,
        rate_hz_cm2=float(flux_Hz_cm2),
    )


def stationary(V0_V: float, flux_Hz_cm2: float, start=None) -> dict:
    """Stationary solution through the canonical Step-2 numerical path."""
    solved = SlowRPCSimulation(carboni_spec(V0_V, flux_Hz_cm2)).solve_stationary(
        initial_potential_V=start,
        tol_V=1e-10,
        max_iter=120,
    )
    m = solved.model
    V = solved.V
    rx = backward_euler_reaction(m, V, V, 1.0)
    direct = direct_boundary_flux_reaction(m, V, V, 1.0)
    Egap = float(np.mean(m.gap_effective_fields(V)[0]) / 1e5)
    return {
        "V": V,
        "Egap_kV_cm": Egap,
        "I_plus_A": float(rx["I_plus_A"]),
        "I_minus_A": float(rx["I_minus_A"]),
        "I_plus_direct_A": float(direct["I_plus_A"]),
        "I_minus_direct_A": float(direct["I_minus_A"]),
        "free_residual_max_A": float(rx["free_residual_max_A"]),
        "global_residual_sum_A": float(rx["global_residual_sum_A"]),
    }


def scan_flux(V0_V: float, rates) -> pd.DataFrame:
    rates = np.asarray(sorted(set(float(x) for x in rates)))
    V = None
    rows = []
    for rate in rates:
        r = stationary(V0_V, float(rate), V)
        V = r.pop("V")
        rows.append({"V0_V": V0_V, "flux_Hz_cm2": rate, **r})
    return pd.DataFrame(rows)


def solve_at(V0_V: float, rate: float) -> dict:
    """Independent canonical solve with flux continuation."""
    r = stationary(V0_V, 0.0)
    V = r["V"]
    if rate > 0:
        first = max(1.0, rate * 1e-7)
        for f in np.geomspace(first, rate, 14):
            r = stationary(V0_V, float(f), V)
            V = r["V"]
    return r


def validate(df: pd.DataFrame, label: str) -> None:
    plus = df.I_plus_A.to_numpy(float)
    minus = df.I_minus_A.to_numpy(float)
    direct = df.I_plus_direct_A.to_numpy(float)

    # At avalanche-off points both terminal currents are numerically ~0, so a
    # purely relative current-conservation metric is ill-defined. Use a mixed
    # absolute/relative tolerance instead.
    terminal_scale = np.maximum.reduce([np.abs(plus), np.abs(minus), np.full_like(plus, 1e-9)])
    conservation_abs = np.abs(plus + minus)
    direct_abs = np.abs(plus - direct)
    conservation_limit = 1e-12 + 1e-8 * terminal_scale
    direct_limit = 1e-12 + 1e-8 * terminal_scale

    if np.any(conservation_abs > conservation_limit):
        i = int(np.argmax(conservation_abs / conservation_limit))
        raise RuntimeError(
            f"{label}: terminal KCL failed at row {i}: "
            f"|I+ + I-|={conservation_abs[i]:.3e} A, limit={conservation_limit[i]:.3e} A"
        )
    if np.any(direct_abs > direct_limit):
        i = int(np.argmax(direct_abs / direct_limit))
        raise RuntimeError(
            f"{label}: direct/reaction mismatch at row {i}: "
            f"difference={direct_abs[i]:.3e} A, limit={direct_limit[i]:.3e} A"
        )
    if float(df.free_residual_max_A.max()) > 1e-10:
        raise RuntimeError(
            f"{label}: free residual {df.free_residual_max_A.max():.3e} A exceeds tolerance"
        )


def print_csv_block(name: str, df: pd.DataFrame) -> None:
    print(f"BEGIN_{name}")
    print(df.to_csv(index=False), end="")
    print(f"END_{name}")


def main() -> None:
    out = REPO / "results" / "validation" / "carboni_eqs"
    out.mkdir(parents=True, exist_ok=True)

    # --- Carboni Fig. 5 logic: current versus our absolute particle flux. ---
    marker_rates = np.array([
        1e2, 3e2, 1e3, 3e3, 1e4, 3e4, 1e5, 3e5, 1e6, 3e6,
        1e7, 3e7, 1e8, 3e8, 1e9, 3e9, 1e10, 3e10, 1e11, 3e11, 1e12,
    ])
    guide_rates = np.logspace(2, 12, 101)
    all_rates = np.unique(np.r_[marker_rates, guide_rates])

    dense_parts = []
    point_parts = []
    for V0 in (10000.0, 10800.0):
        df = scan_flux(V0, all_rates)
        validate(df, f"flux scan {V0:g} V")
        dense_parts.append(df)
        point_parts.append(df[np.isin(df.flux_Hz_cm2, marker_rates)].copy())

    dense = pd.concat(dense_parts, ignore_index=True)
    points = pd.concat(point_parts, ignore_index=True)
    dense.to_csv(out / "carboni_eqs_current_vs_flux_dense.csv", index=False)
    points.to_csv(out / "carboni_eqs_current_vs_flux_points.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.1, 5.7))
    for V0, filled in ((10800.0, True), (10000.0, False)):
        d = dense[dense.V0_V == V0]
        p = points[points.V0_V == V0]
        line, = ax.plot(
            d.flux_Hz_cm2,
            np.abs(d.I_plus_A) * 1e6,
            "--",
            alpha=0.52,
            linewidth=1.7,
            label=f"V0={V0/1000:g} kV EQS guide",
        )
        kwargs = dict(marker="o", s=42, zorder=5, linewidths=1.6)
        if filled:
            ax.scatter(p.flux_Hz_cm2, np.abs(p.I_plus_A) * 1e6,
                       facecolors=line.get_color(), edgecolors=line.get_color(),
                       label=f"V0={V0/1000:g} kV EQS points", **kwargs)
        else:
            ax.scatter(p.flux_Hz_cm2, np.abs(p.I_plus_A) * 1e6,
                       facecolors="white", edgecolors=line.get_color(),
                       label=f"V0={V0/1000:g} kV EQS points", **kwargs)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Particle flux [Hz/cm2]")
    ax.set_ylabel("HV-source reaction current |I+| [uA]")
    ax.set_title("Carboni Fig. 5-style test - production EQS solver")
    ax.grid(True, which="both", alpha=0.18)
    ax.legend(frameon=False, fontsize=8.3)
    fig.tight_layout()
    fig.savefig(out / "carboni_fig5_style_production_eqs.png", dpi=250)
    plt.close(fig)

    # --- Carboni Fig. 6 logic: I-V at two high rates differing by factor five. ---
    iv_rates = (1e10, 5e10)
    marker_voltages = np.arange(8000.0, 11000.1, 250.0)
    guide_voltages = np.linspace(8000.0, 11000.0, 61)
    iv_dense_rows = []
    iv_point_rows = []
    for rate in iv_rates:
        for V0 in guide_voltages:
            r = solve_at(float(V0), rate)
            r.pop("V")
            iv_dense_rows.append({"flux_Hz_cm2": rate, "V0_V": V0, **r})
        for V0 in marker_voltages:
            r = solve_at(float(V0), rate)
            r.pop("V")
            iv_point_rows.append({"flux_Hz_cm2": rate, "V0_V": V0, **r})

    iv_dense = pd.DataFrame(iv_dense_rows)
    iv_points = pd.DataFrame(iv_point_rows)
    validate(iv_dense, "I-V dense")
    validate(iv_points, "I-V points")
    iv_dense.to_csv(out / "carboni_eqs_IV_dense.csv", index=False)
    iv_points.to_csv(out / "carboni_eqs_IV_points.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.2, 5.3))
    for rate in iv_rates:
        d = iv_dense[iv_dense.flux_Hz_cm2 == rate]
        p = iv_points[iv_points.flux_Hz_cm2 == rate]
        line, = ax.plot(
            d.V0_V / 1000.0,
            np.abs(d.I_plus_A) * 1e6,
            "--",
            alpha=0.52,
            linewidth=1.7,
            label=f"flux={rate:g} Hz/cm2 EQS guide",
        )
        ax.scatter(
            p.V0_V / 1000.0,
            np.abs(p.I_plus_A) * 1e6,
            s=38,
            zorder=5,
            facecolors=line.get_color(),
            edgecolors=line.get_color(),
            label=f"flux={rate:g} Hz/cm2 EQS points",
        )
    ax.set_xlabel("Applied voltage V0 [kV]")
    ax.set_ylabel("HV-source reaction current |I+| [uA]")
    ax.set_title("Carboni Fig. 6-style I-V - production EQS solver")
    ax.grid(True, alpha=0.18)
    ax.legend(frameon=False, fontsize=8.3)
    fig.tight_layout()
    fig.savefig(out / "carboni_fig6_style_production_eqs.png", dpi=250)
    plt.close(fig)

    R_expected = 2.0 * RHO_OHM_M * (PLATE_MM * 1e-3) / AREA_M2
    edge = low_field_support_edge_kV_cm(GAP_MM)
    summary = pd.DataFrame([{
        "area_cm2": AREA_CM2,
        "rho_ohm_cm": RHO_OHM_M * 100.0,
        "R_expected_Mohm": R_expected / 1e6,
        "gap_mm": GAP_MM,
        "low_field_support_edge_kV_cm": edge,
        "smooth_off_field_kV_cm": edge - DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
        "max_fluxscan_free_residual_A": dense.free_residual_max_A.max(),
        "max_fluxscan_terminal_kcl_A": np.max(np.abs(dense.I_plus_A + dense.I_minus_A)),
        "max_fluxscan_direct_difference_A": np.max(np.abs(dense.I_plus_A - dense.I_plus_direct_A)),
    }])
    summary.to_csv(out / "carboni_eqs_validation_summary.csv", index=False)

    # Print machine-readable solver results into the CI log as a second route
    # to inspect/replot the actual production-solver outputs.
    print_csv_block("CARBONI_EQS_FLUX_POINTS_CSV", points)
    print_csv_block("CARBONI_EQS_IV_POINTS_CSV", iv_points)
    print("CARBONI_EQS_SUMMARY")
    print(summary.to_string(index=False))
    print("All markers were generated by the canonical SlowRPCSimulation stationary solver and HV reaction currents.")


if __name__ == "__main__":
    main()
