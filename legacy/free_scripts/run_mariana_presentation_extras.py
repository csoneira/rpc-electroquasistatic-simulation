#!/usr/bin/env python3
from __future__ import annotations

"""Generate presentation figures directly from the production model/data path.

This complements ``run_mariana_presentation_campaign.py`` with figures that are
needed by the Mariana narrative but were previously only available as ad-hoc
presentation placeholders: the q(E,gap) LUT itself, a production-solver
fishing-line field map, and a planar production-EQS resistivity/rate scan.
"""

from copy import deepcopy
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.geometry2d import spacer_centers_by_gap_mm
from mrpc_sim.step_1_deposition.lippmann_riegler_lut import charge_pC, source_curves
from mrpc_sim.step_2_eqs_evolution.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model

DEFAULT_CFG = REPO_ROOT / "configs/global/defaults/default.json"


def savefig(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_qeg_lut(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.4, 5.8), constrained_layout=True)
    E = np.linspace(35.0, 190.0, 800)
    styles = {
        0.1: ("-", 1.8),
        0.2: ("--", 1.8),
        0.3: ("-.", 1.8),
        0.17: (":", 2.2),
    }
    for gap in (0.1, 0.2, 0.3, 0.17):
        ls, lw = styles[gap]
        q = charge_pC(
            E,
            gap,
            pressure_mbar=1013.0,
            low_field_turnoff_width_kV_cm=2.0,
        )
        label = f"{gap:g} mm LUT" if gap != 0.17 else "0.17 mm interpolated LUT (DFH study)"
        ax.plot(E, q, linestyle=ls, linewidth=lw, label=label)

    for gap, (Es, qs) in sorted(source_curves().items()):
        ax.scatter(Es, qs, s=30, zorder=5, label=f"{gap:g} mm digitized source points")

    ax.set_yscale("log")
    ax.set_ylim(1e-8, 1e3)
    ax.set_xlim(35.0, 190.0)
    ax.set_xlabel("Electric field at 1013 mbar [kV/cm]")
    ax.set_ylabel("Mean deposited/signal charge q [pC]")
    ax.set_title("Lippmann-Riegler q(E, gap) data and production LUT")
    ax.grid(True, which="both", alpha=0.22)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    savefig(fig, out / "05_lippmann_riegler_qEg_lut.svg")


def gap_bounds_mm(cfg: dict) -> list[tuple[float, float]]:
    g = cfg["geometry"]
    glass = float(g["glass_thickness_mm"])
    gap = float(g["gap_mm"])
    bounds: list[tuple[float, float]] = []
    z = 0.0
    for plate in range(int(g["n_gaps"]) + 1):
        z += glass
        if plate < int(g["n_gaps"]):
            bounds.append((z, z + gap))
            z += gap
    return bounds


def make_fishing_line_field(out: Path) -> None:
    cfg = load_config(DEFAULT_CFG)
    cfg = deepcopy(cfg)
    cfg["rate_loading"]["deposited_charge_model"] = "zero"
    rho = float(cfg["electrical"]["rho_low_ohm_cm"])
    model = build_operating_point_model(cfg, rho, 0.0, "aligned", "fishing_line")
    V = model.initial_state()
    _, _, Emag = model.field_elements(V)
    gas = model.region_elem == 1
    reduced = 100.0 * (Emag / model.E0 - 1.0)

    gap_index = int(cfg["geometry"]["n_gaps"]) // 2
    center_x = float(spacer_centers_by_gap_mm(cfg, "aligned")[gap_index][0])
    z0, z1 = gap_bounds_mm(cfg)[gap_index]
    center_z = 0.5 * (z0 + z1)
    radius = 0.5 * float(cfg["temporal2d"]["fishing_line_diameter_mm"])

    x = 0.5 * (model.x[:-1] + model.x[1:]) * 1e3
    z = 0.5 * (model.z[:-1] + model.z[1:]) * 1e3
    xmask = (x >= center_x - 2.0) & (x <= center_x + 2.0)
    zmask = (z >= z0 - 0.45) & (z <= z1 + 0.45)
    sub = reduced[np.ix_(zmask, xmask)]
    subgas = gas[np.ix_(zmask, xmask)]
    values = sub[subgas]
    robust = float(np.percentile(np.abs(values), 98.0)) if values.size else 20.0
    span = max(5.0, min(120.0, robust))

    fig, ax = plt.subplots(figsize=(8.8, 5.2), constrained_layout=True)
    pcm = ax.pcolormesh(
        x[xmask],
        z[zmask],
        np.ma.masked_where(~subgas, sub),
        shading="nearest",
        cmap="seismic",
        norm=TwoSlopeNorm(vmin=-span, vcenter=0.0, vmax=span),
    )
    ax.add_patch(
        Circle(
            (center_x, center_z),
            radius,
            facecolor="0.35",
            edgecolor="black",
            linewidth=0.7,
            zorder=5,
        )
    )
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title("Source-free local field around a circular fishing-line spacer")
    ax.grid(True, alpha=0.18)
    cb = fig.colorbar(pcm, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("100 (|E|/E0 - 1) [%]")
    ax.text(
        0.01,
        0.01,
        "Pointwise tangent-contact maxima are mesh/contact-model sensitive",
        transform=ax.transAxes,
        fontsize=8,
        va="bottom",
        ha="left",
        bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "none"},
    )
    savefig(fig, out / "07_fishing_line_reduced_field_map.svg")


