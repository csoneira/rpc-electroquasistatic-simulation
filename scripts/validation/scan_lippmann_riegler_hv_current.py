from __future__ import annotations

"""Planar Lippmann-Riegler rate scan with external-HV reaction currents.

No additional current source is added to the detector model.  At every accepted
backward-Euler step the current supplied by the ideal top/bottom voltage sources
is reconstructed from the prescribed-node residual

    I_HV,D = [C (V_new - V_old)/dt + G V_new - I_dep(V_new)]_D.

Positive reported current means conventional current injected by the external
source into the detector.
"""

from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.sparse.linalg import spsolve

from mrpc_sim.config import load_config
from mrpc_sim.hv_reaction import (
    backward_euler_reaction,
    direct_boundary_flux_reaction,
)
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
SOURCE = REF / "lippmann_riegler_2004_fig11a_digitized.csv"

OUT_SCAN = REF / "lippmann_riegler_hv_current_rate_scan.csv"
OUT_HISTORY = REF / "lippmann_riegler_hv_current_time_history.csv"
OUT_RATE_FIG = REF / "lippmann_riegler_hv_current_vs_rate.svg"
OUT_TRANSIENT_300 = REF / "lippmann_riegler_hv_current_transient_300.svg"
OUT_TRANSIENT_1M = REF / "lippmann_riegler_hv_current_transient_1000000.svg"
OUT_TRANSIENT_300_CSV = REF / "lippmann_riegler_hv_current_transient_300.csv"
OUT_TRANSIENT_1M_CSV = REF / "lippmann_riegler_hv_current_transient_1000000.csv"

PRESSURE_MICRO_MBAR = 970.0
PRESSURE_RATE_MBAR = 1013.0
RHO_OHM_M = 1.0e10
TARGET_OUT_OF_PLANE_DEPTH_M = 0.03  # historical 3 cm depth
TARGET_AREA_CM2 = 9.0  # 3 cm x 3 cm Lippmann-Riegler simulated area
END_TIME_S = 20.0

# Exactly the same dense rate values as the preceding asymptotics scan.
RATES_HZ_CM2 = np.logspace(-3, 10, 700)
REPRESENTATIVE_RATES = (300.0, 1_000_000.0)


def benchmark_cfg() -> dict:
    cfg = deepcopy(load_config("configs/default.json"))
    cfg["geometry"].update(
        {
            "n_gaps": 1,
            "gap_mm": 0.3,
            "glass_thickness_mm": 1.5,
            "spacer_width_mm": 0.0,
            "domain_mm": 30.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        }
    )
    cfg["electrical"].update(
        {
            "voltage_per_gap_V": 3000.0,
            "epsilon_r_glass": 8.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 1.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
        }
    )

    raw = np.genfromtxt(SOURCE, delimiter=",", names=True)
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970_kV_mm = raw["field_kV_per_mm"][sel]
    q_pC = raw["mean_total_signal_charge_pC"][sel]
    field_1013_kV_mm = field_970_kV_mm * (
        PRESSURE_RATE_MBAR / PRESSURE_MICRO_MBAR
    )

    cfg["rate_loading"]["deposited_charge_model"] = "tabulated"
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": (field_1013_kV_mm / 10.0).tolist(),
        "q_pC": q_pC.tolist(),
    }
    return cfg


def minimal_planar_mesh():
    # This is the same production-assembly mesh used by the permanent Fig. 3b
    # validation regression.  The solution is laterally uniform.
    x = np.array([0.0, 0.015, 0.030])
    z = np.array([0.0, 0.0015, 0.0018, 0.0033])
    return x, z


def build_model(cfg: dict, rate_hz_cm2: float):
    x, z = minimal_planar_mesh()
    return RPC2DNodalTemporal(
        x,
        z,
        "aligned",
        "disk",
        RHO_OHM_M,
        float(rate_hz_cm2),
        cfg,
    )


def relaxed_no_irradiation_state(model):
    """DC state before irradiation is switched on."""
    vf = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
    return model.full_from_free(vf)


def control(cfg: dict):
    t = cfg["temporal2d"].get("adaptive_time", {})
    return {
        "dt_min": float(t.get("dt_min_s", 0.002)),
        "dt_initial": float(t.get("dt_initial_s", 0.002)),
        "dt_max": float(t.get("dt_max_s", 500.0)),
        "grow": float(t.get("growth_factor", 2.0)),
        "shrink": float(t.get("shrink_factor", 0.5)),
        "accept": float(t.get("max_gap_field_change_fraction", 0.01)),
        "grow_below": float(t.get("grow_below_fraction", 0.001)),
    }


def scale_to_historical_area(model, current_A: float) -> float:
    # Production 2D assembly is extruded through model.depth = 1 m.  Potentials
    # are independent of this extrusion depth because matrices and sources scale
    # together.  Reactions therefore scale linearly to the historical 3 cm depth.
    return float(current_A) * (TARGET_OUT_OF_PLANE_DEPTH_M / model.depth)


