from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"
DATA = REF / "lippmann_riegler_fig3b_validation.csv"
OUT = REF / "lippmann_riegler_fig3b_validation.svg"


def main():
    data = np.genfromtxt(DATA, delimiter=",", names=True)

    flux = data["flux_Hz_cm2"]
    lit_const = data["digitized_constant_q_percent"]
    eqs_const = data["solver_constant_q_3pC_percent"]
    lit_qe = data["digitized_q_of_E_percent"]
    eqs_qe = data["solver_q_of_E_Eoverp_rescaled_percent"]

    m_const = np.isfinite(lit_const)
    m_qe = np.isfinite(lit_qe)

    fig, ax = plt.subplots(figsize=(7.6, 5.5))

    # Keep both physical cases on one set of axes, following the content
    # structure of Lippmann-Riegler Fig. 3b.
    ax.plot(
        flux[m_const],
        eqs_const[m_const],
        "k-s",
        linewidth=1.4,
        markersize=5,
        markerfacecolor="white",
        label=r"EQS: $q_{\rm av}=3$ pC",
    )
    ax.plot(
        flux[m_qe],
        eqs_qe[m_qe],
        "k--D",
        linewidth=1.4,
        markersize=5,
        markerfacecolor="white",
        label=r"EQS: $q_{\rm av}(E)$, $E/p$ mapped",
    )
    ax.plot(
        flux[m_const],
        lit_const[m_const],
        "ko",
        markersize=6,
        label=r"Lippmann-Riegler: $q_{\rm av}=\mathrm{const}$",
    )
    ax.plot(
        flux[m_qe],
        lit_qe[m_qe],
        "ko",
        markersize=6,
        markerfacecolor="white",
        label=r"Lippmann-Riegler: $q_{\rm av}(E)$",
    )

    ax.set_xlim(0, 650)
    ax.set_ylim(-10, 0.3)
    ax.set_xlabel(r"Particle flux $\Phi$ [Hz/cm$^2$]")
    ax.set_ylabel(r"Average field reduction $\Delta E/E_0$ [%]")
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    main()
