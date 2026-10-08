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
    q_literature = data["literature_implied_qav_pC"]

    dc_lut = data["DC_model_lippmann_riegler_qEg_lut_percent"]
    eqs_lut = data["solver_EQS_lippmann_riegler_qEg_lut_percent"]
    q_lut = data["lut_qav_pC"]

    # Legacy direct piecewise-linear interpolation of the same pressure-mapped
    # 0.3 mm source points. It is retained only to expose interpolation effects.
    dc_linear = data["DC_model_q_of_E_Eoverp_rescaled_percent"]
    q_linear = data["reconstructed_qav_pC"]

    m_const = np.isfinite(mc_const)
    m_const_model = np.isfinite(dc_const)
    m_qe = np.isfinite(mc_qe)
    m_lut = np.isfinite(dc_lut)
    m_linear = np.isfinite(dc_linear)

    fig, (ax, aq) = plt.subplots(
        2,
        1,
        figsize=(8.7, 8.2),
        sharex=True,
        gridspec_kw={"height_ratios": [1.45, 1.0]},
    )

    # Constant-charge branch: fully specified independent electrodynamic test.
    ax.plot(
        np.r_[0.0, flux[m_const_model]],
        np.r_[0.0, dc_const[m_const_model]],
        linewidth=1.8,
        color="0.45",
        label="Eq. 6, constant $q_{av}=3$ pC",
    )
    ax.plot(
        flux[m_const],
        mc_const[m_const],
        linestyle="none",
        marker="o",
        markersize=5.5,
        markerfacecolor="0.45",
        markeredgecolor="white",
        markeredgewidth=0.6,
        label="Published MC, constant $q_{av}$ (digitized)",
    )
    ax.plot(
        flux[m_const_model],
        eqs_const[m_const_model],
        linestyle="none",
        marker="s",
        markersize=5.5,
        markerfacecolor="white",
        markeredgecolor="0.25",
        markeredgewidth=1.2,
        label="Present EQS, constant $q_{av}$",
    )

    # Published field-dependent means. The paper states that the corresponding
    # published DC curve has the same mean; no author-supplied numerical table
    # of that broken line is available here.
    ax.plot(
        flux[m_qe],
        mc_qe[m_qe],
        linestyle="none",
        marker="o",
        markersize=6.5,
        markerfacecolor="black",
        markeredgecolor="white",
        markeredgewidth=0.7,
        label="Published MC mean, field-dependent $q_{av}$ (digitized)",
        zorder=5,
    )

    # Canonical source reconstruction: production q(E,gap) LUT derived from
    # Fig. 11a, using log10(q) monotone PCHIP and the documented 970->1013 mbar
    # field-axis mapping. The EQS markers must lie on the corresponding DC line.
    ax.plot(
        np.r_[0.0, flux[m_lut]],
        np.r_[0.0, dc_lut[m_lut]],
        linewidth=2.3,
        color="tab:orange",
        label="Canonical Fig. 11a $q(E,g)$ LUT + Eq. 6 fixed point",
        zorder=3,
    )
    ax.plot(
        flux[m_lut],
        eqs_lut[m_lut],
        linestyle="none",
        marker="D",
        markersize=5.8,
        markerfacecolor="white",
        markeredgecolor="tab:orange",
        markeredgewidth=1.5,
        label="Present EQS with the same LUT",
        zorder=4,
    )

    # Legacy interpolation diagnostic. This is deliberately visually secondary.
    ax.plot(
        np.r_[0.0, flux[m_linear]],
        np.r_[0.0, dc_linear[m_linear]],
        linewidth=1.1,
        linestyle=":",
        color="0.55",
        label="Legacy linear interpolation diagnostic",
        zorder=1,
    )

    ax.axhline(0.0, color="0.2", linewidth=0.8)
    ax.set_ylabel("Average field reduction [%]")
    ax.set_ylim(-10.0, 0.35)
    ax.grid(alpha=0.18, linewidth=0.7)
    ax.legend(frameon=False, fontsize=8.0, loc="lower left")
    ax.set_title(
        "Lippmann–Riegler Fig. 3b: stationary EQS validation and source audit"
    )
    ax.text(
        0.99,
        0.03,
        "Canonical LUT: EQS = Eq. 6 to numerical precision",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=8.5,
        color="tab:orange",
    )

    # Invert Eq. 6 at each published field-dependent point. This is not a new
    # measurement of q(E): it is the effective mean charge required by the
    # published Fig. 3b mean at the nominal rate.
    aq.plot(
        flux[m_qe],
        q_literature[m_qe],
        marker="o",
        linewidth=1.8,
        color="black",
        label="$q_{av}$ implied by published Fig. 3b mean via Eq. 6",
    )
    aq.plot(
        flux[m_lut],
        q_lut[m_lut],
        marker="D",
        markersize=5.2,
        linewidth=1.9,
        color="tab:orange",
        markerfacecolor="white",
        label="$q_{av}$ from canonical Fig. 11a LUT fixed point",
    )
    aq.plot(
        flux[m_linear],
        q_linear[m_linear],
        linewidth=1.0,
        linestyle=":",
        color="0.55",
        label="Legacy linear interpolation diagnostic",
    )
    aq.set_xlabel("Particle flux [Hz/cm²]")
    aq.set_ylabel("Effective mean avalanche charge [pC]")
    aq.set_xlim(0.0, 650.0)
    aq.set_ylim(1.15, 3.15)
    aq.grid(alpha=0.18, linewidth=0.7)
    aq.legend(frameon=False, fontsize=8.0, loc="upper right")
    aq.text(
        0.02,
        0.05,
        "Residual difference from the published mean is in the reconstructed source, not the stationary EQS solve",
        transform=aq.transAxes,
        ha="left",
        va="bottom",
        fontsize=8.2,
    )

    fig.tight_layout()
    fig.savefig(OUT)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    main()
