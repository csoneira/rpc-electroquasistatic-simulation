from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.optimize import brentq


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
DATA = REF / "lippmann_riegler_fig3b_validation.csv"
RAW_QE = REF / "lippmann_riegler_2004_fig11a_digitized.csv"
OUT = REF / "lippmann_riegler_planar_eqs_validation.svg"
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
    eqs_const = data["solver_EQS_constant_q_3pC_percent"]
    eqs_qe = data[
        "solver_EQS_q_of_E_Eoverp_rescaled_q3pC_anchored_percent"
    ]

    m_eqs_const = np.isfinite(eqs_const)
    m_eqs_qe = np.isfinite(eqs_qe)

    flux_dense = np.linspace(0.0, 650.0, 651)
    dc_const_dense, dc_qe_dense = dense_dc_curves(flux_dense)
    np.savetxt(
        DENSE_OUT,
        np.column_stack([flux_dense, dc_const_dense, dc_qe_dense]),
        delimiter=",",
        header="flux_Hz_cm2,DC_constant_3pC_percent,DC_q_of_E_anchored_percent",
        comments="",
    )

    fig, ax = plt.subplots(figsize=(8.4, 5.8))

    ax.plot(flux_dense, dc_const_dense, color=COLOR_CONST, linewidth=2.3, zorder=1)
    ax.plot(flux_dense, dc_qe_dense, color=COLOR_QE, linewidth=2.3, zorder=1)

    ax.plot(
        flux[m_eqs_const], eqs_const[m_eqs_const], linestyle="none", marker="D",
        markersize=6.5, markerfacecolor="white", markeredgecolor=COLOR_CONST,
        markeredgewidth=1.7, zorder=4,
    )
    ax.plot(
        flux[m_eqs_qe], eqs_qe[m_eqs_qe], linestyle="none", marker="D",
        markersize=6.5, markerfacecolor="white", markeredgecolor=COLOR_QE,
        markeredgewidth=1.7, zorder=4,
    )

    branch_handles = [
        Line2D([0], [0], color=COLOR_CONST, linewidth=2.3, label=r"$q_{\rm av}=3$ pC"),
        Line2D([0], [0], color=COLOR_QE, linewidth=2.3, label=r"$q_{\rm av}=q(E)$, $q(E_0)=3$ pC"),
    ]
    method_handles = [
        Line2D([0], [0], color="0.25", linewidth=2.3, label="Riegler DC Eq. 6"),
        Line2D(
            [0], [0], linestyle="none", marker="D", markersize=6.5,
            markerfacecolor="white", markeredgecolor="0.25", markeredgewidth=1.7,
            label="Present EQS",
        ),
    ]

    branch_legend = ax.legend(handles=branch_handles, frameon=False, fontsize=9.3, loc="lower left")
    ax.add_artist(branch_legend)
    ax.legend(handles=method_handles, frameon=False, fontsize=9.3, loc="upper right")

    ax.set_xlim(0, 650)
    ax.set_ylim(-20, 0.5)
    ax.set_xlabel("Particle flux [Hz/cm²]")
    ax.set_ylabel("Average field reduction [%]")
    ax.set_title("Planar stationary validation: EQS recovers the Riegler DC limit")
    ax.grid(True, alpha=0.20, linewidth=0.7)

    dc_const_at_eqs = np.interp(flux[m_eqs_const], flux_dense, dc_const_dense)
    dc_qe_at_eqs = np.interp(flux[m_eqs_qe], flux_dense, dc_qe_dense)
    max_diff = max(
        float(np.max(np.abs(eqs_const[m_eqs_const] - dc_const_at_eqs))),
        float(np.max(np.abs(eqs_qe[m_eqs_qe] - dc_qe_at_eqs))),
    )
    ax.text(
        0.02, 0.03,
        f"max |EQS - DC| at sampled points = {max_diff:.1e} pp",
        transform=ax.transAxes, fontsize=8.8, color="0.30",
    )

    fig.tight_layout()
    fig.savefig(OUT)
    plt.close(fig)
    print(OUT)
    print(DENSE_OUT)


if __name__ == "__main__":
    main()
