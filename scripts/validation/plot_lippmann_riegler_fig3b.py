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

    mc_const = data["digitized_MC_constant_q_percent"]
    dc_const = data["DC_model_constant_q_percent"]
    eqs_const = data["solver_EQS_constant_q_3pC_percent"]

    mc_qe = data["digitized_MC_q_of_E_percent"]
    dc_qe = data["DC_model_q_of_E_Eoverp_rescaled_percent"]
    eqs_qe = data["solver_EQS_q_of_E_Eoverp_rescaled_percent"]

    m_const = np.isfinite(dc_const)
    m_qe = np.isfinite(dc_qe)
    m_mc_const = np.isfinite(mc_const)
    m_mc_qe = np.isfinite(mc_qe)
    m_eqs_const = np.isfinite(eqs_const)
    m_eqs_qe = np.isfinite(eqs_qe)

    fig, ax = plt.subplots(figsize=(7.6, 5.5))

    # Riegler's published Fig. 3b compares Monte Carlo means (symbols) with
    # the DC model of Eq. 6 (lines). Keep that visual logic and add the present
    # EQS solution as a third layer of markers.
    ax.plot(
        np.r_[0.0, flux[m_const]],
        np.r_[0.0, dc_const[m_const]],
        "k-",
        linewidth=1.5,
        label=r"DC Eq. 6: $q_{\rm av}=3$ pC",
    )
    ax.plot(
        np.r_[0.0, flux[m_qe]],
        np.r_[0.0, dc_qe[m_qe]],
        "k--",
        linewidth=1.5,
        label=r"DC Eq. 6: $q_{\rm av}(E)$, $E/p$ mapped",
    )

    ax.plot(
        flux[m_mc_const],
        mc_const[m_mc_const],
        "ko",
        markersize=6,
        label=r"Lippmann-Riegler MC: $q_{\rm av}=\mathrm{const}$",
    )
    ax.plot(
        flux[m_mc_qe],
        mc_qe[m_mc_qe],
        "ko",
        markersize=6,
        markerfacecolor="white",
        label=r"Lippmann-Riegler MC: $q_{\rm av}(E)$",
    )

    ax.plot(
        flux[m_eqs_const],
        eqs_const[m_eqs_const],
        "ks",
        linestyle="none",
        markersize=5,
        markerfacecolor="white",
        label=r"Present EQS: $q_{\rm av}=3$ pC",
    )
    ax.plot(
        flux[m_eqs_qe],
        eqs_qe[m_eqs_qe],
        "kD",
        linestyle="none",
        markersize=5,
        markerfacecolor="white",
        label=r"Present EQS: $q_{\rm av}(E)$",
    )

    ax.set_xlim(0, 650)
    ax.set_ylim(-10, 0.3)
    ax.set_xlabel(r"Particle flux $\Phi$ [Hz/cm$^2$]")
    ax.set_ylabel(r"Average field reduction $\Delta E/E_0$ [%]")
    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    main()
