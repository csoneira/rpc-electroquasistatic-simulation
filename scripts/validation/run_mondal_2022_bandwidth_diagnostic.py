from __future__ import annotations

"""Electronics-throughput diagnostic for Mondal et al. 2022 Fig. 11.

This is not part of the EQS field model. It tests whether the published
strip-hit-rate coordinate implies a total self-triggered data rate comparable
to the quoted MuCh-XYTER/e-link throughput.

The paper defines the Fig. 11 coordinate as average strip hits per second per
surface unit in the detector readout region. It reports an 11-strip pickup,
2.3 cm strip width, 2.5 cm pitch, a 30 x 30 cm pickup panel, and a quoted
maximum acceptable rate of 10 million samples/s for 128 channels with one
e-link. Only 12 channels were used in the beam test (11 RPC + trigger).

Because the exact area convention used in the Fig. 11 normalization is not
spelled out numerically, two transparent bounds are shown:
  A_copper = 11 * 2.3 cm * 30 cm = 759 cm2
  A_panel  = 30 cm * 30 cm = 900 cm2
No efficiency model is fitted here.
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validation.run_mondal_2022_gifpp import DATA, load_digitized

OUT = ROOT / "results" / "validation" / "mondal_2022_gifpp"
OUT.mkdir(parents=True, exist_ok=True)

N_STRIPS = 11
STRIP_WIDTH_CM = 2.3
STRIP_LENGTH_CM = 30.0
PANEL_AREA_CM2 = 30.0 * 30.0
COPPER_STRIP_AREA_CM2 = N_STRIPS * STRIP_WIDTH_CM * STRIP_LENGTH_CM
QUOTED_ELINK_LIMIT_SAMPLES_S = 10.0e6


def main() -> None:
    rate_data = load_digitized(
        DATA / "efficiency_vs_hit_rate.csv",
        ("hit_rate_Hz_cm2", "efficiency_percent"),
    )
    if rate_data is None:
        raise RuntimeError("Digitized Mondal Fig. 11 data are required")

    df = rate_data.copy()
    df["total_strip_hits_s_using_copper_area"] = (
        df["hit_rate_Hz_cm2"] * COPPER_STRIP_AREA_CM2
    )
    df["total_strip_hits_s_using_full_panel_area"] = (
        df["hit_rate_Hz_cm2"] * PANEL_AREA_CM2
    )
    df["fraction_of_10M_limit_copper_area"] = (
        df["total_strip_hits_s_using_copper_area"] / QUOTED_ELINK_LIMIT_SAMPLES_S
    )
    df["fraction_of_10M_limit_panel_area"] = (
        df["total_strip_hits_s_using_full_panel_area"] / QUOTED_ELINK_LIMIT_SAMPLES_S
    )
    df.to_csv(OUT / "bandwidth_diagnostic.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    x_lo = df["total_strip_hits_s_using_copper_area"].to_numpy() / 1e6
    x_hi = df["total_strip_hits_s_using_full_panel_area"].to_numpy() / 1e6
    eff = df["efficiency_percent"].to_numpy()

    for lo, hi, y in zip(x_lo, x_hi, eff):
        ax.plot([lo, hi], [y, y], lw=3, alpha=0.28)
    ax.scatter(x_lo, eff, s=46, label="759 cm² summed strip-copper area")
    ax.scatter(x_hi, eff, s=46, marker="s", label="900 cm² full pickup-panel area")
    ax.axvline(
        QUOTED_ELINK_LIMIT_SAMPLES_S / 1e6,
        ls="--",
        lw=1.8,
        label="quoted 10 M samples/s e-link limit",
    )
    ax.set_xlabel("Estimated total self-triggered strip-hit throughput [million hits/s]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Mondal 2022: Fig. 11 rate coordinate vs quoted readout throughput")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.3)
    fig.tight_layout()
    fig.savefig(OUT / "efficiency_vs_estimated_elink_throughput.png", dpi=190)
    plt.close(fig)

    highest = df.iloc[-1]
    lines = [
        "Mondal 2022 electronics-throughput diagnostic",
        "",
        f"summed strip-copper area = {COPPER_STRIP_AREA_CM2:.6g} cm2",
        f"full pickup-panel area = {PANEL_AREA_CM2:.6g} cm2",
        f"quoted maximum acceptable data rate = {QUOTED_ELINK_LIMIT_SAMPLES_S/1e6:.6g} million samples/s",
        "",
        "Highest digitized Fig. 11 point:",
        f"  strip-hit density = {highest['hit_rate_Hz_cm2']/1000.0:.6g} kHz/cm2",
        f"  measured efficiency = {highest['efficiency_percent']:.6g} %",
        f"  total hits using 759 cm2 = {highest['total_strip_hits_s_using_copper_area']/1e6:.6g} million/s",
        f"  fraction of 10M limit = {highest['fraction_of_10M_limit_copper_area']:.6g}",
        f"  total hits using 900 cm2 = {highest['total_strip_hits_s_using_full_panel_area']/1e6:.6g} million/s",
        f"  fraction of 10M limit = {highest['fraction_of_10M_limit_panel_area']:.6g}",
        "",
        "Interpretation:",
        "- The last Fig. 11 points are in the same numerical throughput range as the quoted e-link limit.",
        "- This is only a plausibility diagnostic. The paper does not state that link saturation caused the measured inefficiency, and samples/s need not map perfectly one-to-one to the offline strip-hit count.",
        "- The authors themselves state that frequent threshold crossings consume usable bandwidth and that the 50 fC threshold was chosen to control the data rate.",
        "- Therefore Fig. 11 should not be treated as a pure measurement of effective gas field without an electronics-efficiency correction.",
    ]
    (OUT / "bandwidth_diagnostic_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