def run_transient(cfg: dict, rate_hz_cm2: float, end_time_s=END_TIME_S):
    model = build_model(cfg, rate_hz_cm2)
    V = relaxed_no_irradiation_state(model)
    previous_E = np.abs(model.gap_effective_fields(V))
    ctl = control(cfg)
    dt = ctl["dt_initial"]
    t = 0.0
    rows = [
        {
            "time_s": 0.0,
            "accepted_dt_s": 0.0,
            "equilibrium_E_kV_cm": float(np.mean(previous_E) / 1e5),
            "I_plus_A": 0.0,
            "I_minus_A": 0.0,
            "I_plus_nA": 0.0,
            "I_minus_nA": 0.0,
            "I_plus_cond_nA": 0.0,
            "I_plus_disp_nA": 0.0,
            "current_density_plus_nA_cm2": 0.0,
            "free_residual_max_A": 0.0,
            "global_residual_sum_A": 0.0,
            "boundary_flux_mismatch_A": 0.0,
            "max_gap_field_change_fraction": 0.0,
        }
    ]

    status = "converged"
    failure = ""

    while t < end_time_s - 1e-12:
        dt_try = min(dt, end_time_s - t)

        while True:
            try:
                candidate = model.implicit_step(V, dt_try)
            except RuntimeError as exc:
                if dt_try <= ctl["dt_min"] * (1.0 + 1e-12):
                    status = "no_convergence"
                    failure = str(exc)
                    return model, V, pd.DataFrame(rows), status, failure
                dt_try = max(ctl["dt_min"], dt_try * ctl["shrink"])
                continue

            new_E = np.abs(model.gap_effective_fields(candidate))
            change = float(np.max(np.abs(new_E - previous_E)) / model.E0)
            if change <= ctl["accept"] or dt_try <= ctl["dt_min"] * (1.0 + 1e-12):
                break
            dt_try = max(ctl["dt_min"], dt_try * ctl["shrink"])

        reaction = backward_euler_reaction(model, V, candidate, dt_try)
        flux_check = direct_boundary_flux_reaction(model, V, candidate, dt_try)

        I_plus = scale_to_historical_area(model, reaction["I_plus_A"])
        I_minus = scale_to_historical_area(model, reaction["I_minus_A"])
        I_plus_cond = scale_to_historical_area(model, reaction["I_plus_cond_A"])
        I_plus_disp = scale_to_historical_area(model, reaction["I_plus_disp_A"])
        flux_plus = scale_to_historical_area(model, flux_check["I_plus_A"])
        flux_minus = scale_to_historical_area(model, flux_check["I_minus_A"])

        t += dt_try
        rows.append(
            {
                "time_s": float(t),
                "accepted_dt_s": float(dt_try),
                "equilibrium_E_kV_cm": float(np.mean(new_E) / 1e5),
                "I_plus_A": I_plus,
                "I_minus_A": I_minus,
                "I_plus_nA": I_plus * 1e9,
                "I_minus_nA": I_minus * 1e9,
                "I_plus_cond_nA": I_plus_cond * 1e9,
                "I_plus_disp_nA": I_plus_disp * 1e9,
                "current_density_plus_nA_cm2": I_plus * 1e9 / TARGET_AREA_CM2,
                "free_residual_max_A": reaction["free_residual_max_A"],
                "global_residual_sum_A": reaction["global_residual_sum_A"],
                "boundary_flux_mismatch_A": max(
                    abs(I_plus - flux_plus), abs(I_minus - flux_minus)
                ),
                "max_gap_field_change_fraction": change,
            }
        )

        V = candidate
        previous_E = new_E
        if change < ctl["grow_below"]:
            dt = min(ctl["dt_max"], dt_try * ctl["grow"])
        else:
            dt = dt_try

    return model, V, pd.DataFrame(rows), status, failure


def q_table_edge_rate(cfg: dict):
    table = cfg["rate_loading"]["tabulated"]
    E_min_kV_cm = float(table["E_over_E0"][0]) * 100.0
    q_min_pC = float(table["q_pC"][0])
    rate = (100.0 - E_min_kV_cm) / (0.01 * q_min_pC)
    return E_min_kV_cm, rate


def plot_transient(history: pd.DataFrame, rate: float, out: Path):
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.plot(history["time_s"], history["I_plus_nA"], label="I+ top HV source")
    ax.plot(history["time_s"], history["I_minus_nA"], label="I- bottom HV source")
    ax.set_xlabel("Time after irradiation switch-on [s]")
    ax.set_ylabel("HV source reaction current [nA], 3x3 cm2 area")
    ax.set_title(f"Lippmann-Riegler planar RPC — {rate:g} Hz/cm2")
    ax.grid(True, alpha=0.2)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_rate_scan(scan: pd.DataFrame, edge_rate: float):
    ok = scan["status"] == "converged"
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    ax.plot(
        scan.loc[ok, "flux_Hz_cm2"],
        scan.loc[ok, "I_plus_nA"],
        label="I+ top HV source",
    )
    ax.plot(
        scan.loc[ok, "flux_Hz_cm2"],
        scan.loc[ok, "I_minus_nA"],
        label="I- bottom HV source",
    )
    ax.axvline(
        edge_rate,
        linestyle="--",
        linewidth=1.1,
        label="lowest field covered by digitized q(E)",
    )
    ax.set_xscale("log")
    ax.set_xlabel("Incident particle rate [Hz/cm2]")
    ax.set_ylabel("Final HV source reaction current [nA], 3x3 cm2 area")
    ax.set_title("Lippmann-Riegler planar RPC: HV source current vs rate")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT_RATE_FIG)
    plt.close(fig)


