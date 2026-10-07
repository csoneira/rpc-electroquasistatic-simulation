from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
DATA = REF / "lippmann_riegler_fig3b_validation.csv"
OUT = REF / "lippmann_riegler_fig3b_validation.svg"


# One color identifies each physical charge closure. Marker/line style then
# identifies literature Monte Carlo, DC reference, or the present EQS result.
COLOR_CONST = "tab:blue"
COLOR_QE = "tab:orange"


def main():
    data = np.genfromtxt(DATA, delimiter=",", names=True)

    flux = data["flux_Hz_cm2"]

    mc_const = data["digitized_MC_constant_q_percent"]
    dc_const = data["DC_model_constant_q_percent"]
    eqs_const = data["solver_EQS_constant_q_3pC_percent"]

    mc_qe = data["digitized_MC_q_of_E_percent"]
    dc_qe = data[
        "DC_model_q_of_E_Eoverp_rescaled_q3pC_anchored_percent"
    ]
    eqs_qe = data[
        "solver_EQS_q_of_E_Eoverp_rescaled_q3pC_anchored_percent"
    ]

    m_const = np.isfinite(dc_const)
    m_qe = np.isfinite(dc_qe)
    m_mc_const = np.isfinite(mc_const)
    m_mc_qe = np.isfinite(mc_qe)
    m_eqs_const = np.isfinite(eqs_const)
    m_eqs_qe = np.isfinite(eqs_qe)

    fig, ax = plt.subplots(figsize=(7.8, 5.5))

    # DC references: solid lines, one color per charge closure.
    ax.plot(
        np.r_[0.0, flux[m_const]],
        np.r_[0.0, dc_const[m_const]],
        color=COLOR_CONST,
        linewidth=2.0,
        zorder=1,
    )
    ax.plot(
        np.r_[0.0, flux[m_qe]],
        np.r_[0.0, dc_qe[m_qe]],
        color=COLOR_QE,
        linewidth=2.0,
        zorder=1,
    )

    # Lippmann-Riegler Monte Carlo means: filled circles.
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

    # Present EQS: open diamonds. These lie on the corresponding DC curves in
    # the planar stationary limit, so draw them on top of the lines.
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

    # Direct labels identify the two physics branches so the legend only needs
    # to explain the meaning of line/marker style.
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

    # Compact semantic legend: data source / solution type only.
    legend_handles = [
        Line2D([0], [0], color="0.25", linewidth=2.0, label="DC model (Eq. 6)"),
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
            label="Present EQS",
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


if __name__ == "__main__":
    main()
