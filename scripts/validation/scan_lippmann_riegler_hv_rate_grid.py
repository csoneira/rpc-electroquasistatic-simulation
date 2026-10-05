from __future__ import annotations

"""Steady HV-source current as a joint function of gap HV and irradiation rate.

This extends the validated planar Lippmann-Riegler benchmark.  No new current
term is introduced.  For every operating point the normal EQS stationary state
is solved first, then the external-source current is reconstructed as the
Dirichlet reaction of the original full matrices.

The microscopic q(E) table is a function of *absolute local field*.  Because
E0 changes in an HV scan, the tabulated E/E0 abscissa is rebuilt for every HV
so the physical q(E) curve itself does not move with nominal voltage.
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
OUT_SVG = REF / "lippmann_riegler_Imean_vs_HV_by_rate.svg"

PRESSURE_MICRO_MBAR = 970.0
PRESSURE_RATE_MBAR = 1013.0
REFERENCE_AREA_CM2 = 9.0
MODEL_DEPTH_M = 1.0
REFERENCE_DEPTH_M = 0.03

RATES = [
    ("0 Hz/cm2", 0.0),
    ("cosmic 0.013 Hz/cm2", 0.013),
    ("300 Hz/cm2", 300.0),
    ("50 kHz/cm2", 50_000.0),
    ("1 MHz/cm2", 1_000_000.0),
]
HV_KV = np.linspace(1.8, 3.3, 61)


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
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
        }
    )
    E0_kV_cm = float(hv_kV) / 0.03
    cfg["rate_loading"]["deposited_charge_model"] = "tabulated"
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": (field_kV_cm / E0_kV_cm).tolist(),
        "q_pC": q_pC.tolist(),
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
        1.0e10,
        flux,
        cfg,
    )
    V = steady_state(model)

    # At a stationary state V_old == V_new, so the backward-Euler reaction
    # reduces exactly to G V - I_dep on the prescribed rows.  We deliberately
    # call the same full-matrix reaction helper used for transient diagnostics.
    reaction = backward_euler_reaction(model, V, V, 1.0)
    scale = REFERENCE_DEPTH_M / MODEL_DEPTH_M
    I_plus_nA = reaction["I_plus_A"] * scale * 1e9
    I_minus_nA = reaction["I_minus_A"] * scale * 1e9
    I_mean_nA = 0.5 * (abs(I_plus_nA) + abs(I_minus_nA))

    E_kV_cm = float(np.mean(model.gap_effective_fields(V)[0]) / 1e5)
    I_dep, jmap = model.source_vector(V)
    mean_q_pC = 0.0
    if flux > 0.0:
        mean_j_A_cm2 = float(np.mean(np.abs(jmap[0])))
        mean_q_pC = mean_j_A_cm2 / flux * 1e12

    return {
        "equilibrium_E_kV_cm": E_kV_cm,
        "mean_q_pC_per_event": mean_q_pC,
        "I_plus_nA": I_plus_nA,
        "I_minus_nA": I_minus_nA,
        "I_mean_nA": I_mean_nA,
        "reaction_balance_nA": (I_plus_nA + I_minus_nA),
    }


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
                    "inside_digitized_qE_field_range": (
                        field_table[0] <= result["equilibrium_E_kV_cm"] <= field_table[-1]
                    ),
                }
            )
            rows.append(result)

    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False)

    plt.rcParams["svg.fonttype"] = "none"
    fig, ax = plt.subplots(figsize=(8.4, 5.4))
    for rate_label, flux in RATES:
        sub = df[np.isclose(df["flux_Hz_cm2"], flux)]
        ax.plot(sub["HV_kV"], sub["I_mean_nA"], linewidth=2.0, label=rate_label)
    ax.set_xlabel("Applied gap voltage [kV]")
    ax.set_ylabel("Mean HV-source current |I| [nA] for 3x3 cm2 RPC")
    ax.set_title("Lippmann-Riegler planar RPC: steady HV current vs applied voltage")
    ax.grid(True, alpha=0.2)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT_SVG)
    plt.close(fig)

    print(df.groupby("rate_label")["inside_digitized_qE_field_range"].all())
    print(OUT_CSV)
    print(OUT_SVG)


if __name__ == "__main__":
    main()
