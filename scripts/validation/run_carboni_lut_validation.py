#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mrpc_sim.lippmann_riegler_lut import (
    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    build_lut,
    charge_pC,
    fitted_gap_field_scaling_alpha,
    low_field_support_edge_kV_cm,
    source_curves,
)


def stationary_current(V0_V, flux_Hz_cm2, gap_mm, area_cm2, R_ohm):
    """Stationary planar fixed point I=Phi*S*q(E), Vgap=V0-RI."""
    gap_cm = gap_mm / 10.0
    Emax = V0_V / (1000.0 * gap_cm)
    if flux_Hz_cm2 == 0:
        return Emax, 0.0

    def residual(E):
        I = flux_Hz_cm2 * area_cm2 * float(charge_pC(E, gap_mm)) * 1e-12
        return E * 1000.0 * gap_cm + I * R_ohm - V0_V

    f_hi = residual(Emax)
    if abs(f_hi) <= 1e-12:
        E = Emax
    else:
        E = brentq(residual, 0.0, Emax, xtol=1e-11, rtol=1e-11)
    I = flux_Hz_cm2 * area_cm2 * float(charge_pC(E, gap_mm)) * 1e-12
    return E, I


def dashed_guide_with_points(ax, xguide, yguide, xpts, ypts, label):
    ax.plot(
        xguide,
        yguide,
        "--",
        alpha=0.50,
        linewidth=1.8,
        label=f"{label} model guide",
    )
    ax.scatter(xpts, ypts, s=34, zorder=5, label=f"{label} solved points")


