from __future__ import annotations

"""Steady HV-source current as a joint function of gap HV and irradiation rate.

This is an *extended* planar I-V study built on the validated Lippmann-Riegler
single-gap geometry.  No new current source is introduced: every point solves
the standard stationary EQS problem and reconstructs the external HV current as
the Dirichlet reaction of the original full matrices.

Two additions are intentional and must not be confused with the strict historic
validation configuration:

1. the HV scan extends below avalanche onset;
2. the gas uses the repository's existing passive conductivity, 1e-17 S/m, so
   the low-field/no-avalanche branch has a finite leakage-current slope.

The microscopic q(E) table is a function of *absolute local field*.  Because E0
changes during an HV scan, its E/E0 coordinates are rebuilt at every HV.  Below
the lowest pressure-mapped Lippmann-Riegler datum, q_dep is set to zero via the
explicit tabulated ``low_field_extrapolation = zero`` policy.  Thus irradiated
cases naturally collapse to the same passive leakage branch when the field is
too low to sustain avalanche charge.
"""

from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.sparse.linalg import spsolve

from mrpc_sim.config import load_config
from mrpc_sim.hv_reaction import backward_euler_reaction
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
SOURCE = REF / "lippmann_riegler_2004_fig11a_digitized.csv"
OUT_CSV = REF / "lippmann_riegler_HV_rate_scan.csv"
OUT_COMBINED = REF / "lippmann_riegler_Imean_vs_HV_by_rate.svg"
OUT_CASES = REF / "lippmann_riegler_Imean_vs_HV_case_by_case.svg"

PRESSURE_MICRO_MBAR = 970.0
PRESSURE_RATE_MBAR = 1013.0
REFERENCE_AREA_CM2 = 9.0
MODEL_DEPTH_M = 1.0
REFERENCE_DEPTH_M = 0.03
PASSIVE_SIGMA_GAS_S_M = 1.0e-17
RHO_GLASS_OHM_M = 1.0e10
TOTAL_GLASS_THICKNESS_M = 3.0e-3
GAP_M = 0.3e-3

RATES = [
    ("0 Hz/cm2", 0.0),
    ("cosmic 0.013 Hz/cm2", 0.013),
    ("300 Hz/cm2", 300.0),
    ("50 kHz/cm2", 50_000.0),
    ("1 MHz/cm2", 1_000_000.0),
]
# Every marker in the plots is one explicitly solved EQS operating point.
HV_KV = np.arange(0.20, 3.3001, 0.05)


def pressure_mapped_q_curve():
    raw = np.genfromtxt(SOURCE, delimiter=",", names=True)
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970_kV_mm = raw["field_kV_per_mm"][sel]
    q_pC = raw["mean_total_signal_charge_pC"][sel]
    field_1013_kV_cm = (
        field_970_kV_mm * (PRESSURE_RATE_MBAR / PRESSURE_MICRO_MBAR) * 10.0
    )
    return field_1013_kV_cm, q_pC


def benchmark_cfg(hv_kV: float, field_kV_cm, q_pC):
    cfg = deepcopy(load_config(ROOT / "configs" / "default.json"))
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
            "voltage_per_gap_V": 1000.0 * float(hv_kV),
            "epsilon_r_glass": 8.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 1.0,
            # Extended I-V study: retain a passive conduction path.  The
            # strict Lippmann-Riegler validation continues to use sigma_gas=0.
            "sigma_gas_S_m": PASSIVE_SIGMA_GAS_S_M,
            "sigma_spacer_S_m": 0.0,
        }
    )
    E0_kV_cm = float(hv_kV) / 0.03
    cfg["rate_loading"]["deposited_charge_model"] = "tabulated"
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": (field_kV_cm / E0_kV_cm).tolist(),
        "q_pC": q_pC.tolist(),
        # At fields below the microscopic table the irradiated detector is not
        # turned off; only avalanche deposition vanishes. Passive EQS remains.
        "low_field_extrapolation": "zero",
    }
    return cfg


def minimal_planar_mesh():
    return (
        np.array([0.0, 0.015, 0.030]),
        np.array([0.0, 0.0015, 0.0018, 0.0033]),
    )


def steady_state(model, tol_V=1e-11, max_iter=2000):
    vf = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
    V = model.full_from_free(vf)

    relaxation = 0.5
    for _ in range(max_iter):
        I, _ = model.source_vector(V)
        rhs = I[model.free_idx] - model.Gfb @ model.fixed_V
        vf_target = spsolve(model.Gff, rhs)
        target = model.full_from_free(vf_target)
        delta = target - V
        Vnew = V + relaxation * delta
        Vnew[model.fixed_idx] = model.fixed_V
        V = Vnew
        if np.max(np.abs(relaxation * delta)) < tol_V:
            return V
    raise RuntimeError("HV-rate stationary fixed point did not converge")


def solve_point(hv_kV: float, flux: float, field_table, q_table):
    cfg = benchmark_cfg(hv_kV, field_table, q_table)
    x, z = minimal_planar_mesh()
    model = RPC2DNodalTemporal(
        x,
        z,
        "aligned",
        "disk",
        RHO_GLASS_OHM_M,
        flux,
        cfg,
    )
    V = steady_state(model)

    # At stationary state V_old == V_new.  Calling the same full-matrix
    # backward-Euler reaction helper keeps the current definition identical to
    # the transient diagnostic while making the displacement term exactly zero.
    reaction = backward_euler_reaction(model, V, V, 1.0)
    scale = REFERENCE_DEPTH_M / MODEL_DEPTH_M
    I_plus_nA = reaction["I_plus_A"] * scale * 1e9
    I_minus_nA = reaction["I_minus_A"] * scale * 1e9
    I_mean_nA = 0.5 * (abs(I_plus_nA) + abs(I_minus_nA))

    E_kV_cm = float(np.mean(model.gap_effective_fields(V)[0]) / 1e5)
    _, jmap = model.source_vector(V)
    mean_q_pC = 0.0
    mean_j_dep_A_cm2 = float(np.mean(np.abs(jmap[0])))
    if flux > 0.0:
        mean_q_pC = mean_j_dep_A_cm2 / flux * 1e12

    return {
        "equilibrium_E_kV_cm": E_kV_cm,
        "mean_q_pC_per_event": mean_q_pC,
        "mean_j_dep_A_cm2": mean_j_dep_A_cm2,
        "I_plus_nA": I_plus_nA,
        "I_minus_nA": I_minus_nA,
        "I_mean_nA": I_mean_nA,
        "reaction_balance_nA": (I_plus_nA + I_minus_nA),
        "avalanche_active": bool(mean_q_pC > 0.0),
    }


