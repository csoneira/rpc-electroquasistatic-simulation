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
    build_lut,
    charge_pC,
    fitted_gap_field_scaling_alpha,
    source_curves,
)


def stationary_current(V0_V, flux_Hz_cm2, gap_mm, area_cm2, R_ohm):
    gap_cm = gap_mm / 10.0
    Emax = V0_V / (1000.0 * gap_cm)
    if flux_Hz_cm2 == 0:
        return Emax, 0.0

    def residual(E):
        I = flux_Hz_cm2 * area_cm2 * float(charge_pC(E, gap_mm)) * 1e-12
        return E * 1000.0 * gap_cm + I * R_ohm - V0_V

    E = brentq(residual, 1e-8, Emax, xtol=1e-12, rtol=1e-12)
    I = flux_Hz_cm2 * area_cm2 * float(charge_pC(E, gap_mm)) * 1e-12
    return E, I


def dashed_guide_with_points(ax, xguide, yguide, xpts, ypts, label):
    ax.plot(xguide, yguide, "--", alpha=0.55, linewidth=1.8, label=f"{label} guide")
    ax.scatter(xpts, ypts, s=34, zorder=5, label=f"{label} solved points")


def main():
    out = REPO / "results" / "validation" / "carboni_lut"
    out.mkdir(parents=True, exist_ok=True)

    lut = build_lut()
    lut.to_csv(out / "lippmann_riegler_qEg_lut_1013mbar.csv", index=False)

    # q(E,gap) family. Curves are guides; native digitized points are explicit markers.
    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    Eplot = np.linspace(25, 150, 500)
    for gap in [0.1, 0.15, 0.2, 0.25, 0.3, 0.5, 1.0, 2.0]:
        ax.plot(Eplot, charge_pC(Eplot, gap), "--", alpha=0.58, linewidth=1.7, label=f"{gap:g} mm LUT")
    for gap, (E, q) in source_curves().items():
        ax.scatter(E, q, s=28, zorder=5, label=f"{gap:g} mm source points")
    ax.set_yscale("log"); ax.set_xlim(25, 150); ax.set_ylim(1e-10, 1e4)
    ax.set_xlabel("Electric field at 1013 mbar [kV/cm]")
    ax.set_ylabel("Mean charge q [pC]")
    ax.set_title("Provisional Lippmann-Riegler q(E, gap) LUT")
    ax.grid(True, which="both", alpha=0.18); ax.legend(frameon=False, ncol=2, fontsize=8.2)
    fig.tight_layout(); fig.savefig(out / "lippmann_riegler_qEg_lut_curves.png", dpi=240); plt.close(fig)

    # Riegler/Lippmann geometry.
    Rr = 1e10 * 0.003 / 9e-4
    rates = np.array([0.013, 100, 300, 600, 1e4, 5e4, 1e6, 1e8, 1e9, 1e10, 1e11, 1e12])
    pts = np.array([[p, *stationary_current(3000.0, p, 0.3, 9.0, Rr)] for p in rates])
    rdf = pd.DataFrame({"flux_Hz_cm2": pts[:,0], "Egap_kV_cm": pts[:,1], "I_nA": pts[:,2]*1e9})
    rdf.to_csv(out / "riegler_carboni_mechanism_points.csv", index=False)
    guide = np.logspace(np.log10(rates.min()), np.log10(rates.max()), 500)
    Ig = np.array([stationary_current(3000.0, p, 0.3, 9.0, Rr)[1]*1e9 for p in guide])
    fig, ax = plt.subplots(figsize=(8.3,5.2)); dashed_guide_with_points(ax, guide, Ig, rdf.flux_Hz_cm2, rdf.I_nA, "Riegler/Lippmann")
    ax.set_xscale("log"); ax.set_xlabel("Flux [Hz/cm²]"); ax.set_ylabel("HV-source current [nA] (9 cm²)")
    ax.set_title("Carboni-type current saturation — Riegler/Lippmann geometry"); ax.grid(True, which="both", alpha=0.2); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(out / "riegler_current_vs_flux_lut.png", dpi=240); plt.close(fig)

    # Carboni geometry: 50x50 cm2, 2 mm gap, two 2 mm plates; representative rho=6e11 ohm cm.
    area = 2500.0; rho = 6e11; d_cm = 0.2; Rc = 2.0 * rho * d_cm / area
    rates_c = np.array([1,3,10,30,100,300,1e3,3e3,1e4,3e4,1e5])
    rows=[]
    fig, ax = plt.subplots(figsize=(8.3,5.2))
    for V0 in [10000.0, 10800.0]:
        vals = np.array([[p, *stationary_current(V0,p,2.0,area,Rc)] for p in rates_c])
        rows.extend((V0, *row) for row in vals)
        g = np.logspace(0,5,450)
        Ig = np.array([stationary_current(V0,p,2.0,area,Rc)[1]*1e6 for p in g])
        dashed_guide_with_points(ax, g, Ig, vals[:,0], vals[:,2]*1e6, f"{V0/1000:g} kV")
    cdf = pd.DataFrame(rows, columns=["V0_V","effective_flux_Hz_cm2","Egap_kV_cm","I_A"])
    cdf["I_uA"] = cdf.I_A*1e6; cdf.to_csv(out / "carboni_geometry_current_vs_flux_points.csv", index=False)
    ax.set_xscale("log"); ax.set_xlabel("Effective avalanche-trigger flux density [Hz/cm²]"); ax.set_ylabel("HV-source current [µA]")
    ax.set_title("Carboni mechanism in Carboni geometry using extrapolated q(E,gap) LUT")
    ax.grid(True, which="both", alpha=0.2); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(out / "carboni_geometry_current_vs_flux_lut.png", dpi=240); plt.close(fig)

    print(f"LUT gap-scaling alpha = {fitted_gap_field_scaling_alpha():.6f}")
    print(f"Carboni geometry R = {Rc/1e6:.1f} Mohm")
    print(f"q(2 mm, 50 kV/cm) = {float(charge_pC(50,2.0)):.3f} pC")
    print(out)


if __name__ == "__main__":
    main()