def planar_cfg(voltage_V: float = 2500.0) -> dict:
    return {
        "geometry": {
            "n_gaps": 1,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.7,
            "domain_mm": 10.0,
            "spacer_width_mm": 1.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        },
        "electrical": {
            "epsilon_r_glass": 7.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 3.2,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
            "voltage_per_gap_V": float(voltage_V),
        },
        "temporal2d": {"fishing_line_diameter_mm": 0.25},
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
            "lippmann_riegler_qEg_lut": {
                "pressure_mbar": 1013.0,
                "low_field_turnoff_width_kV_cm": 2.0,
                "derivative_step_kV_cm": 0.001,
            },
        },
        "avalanche": {},
    }


def solve_stationary_ratio(rho_ohm_cm: float, rates: np.ndarray) -> list[float]:
    cfg = planar_cfg()
    rho_ohm_m = float(rho_ohm_cm) / 100.0
    x = np.array([0.0, 0.01])
    z = np.array([0.0, 0.0007, 0.00095, 0.00165])
    model = RPC2DNodalTemporal(
        x,
        z,
        layout="aligned",
        spacer_shape="disk",
        rho_ohm_m=rho_ohm_m,
        flux_Hz_cm2=float(rates[0]),
        cfg=cfg,
    )
    V = model.initial_state()
    ratios: list[float] = []
    for rate in rates:
        model.flux_Hz_cm2 = float(rate)
        V = model.implicit_step(V, 1e30, tol=1e-10, max_iter=100)
        E = np.abs(model.gap_effective_fields(V)[0])
        ratios.append(float(np.mean(E) / model.E0))
    return ratios


def make_resistivity_rate_eqs(out: Path) -> None:
    rates = np.unique(np.r_[np.logspace(-2, 6, 49), 5e4])
    rhos = [2.1e10, 1.0e11, 5.0e11, 1.3e12]
    labels = [
        "2.1e10 Ω cm (low-R)",
        "1e11 Ω cm",
        "5e11 Ω cm",
        "1.3e12 Ω cm (float-glass scale)",
    ]
    rows: list[dict] = []
    fig, ax = plt.subplots(figsize=(9.3, 5.4), constrained_layout=True)
    for rho, label in zip(rhos, labels):
        ratios = np.asarray(solve_stationary_ratio(rho, rates))
        reduced = 100.0 * (ratios - 1.0)
        ax.semilogx(rates, reduced, marker="o", markersize=2.8, linewidth=1.2, label=label)
        for rate, ratio, red in zip(rates, ratios, reduced):
            rows.append(
                {
                    "rate_Hz_cm2": float(rate),
                    "rho_ohm_cm": float(rho),
                    "E_over_E0": float(ratio),
                    "reduced_field_percent": float(red),
                    "solver": "production RPC2DNodalTemporal stationary dt->infinity",
                }
            )
    ax.axvline(5e4, linestyle="--", linewidth=1.0, label="50 kHz/cm²")
    ax.set_xlabel("Irradiation rate [Hz/cm²]")
    ax.set_ylabel("100 (E/E0 - 1) [%]")
    ax.set_title("Production planar EQS: rate capability versus glass resistivity")
    ax.grid(True, which="both", alpha=0.24)
    ax.legend(fontsize=8)
    savefig(fig, out / "07_reduced_field_vs_rate_by_resistivity_eqs.svg")
    pd.DataFrame(rows).to_csv(out / "07_reduced_field_vs_rate_by_resistivity_eqs.csv", index=False)


def main() -> None:
    out = REPO_ROOT / "docs/documentation/publication/mariana_presentation_results"
    out.mkdir(parents=True, exist_ok=True)
    make_qeg_lut(out)
    make_fishing_line_field(out)
    make_resistivity_rate_eqs(out)
    print(f"Mariana extra model-derived figures written to {out}")


if __name__ == "__main__":
    main()
