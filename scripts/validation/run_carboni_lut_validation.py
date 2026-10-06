#!/usr/bin/env python3
from __future__ import annotations

"""Qualitative Carboni validation using the production distributed EQS solver.

Every plotted marker in the Carboni current-vs-flux and I-V figures is obtained
from ``RPC2DNodalTemporal`` and the external HV current is reconstructed from
the Dirichlet reaction current.  The lumped relation Vgap=V0-RI is NOT used to
generate solver points.

The Carboni chamber is planar and uniform.  The production 2D solver currently
uses a one-metre out-of-plane depth, so a 250 mm-wide x domain represents the
same 0.25 m2 active area as the historical 50x50 cm2 chamber.  In the planar
limit this is an area-equivalent extrusion: the total resistance, source
current, and stationary EQS solution depend on the area, not its aspect ratio.
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mrpc_sim.hv_reaction import (
    backward_euler_reaction,
    direct_boundary_flux_reaction,
)
from mrpc_sim.lippmann_riegler_lut import (
    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    charge_pC,
    low_field_support_edge_kV_cm,
    source_curves,
)
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal


RHO_OHM_M = 6.0e9  # 6e11 ohm cm, Carboni high-rate bakelite scale
GAP_MM = 2.0
PLATE_MM = 2.0
AREA_CM2 = 2500.0
AREA_M2 = AREA_CM2 * 1e-4
DOMAIN_M = 0.25  # depth=1 m in production model -> 0.25 m2 active area


def carboni_cfg(V0_V: float) -> dict:
    """Minimal production-solver configuration for the planar Carboni chamber."""
    return {
        "geometry": {
            "n_gaps": 1,
            "gap_mm": GAP_MM,
            "glass_thickness_mm": PLATE_MM,
            "domain_mm": DOMAIN_M * 1e3,
            "spacer_width_mm": 1.0,
            # Put the required legacy spacer object far outside the active domain.
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        },
        "electrical": {
            # epsilon only affects the capacitive initial state here; the reported
            # stationary current is determined by G and the nonlinear source.
            "epsilon_r_glass": 5.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 1.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
            "voltage_per_gap_V": float(V0_V),
        },
        "temporal2d": {
            "fishing_line_diameter_mm": GAP_MM,
        },
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
            "lippmann_riegler_qEg_lut": {
                "pressure_mbar": 1013.0,
                "low_field_turnoff_width_kV_cm": (
                    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM
                ),
                "derivative_step_kV_cm": 1e-3,
            },
        },
        "avalanche": {},
    }


def make_model(V0_V: float, flux_Hz_cm2: float) -> RPC2DNodalTemporal:
    cfg = carboni_cfg(V0_V)
    # One FV element across x is sufficient because this validation is exactly
    # planar.  The z nodes put both glass/gas interfaces on explicit nodes.
    x = np.array([0.0, DOMAIN_M])
    z = np.array([0.0, 2e-3, 4e-3, 6e-3])
    return RPC2DNodalTemporal(
        x,
        z,
        layout="aligned",
        spacer_shape="disk",
        rho_ohm_m=RHO_OHM_M,
        flux_Hz_cm2=float(flux_Hz_cm2),
        cfg=cfg,
    )


def solve_stationary(model: RPC2DNodalTemporal, Vstart: np.ndarray | None = None):
    """Use the production implicit Newton step in the dt -> infinity limit."""
    if Vstart is None:
        Vstart = model.initial_state()
    # At dt=1e30 s the C/dt term is numerically negligible; the exact production
    # residual becomes G V - I_dep(V)=0 on free nodes.
    V = model.implicit_step(Vstart, 1e30, tol=1e-9, max_iter=80)
    reaction = backward_euler_reaction(model, V, V, 1.0)
    direct = direct_boundary_flux_reaction(model, V, V, 1.0)
    E = model.gap_effective_fields(V)[0]
    return {
        "V": V,
        "Egap_kV_cm": float(np.mean(E) / 1e5),
        "I_plus_A": float(reaction["I_plus_A"]),
        "I_minus_A": float(reaction["I_minus_A"]),
        "I_plus_direct_A": float(direct["I_plus_A"]),
        "I_minus_direct_A": float(direct["I_minus_A"]),
        "free_residual_max_A": float(reaction["free_residual_max_A"]),
        "global_residual_sum_A": float(reaction["global_residual_sum_A"]),
    }


def solve_rate_scan(V0_V: float, rates) -> pd.DataFrame:
    rates = np.array(sorted(set(float(v) for v in rates)), dtype=float)
    model = make_model(V0_V, rates[0])
    V = None
    rows = []
    for rate in rates:
        model.flux_Hz_cm2 = float(rate)
        result = solve_stationary(model, V)
        V = result.pop("V")
        rows.append({"V0_V": V0_V, "flux_Hz_cm2": rate, **result})
    return pd.DataFrame(rows)


def solve_one_with_flux_continuation(V0_V: float, target_rate: float):
    model = make_model(V0_V, 0.0)
    V = solve_stationary(model)["V"]
    if target_rate <= 0.0:
        result = solve_stationary(model, V)
        return result
    # Continuation avoids asking Newton to jump directly into the steep turn-off.
    start = max(1.0, target_rate * 1e-6)
    ladder = np.geomspace(start, target_rate, 10)
    for rate in ladder:
        model.flux_Hz_cm2 = float(rate)
        result = solve_stationary(model, V)
        V = result["V"]
    return result


def validate_reactions(df: pd.DataFrame):
    scale = np.maximum(np.abs(df.I_plus_A.to_numpy()), 1e-18)
    conservation = np.abs(df.I_plus_A + df.I_minus_A) / scale
    independent = np.abs(df.I_plus_A - df.I_plus_direct_A) / scale
    if np.max(conservation) > 1e-8:
        raise RuntimeError(f"HV reaction conservation failed: {np.max(conservation):.3e}")
    if np.max(independent) > 1e-8:
        raise RuntimeError(f"direct/reaction current check failed: {np.max(independent):.3e}")
    if np.max(df.free_residual_max_A) > 1e-10:
        raise RuntimeError("stationary free-node residual is too large")


def main():
    out = REPO / "results" / "validation" / "carboni_eqs"
    out.mkdir(parents=True, exist_ok=True)

    # Keep the q(E,gap) source/extrapolation visible beside the solver result.
    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    Eplot = np.linspace(20.0, 150.0, 600)
    for gap in [0.1, 0.15, 0.2, 0.25, 0.3, 0.5, 1.0, 2.0]:
        ax.plot(
            Eplot,
            charge_pC(Eplot, gap),
            "--",
            alpha=0.55,
            linewidth=1.6,
            label=f"{gap:g} mm LUT",
        )
    for gap, (E, q) in source_curves().items():
        ax.scatter(E, q, s=28, zorder=5, label=f"{gap:g} mm source points")
    ax.set_yscale("symlog", linthresh=1e-12)
    ax.set_xlim(20.0, 150.0)
    ax.set_ylim(-1e-13, 1e4)
    ax.set_xlabel("Electric field at 1013 mbar [kV/cm]")
    ax.set_ylabel("Mean charge q [pC]")
    ax.set_title("Lippmann-Riegler q(E, gap) LUT used by the EQS solver")
    ax.grid(True, which="both", alpha=0.18)
    ax.legend(frameon=False, ncol=2, fontsize=8.1)
    fig.tight_layout()
    fig.savefig(out / "qEg_lut_used_by_eqs.png", dpi=240)
    plt.close(fig)

    # Carboni Fig. 5 logic: actual production-EQS points at two fixed voltages.
    marker_rates = np.array([
        1e2, 3e2, 1e3, 3e3, 1e4, 3e4, 1e5, 3e5,
        1e6, 3e6, 1e7, 3e7, 1e8, 3e8, 1e9, 3e9,
        1e10, 3e10, 1e11, 3e11, 1e12,
    ])
    guide_rates = np.logspace(2, 12, 121)
    all_rates = np.unique(np.r_[marker_rates, guide_rates])

    scans = []
    marker_frames = []
    for V0 in [10000.0, 10800.0]:
        scan = solve_rate_scan(V0, all_rates)
        validate_reactions(scan)
        scans.append(scan)
        markers = scan[np.isin(scan.flux_Hz_cm2, marker_rates)].copy()
        marker_frames.append(markers)
    full = pd.concat(scans, ignore_index=True)
    points = pd.concat(marker_frames, ignore_index=True)
    full.to_csv(out / "carboni_eqs_current_vs_flux_dense.csv", index=False)
    points.to_csv(out / "carboni_eqs_current_vs_flux_points.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.1, 5.7))
    for V0, filled in [(10800.0, True), (10000.0, False)]:
        scan = full[full.V0_V == V0]
        pts = points[points.V0_V == V0]
        current_guide = np.abs(scan.I_plus_A.to_numpy()) * 1e6
        current_pts = np.abs(pts.I_plus_A.to_numpy()) * 1e6
        line, = ax.plot(
            scan.flux_Hz_cm2,
            current_guide,
            "--",
            alpha=0.52,
            linewidth=1.7,
            label=f"V₀={V0/1000:g} kV production EQS guide",
        )
        if filled:
            ax.scatter(
                pts.flux_Hz_cm2,
                current_pts,
                s=38,
                marker="o",
                zorder=5,
                color=line.get_color(),
                label=f"V₀={V0/1000:g} kV EQS points",
            )
        else:
            ax.scatter(
                pts.flux_Hz_cm2,
                current_pts,
                s=43,
                marker="o",
                zorder=6,
                facecolors="white",
                edgecolors=line.get_color(),
                linewidths=1.7,
                label=f"V₀={V0/1000:g} kV EQS points",
            )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Particle flux [Hz/cm²]")
    ax.set_ylabel("HV-source reaction current |I₊| [µA]")
    ax.set_title("Carboni Fig. 5-style test with the production EQS solver")
    ax.grid(True, which="both", alpha=0.18)
    ax.legend(frameon=False, fontsize=8.2)
    fig.tight_layout()
    fig.savefig(out / "carboni_fig5_style_production_eqs.png", dpi=250)
    plt.close(fig)

    # Carboni Fig. 6 logic: two high irradiation levels differing by factor 5.
    # These are our absolute model fluxes; they are not identified with GIF Abs.
    iv_rates = [1e10, 5e10]
    Vpoints = np.arange(8000.0, 11000.1, 250.0)
    Vguide = np.linspace(8000.0, 11000.0, 61)
    iv_rows = []
    iv_dense = []
    for rate in iv_rates:
        for V0 in Vguide:
            r = solve_one_with_flux_continuation(V0, rate)
            iv_dense.append({"flux_Hz_cm2": rate, "V0_V": V0, **{k:v for k,v in r.items() if k != "V"}})
        for V0 in Vpoints:
            r = solve_one_with_flux_continuation(V0, rate)
            iv_rows.append({"flux_Hz_cm2": rate, "V0_V": V0, **{k:v for k,v in r.items() if k != "V"}})
    ivdf = pd.DataFrame(iv_rows)
    ivguide = pd.DataFrame(iv_dense)
    validate_reactions(ivdf)
    validate_reactions(ivguide)
    ivdf.to_csv(out / "carboni_eqs_IV_points.csv", index=False)
    ivguide.to_csv(out / "carboni_eqs_IV_dense.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.2, 5.3))
    for rate in iv_rates:
        dense = ivguide[ivguide.flux_Hz_cm2 == rate]
        pts = ivdf[ivdf.flux_Hz_cm2 == rate]
        line, = ax.plot(
            dense.V0_V / 1000.0,
            np.abs(dense.I_plus_A) * 1e6,
            "--",
            alpha=0.52,
            linewidth=1.7,
            label=f"Φ={rate:g} Hz/cm² EQS guide",
        )
        ax.scatter(
            pts.V0_V / 1000.0,
            np.abs(pts.I_plus_A) * 1e6,
            s=36,
            zorder=5,
            color=line.get_color(),
            label=f"Φ={rate:g} Hz/cm² EQS points",
        )
    ax.set_xlabel("Applied voltage V₀ [kV]")
    ax.set_ylabel("HV-source reaction current |I₊| [µA]")
    ax.set_title("Carboni Fig. 6-style I–V with the production EQS solver")
    ax.grid(True, alpha=0.18)
    ax.legend(frameon=False, fontsize=8.2)
    fig.tight_layout()
    fig.savefig(out / "carboni_fig6_style_production_eqs.png", dpi=250)
    plt.close(fig)

    # Machine-readable validation summary.
    R_expected = 2.0 * RHO_OHM_M * (PLATE_MM * 1e-3) / AREA_M2
    edge = low_field_support_edge_kV_cm(GAP_MM)
    off = edge - DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM
    summary = pd.DataFrame([
        {
            "area_cm2": AREA_CM2,
            "rho_ohm_cm": RHO_OHM_M * 100.0,
            "R_expected_Mohm": R_expected / 1e6,
            "q_lut_gap_mm": GAP_MM,
            "low_field_edge_kV_cm": edge,
            "smooth_off_field_kV_cm": off,
            "max_free_residual_A": float(max(full.free_residual_max_A.max(), ivguide.free_residual_max_A.max())),
            "max_current_nonconservation_A": float(np.max(np.abs(full.I_plus_A + full.I_minus_A))),
            "max_direct_reaction_difference_A": float(np.max(np.abs(full.I_plus_A - full.I_plus_direct_A))),
        }
    ])
    summary.to_csv(out / "carboni_eqs_validation_summary.csv", index=False)

    print(summary.to_string(index=False))
    print("All Carboni current markers above come from RPC2DNodalTemporal + HV reactions.")
    print(out)


if __name__ == "__main__":
    main()