def _equivalent_dc_resistance(df):
    """Fit the passive low-HV I-V branch and compare to the series DC value."""

    zero = df[np.isclose(df["flux_Hz_cm2"], 0.0)].copy()
    # Stay safely below the first q(E) field point.
    low = zero[zero["HV_kV"] <= 1.70]
    slope_nA_per_kV, intercept_nA = np.polyfit(
        low["HV_kV"], low["I_mean_nA"], 1
    )
    slope_A_per_V = slope_nA_per_kV * 1e-12
    fit_R_ohm = 1.0 / slope_A_per_V

    area_m2 = REFERENCE_AREA_CM2 * 1e-4
    analytic_R_ohm = (
        RHO_GLASS_OHM_M * TOTAL_GLASS_THICKNESS_M / area_m2
        + GAP_M / (PASSIVE_SIGMA_GAS_S_M * area_m2)
    )
    return fit_R_ohm, analytic_R_ohm, intercept_nA


def main():
    field_table, q_table = pressure_mapped_q_curve()
    rows = []

    for rate_label, flux in RATES:
        for hv_kV in HV_KV:
            result = solve_point(hv_kV, flux, field_table, q_table)
            result.update(
                {
                    "rate_label": rate_label,
                    "flux_Hz_cm2": flux,
                    "HV_kV": hv_kV,
                    "nominal_E0_kV_cm": hv_kV / 0.03,
                    "above_lowest_qE_datum": (
                        result["equilibrium_E_kV_cm"] >= field_table[0]
                    ),
                    "inside_digitized_qE_field_range": (
                        field_table[0]
                        <= result["equilibrium_E_kV_cm"]
                        <= field_table[-1]
                    ),
                }
            )
            rows.append(result)

    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False)

    fit_R, analytic_R, intercept = _equivalent_dc_resistance(df)
    avalanche_onset_hv_kV = field_table[0] * 0.03

    plt.rcParams["svg.fonttype"] = "none"

    # Combined view: logarithmic current axis reveals the common passive branch
    # and the many-decade avalanche turn-on. Dashed lines guide the eye only;
    # every marker is an explicitly solved operating point.
    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    for rate_label, flux in RATES:
        sub = df[np.isclose(df["flux_Hz_cm2"], flux)]
        ax.plot(
            sub["HV_kV"],
            sub["I_mean_nA"],
            linestyle="--",
            marker="o",
            markersize=3.1,
            linewidth=1.15,
            label=rate_label,
        )
    ax.axvline(
        avalanche_onset_hv_kV,
        linestyle=":",
        linewidth=1.0,
        label=f"lowest q(E) datum ~ {avalanche_onset_hv_kV:.2f} kV",
    )
    ax.set_yscale("log")
    ax.set_xlabel("Applied gap voltage [kV]")
    ax.set_ylabel("I_mean [nA] for 3x3 cm2 RPC")
    ax.set_title("Planar RPC I-V: passive leakage and avalanche turn-on")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(frameon=False, fontsize=8.0)
    fig.tight_layout()
    fig.savefig(OUT_COMBINED)
    plt.close(fig)

    # Case-by-case view: linear current axes make local slope/curvature readable.
    fig, axes = plt.subplots(3, 2, figsize=(10.0, 10.0))
    flat = axes.ravel()
    for k, (rate_label, flux) in enumerate(RATES):
        ax = flat[k]
        sub = df[np.isclose(df["flux_Hz_cm2"], flux)]
        ax.plot(
            sub["HV_kV"],
            sub["I_mean_nA"],
            linestyle="--",
            marker="o",
            markersize=3.0,
            linewidth=1.1,
        )
        ax.axvline(avalanche_onset_hv_kV, linestyle=":", linewidth=0.9)
        ax.set_title(rate_label)
        ax.set_xlabel("HV [kV]")
        ax.set_ylabel("I_mean [nA]")
        ax.grid(True, alpha=0.2)
        if flux == 0.0:
            ax.text(
                0.04,
                0.94,
                f"R_eq = {fit_R:.3e} ohm",
                transform=ax.transAxes,
                va="top",
                fontsize=9,
            )
    flat[-1].axis("off")
    fig.suptitle("Planar RPC I-V by irradiation regime", y=0.995)
    fig.tight_layout()
    fig.savefig(OUT_CASES)
    plt.close(fig)

    print(f"lowest pressure-mapped q(E) field: {field_table[0]:.6f} kV/cm")
    print(f"nominal HV at that field: {avalanche_onset_hv_kV:.6f} kV")
    print(f"fitted passive R_eq: {fit_R:.6e} ohm")
    print(f"analytic series R_eq: {analytic_R:.6e} ohm")
    print(f"passive fit intercept: {intercept:.6e} nA")
    print(OUT_CSV)
    print(OUT_COMBINED)
    print(OUT_CASES)


if __name__ == "__main__":
    main()