def main():
    out = REPO / "results" / "validation" / "carboni_lut"
    out.mkdir(parents=True, exist_ok=True)

    lut = build_lut()
    lut.to_csv(out / "lippmann_riegler_qEg_lut_1013mbar.csv", index=False)

    # q(E,gap) family. Curves are model guides; source data are explicit markers.
    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    Eplot = np.linspace(20, 150, 600)
    for gap in [0.1, 0.15, 0.2, 0.25, 0.3, 0.5, 1.0, 2.0]:
        ax.plot(
            Eplot,
            charge_pC(Eplot, gap),
            "--",
            alpha=0.55,
            linewidth=1.7,
            label=f"{gap:g} mm LUT",
        )
    for gap, (E, q) in source_curves().items():
        ax.scatter(E, q, s=28, zorder=5, label=f"{gap:g} mm source points")
    ax.set_yscale("symlog", linthresh=1e-12)
    ax.set_xlim(20, 150)
    ax.set_ylim(-1e-13, 1e4)
    ax.set_xlabel("Electric field at 1013 mbar [kV/cm]")
    ax.set_ylabel("Mean charge q [pC]")
    ax.set_title("Lippmann-Riegler q(E, gap) LUT with smooth low-field turn-off")
    ax.grid(True, which="both", alpha=0.18)
    ax.legend(frameon=False, ncol=2, fontsize=8.2)
    fig.tight_layout()
    fig.savefig(out / "lippmann_riegler_qEg_lut_curves.png", dpi=240)
    plt.close(fig)

    # Riegler/Lippmann geometry: quantitative geometry, qualitative Carboni mechanism.
    Rr = 1e10 * 0.003 / 9e-4
    rates = np.array([
        0.013, 100, 300, 600, 1e4, 5e4, 1e6, 1e8,
        1e9, 1e10, 1e11, 1e12, 1e13, 1e14,
    ])
    pts = np.array([[p, *stationary_current(3000.0, p, 0.3, 9.0, Rr)] for p in rates])
    rdf = pd.DataFrame(
        {"flux_Hz_cm2": pts[:, 0], "Egap_kV_cm": pts[:, 1], "I_nA": pts[:, 2] * 1e9}
    )
    rdf.to_csv(out / "riegler_carboni_mechanism_points.csv", index=False)
    guide = np.logspace(np.log10(rates.min()), np.log10(rates.max()), 240)
    Ig = np.array([stationary_current(3000.0, p, 0.3, 9.0, Rr)[1] * 1e9 for p in guide])
    fig, ax = plt.subplots(figsize=(8.3, 5.2))
    dashed_guide_with_points(ax, guide, Ig, rdf.flux_Hz_cm2, rdf.I_nA, "Riegler/Lippmann")
    ax.set_xscale("log")
    ax.set_xlabel("Flux [Hz/cm²]")
    ax.set_ylabel("HV-source current [nA] (9 cm²)")
    ax.set_title("Qualitative Carboni mechanism — Riegler/Lippmann geometry")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "riegler_current_vs_flux_lut.png", dpi=240)
    plt.close(fig)

    # Carboni geometry: 50x50 cm2, 2 mm gap, two 2 mm plates.
    # rho=6e11 ohm cm gives R=96 Mohm, within the measured Fig. 6 scale.
    area = 2500.0
    rho = 6e11
    d_cm = 0.2
    Rc = 2.0 * rho * d_cm / area
    rates_c = np.array([
        1, 3, 10, 30, 100, 300, 1e3, 3e3, 1e4, 3e4, 1e5,
        3e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12,
    ])
    rows = []
    fig, ax = plt.subplots(figsize=(8.3, 5.2))
    for V0 in [10000.0, 10800.0]:
        vals = np.array([[p, *stationary_current(V0, p, 2.0, area, Rc)] for p in rates_c])
        rows.extend((V0, *row) for row in vals)
        g = np.logspace(0, 12, 220)
        Iguide = np.array([stationary_current(V0, p, 2.0, area, Rc)[1] * 1e6 for p in g])
        dashed_guide_with_points(
            ax,
            g,
            Iguide,
            vals[:, 0],
            vals[:, 2] * 1e6,
            f"V₀={V0/1000:g} kV",
        )
    cdf = pd.DataFrame(
        rows,
        columns=["V0_V", "effective_flux_Hz_cm2", "Egap_kV_cm", "I_A"],
    )
    cdf["I_uA"] = cdf.I_A * 1e6
    cdf.to_csv(out / "carboni_geometry_current_vs_flux_points.csv", index=False)
    ax.set_xscale("log")
    ax.set_xlabel("Effective avalanche-trigger flux density [Hz/cm²]")
    ax.set_ylabel("HV-source current [µA]")
    ax.set_title("Qualitative Carboni current saturation in the Carboni geometry")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out / "carboni_geometry_current_vs_flux_lut.png", dpi=240)
    plt.close(fig)

    # Carboni-style I-V comparison at two arbitrary effective irradiation levels.
    # The levels are intentionally not mapped to GIF 1/Abs.
    iv_rates = [1e6, 1e10]
    Vpts = np.arange(8000.0, 11000.1, 250.0)
    iv_rows = []
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    for rate in iv_rates:
        vals = np.array([[V, *stationary_current(V, rate, 2.0, area, Rc)] for V in Vpts])
        iv_rows.extend((rate, *row) for row in vals)
        vg = np.linspace(8000.0, 11000.0, 140)
        Iguide = np.array([stationary_current(V, rate, 2.0, area, Rc)[1] * 1e6 for V in vg])
        dashed_guide_with_points(
            ax,
            vg / 1000.0,
            Iguide,
            vals[:, 0] / 1000.0,
            vals[:, 2] * 1e6,
            f"Φeff={rate:g}",
        )
    ivdf = pd.DataFrame(
        iv_rows,
        columns=["effective_flux_Hz_cm2", "V0_V", "Egap_kV_cm", "I_A"],
    )
    ivdf["I_uA"] = ivdf.I_A * 1e6
    ivdf.to_csv(out / "carboni_geometry_IV_points.csv", index=False)
    ax.set_xlabel("Applied voltage V₀ [kV]")
    ax.set_ylabel("HV-source current [µA]")
    ax.set_title("Carboni-style I–V at two effective irradiation levels — qualitative")
    ax.grid(True, alpha=0.2)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out / "carboni_geometry_IV_two_rates.png", dpi=240)
    plt.close(fig)

    edge_03 = low_field_support_edge_kV_cm(0.3)
    edge_20 = low_field_support_edge_kV_cm(2.0)
    width = DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM
    print(f"LUT gap-scaling alpha = {fitted_gap_field_scaling_alpha():.6f}")
    print(f"Smooth low-field turnoff width = {width:.1f} kV/cm")
    print(f"0.3 mm off field = {edge_03 - width:.3f} kV/cm")
    print(f"2.0 mm provisional off field = {edge_20 - width:.3f} kV/cm")
    print(f"Carboni geometry R = {Rc/1e6:.1f} Mohm")
    print("Carboni comparison is qualitative only; no 1/Abs -> flux normalization is fitted.")
    print(out)


if __name__ == "__main__":
    main()
