from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.optimize import brentq


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
DATA = REF / "lippmann_riegler_fig3b_validation.csv"
RAW_QE = REF / "lippmann_riegler_2004_fig11a_digitized.csv"
OUT = REF / "lippmann_riegler_fig3b_validation.svg"
DENSE_OUT = REF / "lippmann_riegler_fig3b_dc_dense.csv"

COLOR_CONST = "tab:blue"
COLOR_QE = "tab:orange"
FIG11A_PRESSURE_MBAR = 970.0
FIG3B_PRESSURE_MBAR = 1013.0
E0_KV_MM = 10.0
Q0_PC = 3.0


def anchored_q_of_E_pC(E_kV_mm: np.ndarray | float) -> np.ndarray:
    raw = np.genfromtxt(RAW_QE, delimiter=",", names=True)
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970 = np.asarray(raw["field_kV_per_mm"][sel], dtype=float)
    q_raw = np.asarray(raw["mean_total_signal_charge_pC"][sel], dtype=float)
    order = np.argsort(field_970)
    field_970 = field_970[order]
    q_raw = q_raw[order]

    # Equal reduced-field mapping: E_1013 = E_970 * 1013/970.
    field_1013 = field_970 * (FIG3B_PRESSURE_MBAR / FIG11A_PRESSURE_MBAR)
    q_at_E0 = float(np.interp(E0_KV_MM, field_1013, q_raw))
    q_anchored = q_raw * (Q0_PC / q_at_E0)
    return np.interp(np.asarray(E_kV_mm, dtype=float), field_1013, q_anchored)


def dense_dc_curves(flux_dense: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate the two Fig. 3b DC branches at every requested flux point."""
    dc_const = -0.01 * flux_dense * Q0_PC
    dc_qe = np.zeros_like(flux_dense, dtype=float)

    for i, flux in enumerate(flux_dense):
        if flux <= 0.0:
            dc_qe[i] = 0.0
            continue

        # delta[%] = -0.01 * Phi * q(E), with
        # E = E0 * (1 + delta/100).  The constant-3-pC branch is a safe lower
        # bracket because q(E) falls as the field is reduced in this interval.
        lo = -0.01 * flux * Q0_PC
        hi = 0.0

        def residual(delta_percent: float) -> float:
            E = E0_KV_MM * (1.0 + delta_percent / 100.0)
            q = float(anchored_q_of_E_pC(E))
            return delta_percent + 0.01 * flux * q

        dc_qe[i] = brentq(residual, lo, hi, xtol=1e-12, rtol=1e-12)

    return dc_const, dc_qe


def main():
    data = np.genfromtxt(DATA, delimiter=",", names=True)
    flux = data["flux_Hz_cm2"]

    mc_const = data["digitized_MC_constant_q_percent"]
    eqs_const = data["solver_EQS_constant_q_3pC_percent"]
    mc_qe = data["digitized_MC_q_of_E_percent"]
    eqs_qe = data[
        "solver_EQS_q_of_E_Eoverp_rescaled_q3pC_anchored_percent"
    ]

    m_mc_const = np.isfinite(mc_const)
    m_mc_qe = np.isfinite(mc_qe)
    m_eqs_const = np.isfinite(eqs_const)
    m_eqs_qe = np.isfinite(eqs_qe)

    # The DC references are not sparse samples joined by straight segments.
    # They are recalculated self-consistently on a dense flux grid.
    flux_dense = np.linspace(0.0, 650.0, 651)
    dc_const_dense, dc_qe_dense = dense_dc_curves(flux_dense)
    np.savetxt(
        DENSE_OUT,
        np.column_stack([flux_dense, dc_const_dense, dc_qe_dense]),
        delimiter=",",
        header="flux_Hz_cm2,DC_constant_3pC_percent,DC_q_of_E_anchored_percent",
        comments="",
    )

    fig, ax = plt.subplots(figsize=(7.8, 5.5))

    ax.plot(
        flux_dense,
        dc_const_dense,
        color=COLOR_CONST,
        linewidth=2.0,
        zorder=1,
    )
    ax.plot(
        flux_dense,
        dc_qe_dense,
        color=COLOR_QE,
        linewidth=2.0,
        zorder=1,
    )

    ax.plot(
        flux[m_mc_const],
        mc_const[m_mc_const],
        linestyle="none",
        marker="o",
        markersize=6.5,
        color=COLOR_CONST,
        markeredgecolor="white",
        markeredgewidth=0.7,
        zorder=3,
    )
    ax.plot(
        flux[m_mc_qe],
        mc_qe[m_mc_qe],
        linestyle="none",
        marker="o",
        markersize=6.5,
        color=COLOR_QE,
        markeredgecolor="white",
        markeredgewidth=0.7,
        zorder=3,
    )

    ax.plot(
        flux[m_eqs_const],
        eqs_const[m_eqs_const],
        linestyle="none",
        marker="D",
        markersize=6.0,
        markerfacecolor="white",
        markeredgecolor=COLOR_CONST,
        markeredgewidth=1.5,
        zorder=4,
    )
    ax.plot(
        flux[m_eqs_qe],
        eqs_qe[m_eqs_qe],
        linestyle="none",
        marker="D",
        markersize=6.0,
        markerfacecolor="white",
        markeredgecolor=COLOR_QE,
        markeredgewidth=1.5,
        zorder=4,
    )

    ax.text(
        225,
        -7.25,
        "q_av = const. (3 pC)",
        color=COLOR_CONST,
        fontsize=10.5,
        fontweight="bold",
        rotation=-29,
        rotation_mode="anchor",
    )
    ax.text(
        365,
        -5.35,
        "q_av = q(E), q(E0)=3 pC",
        color=COLOR_QE,
        fontsize=10.0,
        fontweight="bold",
        rotation=-11,
        rotation_mode="anchor",
    )

    legend_handles = [
        Line2D([0], [0], color="0.25", linewidth=2.0, label="DC model (dense Eq. 6 calculation)"),
        Line2D(
            [0],
            [0],
            linestyle="none",
            marker="o",
            markersize=6.5,
            markerfacecolor="0.25",
            markeredgecolor="white",
            label="Lippmann-Riegler MC",
        ),
        Line2D(
            [0],
            [0],
            linestyle="none",
            marker="D",
            markersize=6.0,
            markerfacecolor="white",
            markeredgecolor="0.25",
            markeredgewidth=1.5,
            label="Present EQS samples",
        ),
    ]

    ax.set_xlim(0, 650)
    ax.set_ylim(-10, 0.3)
    ax.set_xlabel("Particle flux [Hz/cm²]")
    ax.set_ylabel("Average field reduction [%]")
    ax.grid(alpha=0.18, linewidth=0.7)
    ax.legend(handles=legend_handles, frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT)
    plt.close(fig)
    print(OUT)
    print(DENSE_OUT)


if __name__ == "__main__":
    main()
