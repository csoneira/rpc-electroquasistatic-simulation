#!/usr/bin/env python3
from __future__ import annotations

"""Render Mariana-presentation equations as repository-local SVG assets.

The presentation is intentionally renderer-independent: Markdown viewers that do
not provide MathJax/KaTeX still display the equations because they are stored as
SVGs generated with Matplotlib's mathtext engine.
"""

from pathlib import Path

import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "publication" / "mariana_presentation_results" / "equations"

EQUATIONS: dict[str, str] = {
    "eq01_passive_source_free.svg": r"$q_{\rm dep}=0,\qquad \mathbf{I}_{\rm dep}=0$",
    "eq02_passive_evolution.svg": r"$\mathbf{C}\,\dot{\mathbf{V}}+\mathbf{G}\mathbf{V}=0$",
    "eq03_planar_drop.svg": r"$\Delta V \sim j\,\rho\,t$",
    "eq04_rate_source.svg": r"$j(x,t)=\Phi\,q_{\rm dep}\!\left(E_{\rm eff}(x,t)\right)$",
    "eq05_loaded_evolution.svg": r"$\mathbf{C}\,\dot{\mathbf{V}}+\mathbf{G}\mathbf{V}=\mathbf{I}_{\rm dep}(\mathbf{V})$",
    "eq06_townsend.svg": r"$N\sim N_0 e^{\alpha d}$",
    "eq07_loading_chain.svg": r"$\Phi\;\rightarrow\;q_{\rm dep}(E)\;\rightarrow\;j=\Phi q_{\rm dep}\;\rightarrow\;\mathrm{EQS\ field\ redistribution}$",
    "eq08_fishing_percentiles.svg": r"$P_{50}(|E|/E_0)=1.00,\qquad P_{95}(|E|/E_0)=1.12,\qquad P_{99}(|E|/E_0)=1.70$",
    "eq09_microgap_ratio.svg": r"$\dfrac{\langle |E|\rangle_{\rm microgap}}{E_0}\approx 2.48$",
    "eq10_dfh_offsets.svg": r"$[\,0,\,-35,\,+17.5,\,-17.5,\,+35\,]\ {\rm mm}$",
}


def render_equation(filename: str, expression: str) -> None:
    fig = plt.figure(figsize=(10.0, 1.15))
    fig.patch.set_alpha(0.0)
    fig.text(0.5, 0.5, expression, ha="center", va="center", fontsize=24)
    fig.savefig(
        OUT / filename,
        format="svg",
        bbox_inches="tight",
        transparent=True,
        pad_inches=0.05,
    )
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, expression in EQUATIONS.items():
        render_equation(filename, expression)
    print(f"Rendered {len(EQUATIONS)} equation SVGs to {OUT}")


if __name__ == "__main__":
    main()