def main():
    cfg = benchmark_cfg()
    E_min, edge_rate = q_table_edge_rate(cfg)

    final_rows = []
    all_histories = []

    # Zero-rate baseline: in this validation configuration sigma_gas = 0, so a
    # relaxed no-source state carries no DC current despite finite glass sigma.
    baseline_model = build_model(cfg, 0.0)
    baseline_V = relaxed_no_irradiation_state(baseline_model)
    baseline = backward_euler_reaction(baseline_model, baseline_V, baseline_V, 1.0)
    baseline_plus = scale_to_historical_area(baseline_model, baseline["I_plus_A"])
    baseline_minus = scale_to_historical_area(baseline_model, baseline["I_minus_A"])

    final_rows.append(
        {
            "flux_Hz_cm2": 0.0,
            "final_E_kV_cm": 100.0,
            "I_plus_A": baseline_plus,
            "I_minus_A": baseline_minus,
            "I_plus_nA": baseline_plus * 1e9,
            "I_minus_nA": baseline_minus * 1e9,
            "current_density_plus_nA_cm2": baseline_plus * 1e9 / TARGET_AREA_CM2,
            "I_plus_plus_I_minus_nA": (baseline_plus + baseline_minus) * 1e9,
            "free_residual_max_A": baseline["free_residual_max_A"],
            "global_residual_sum_A": baseline["global_residual_sum_A"],
            "boundary_flux_mismatch_A": 0.0,
            "final_displacement_fraction": 0.0,
            "inside_digitized_qE_field_range": True,
            "status": "baseline",
            "failure": "",
        }
    )

    for rate in RATES_HZ_CM2:
        model, V, history, status, failure = run_transient(cfg, float(rate))
        history.insert(0, "flux_Hz_cm2", float(rate))
        all_histories.append(history)
        last = history.iloc[-1]
        inside = bool(last["equilibrium_E_kV_cm"] >= E_min)
        denom = abs(last["I_plus_nA"])
        disp_fraction = (
            abs(last["I_plus_disp_nA"]) / denom if denom > 0.0 else 0.0
        )
        final_rows.append(
            {
                "flux_Hz_cm2": float(rate),
                "final_E_kV_cm": float(last["equilibrium_E_kV_cm"]),
                "I_plus_A": float(last["I_plus_A"]),
                "I_minus_A": float(last["I_minus_A"]),
                "I_plus_nA": float(last["I_plus_nA"]),
                "I_minus_nA": float(last["I_minus_nA"]),
                "current_density_plus_nA_cm2": float(
                    last["current_density_plus_nA_cm2"]
                ),
                "I_plus_plus_I_minus_nA": float(
                    last["I_plus_nA"] + last["I_minus_nA"]
                ),
                "free_residual_max_A": float(last["free_residual_max_A"]),
                "global_residual_sum_A": float(last["global_residual_sum_A"]),
                "boundary_flux_mismatch_A": float(last["boundary_flux_mismatch_A"]),
                "final_displacement_fraction": float(disp_fraction),
                "inside_digitized_qE_field_range": inside,
                "status": status,
                "failure": failure,
            }
        )

    scan = pd.DataFrame(final_rows)
    history_all = pd.concat(all_histories, ignore_index=True)
    scan.to_csv(OUT_SCAN, index=False)
    history_all.to_csv(OUT_HISTORY, index=False)
    plot_rate_scan(scan, edge_rate)

    for rate, out_csv, out_fig in (
        (300.0, OUT_TRANSIENT_300_CSV, OUT_TRANSIENT_300),
        (1_000_000.0, OUT_TRANSIENT_1M_CSV, OUT_TRANSIENT_1M),
    ):
        _, _, history, status, failure = run_transient(cfg, rate)
        if status != "converged":
            raise RuntimeError(f"representative transient {rate:g} failed: {failure}")
        history.to_csv(out_csv, index=False)
        plot_transient(history, rate, out_fig)

    converged = scan[scan["status"].isin(["converged", "baseline"])]
    print(f"zero-rate I+ = {baseline_plus * 1e9:.6g} nA")
    print(f"lowest digitized q(E) field = {E_min:.6f} kV/cm")
    print(f"rate reaching q(E) table edge = {edge_rate:.6e} Hz/cm2")
    print(
        "max |free residual| = "
        f"{converged['free_residual_max_A'].abs().max():.3e} A"
    )
    print(
        "max |global balance| = "
        f"{converged['global_residual_sum_A'].abs().max():.3e} A"
    )
    print(
        "max |boundary-flux mismatch| = "
        f"{converged['boundary_flux_mismatch_A'].abs().max():.3e} A"
    )
    print(OUT_SCAN)
    print(OUT_HISTORY)
    print(OUT_RATE_FIG)


if __name__ == "__main__":
    main()
