#!/usr/bin/env python3
from __future__ import annotations

"""Render the Mariana-presentation local-field map for the DFH staggered anchor case.

This intentionally uses the same production nodal temporal 2D EQS solver and the
same 0.46 pC/gap experimental sensitivity anchor as
``run_mariana_dfh_charge_anchor.py``.  The output differs from the existing
reduced-field map only in presentation quantity: it shows the actual local gas
field magnitude |E(x,z)| in kV/cm and marks 0.95 E0 as a visual threshold.

The 0.95 E0 contour on the local |E| map is a visual guide.  The presentation's
quoted 26.3% failing fraction is defined from the gap-effective-field usability
metric, not from a pointwise local-field-area fraction.
"""

from copy import deepcopy
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from mrpc_sim.config import load_config
from mrpc_sim.runner2d_nodal_adaptive import run_operating_point
from run_mariana_presentation_campaign import _draw_stack, _stack_height_mm

CFG_PATH = REPO_ROOT / "configs" / "mariana_dfh_disk_study.json"
OUT = REPO_ROOT / "docs" / "publication" / "mariana_presentation_results"
FIGURE = OUT / "12_dfh_staggered_local_field_50000.svg"
SUMMARY = OUT / "12_dfh_staggered_local_field_50000_summary.csv"

RATE_HZ_CM2 = 50000.0
Q_PER_GAP_PC = 0.46
END_TIME_S = 100.0
CHECKPOINTS_S = [0.0, 0.01, 0.1, 1.0, 10.0, 50.0, 100.0]
USABLE_RATIO = 0.95


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_config(CFG_PATH)
    local = deepcopy(cfg)
    local["rate_loading"]["deposited_charge_model"] = "constant"
    local["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": Q_PER_GAP_PC,
    }

    rho = float(local["electrical"]["rho_low_ohm_cm"])
    result = run_operating_point(
        local,
        point_id="mariana_dfh_local_field_0p46pC_50000_staggered",
        label="DFH staggered local-field presentation map",
        rho_ohm_cm=rho,
        rate_hz_cm2=RATE_HZ_CM2,
        layout="staggered",
        shape="disk",
        end_time_s=END_TIME_S,
        checkpoints=CHECKPOINTS_S,
    )

    model = result.model
    _, _, field_v_m = model.field_elements(result.V)
    gas = model.region_elem == 1
    field_kv_cm = field_v_m / 1e5
    gas_values = field_kv_cm[gas & np.isfinite(field_kv_cm)]

    e0_kv_cm = float(model.E0 / 1e5)
    threshold_kv_cm = USABLE_RATIO * e0_kv_cm
    p01 = float(np.percentile(gas_values, 1.0))
    p99 = float(np.percentile(gas_values, 99.0))
    vmin = max(0.0, min(p01, 0.8 * threshold_kv_cm))
    vmax = max(p99, 1.2 * e0_kv_cm)
    if not vmin < threshold_kv_cm < vmax:
        vmin = 0.0
        vmax = max(float(np.max(gas_values)), 1.2 * e0_kv_cm)

    x_mm = 0.5 * (model.x[:-1] + model.x[1:]) * 1e3
    z_mm = 0.5 * (model.z[:-1] + model.z[1:]) * 1e3
    masked_field = np.ma.masked_where(~gas, field_kv_cm)

    fig, ax = plt.subplots(figsize=(12.5, 5.3), constrained_layout=True)
    pcm = ax.pcolormesh(
        x_mm,
        z_mm,
        masked_field,
        shading="nearest",
        cmap="seismic",
        norm=TwoSlopeNorm(vmin=vmin, vcenter=threshold_kv_cm, vmax=vmax),
    )

    contour_field = np.where(gas, field_kv_cm, np.nan)
    ax.contour(
        x_mm,
        z_mm,
        contour_field,
        levels=[threshold_kv_cm],
        colors="black",
        linewidths=1.25,
    )
    _draw_stack(ax, local, "staggered", alpha=0.18)

    ax.set_xlim(0.0, float(local["geometry"]["domain_mm"]))
    ax.set_ylim(0.0, _stack_height_mm(local))
    ax.set_aspect("auto")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.grid(True, alpha=0.18)
    ax.set_title(
        "Local gas-field magnitude in the five-gap staggered disk-spacer MRPC\n"
        "50 kHz/cm², q = 0.46 pC/gap sensitivity anchor"
    )

    cb = fig.colorbar(pcm, ax=ax, fraction=0.032, pad=0.018)
    cb.set_label("Local gas-field magnitude |E| [kV/cm]")
    cb.ax.axhline(threshold_kv_cm, color="black", linewidth=1.2)

    ax.text(
        0.012,
        0.985,
        f"E0 = {e0_kv_cm:.2f} kV/cm\n"
        f"0.95 E0 = {threshold_kv_cm:.2f} kV/cm (black contour)",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=9.0,
        bbox={"facecolor": "white", "alpha": 0.88, "edgecolor": "0.55"},
        zorder=30,
    )

    fig.savefig(FIGURE, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    pd.DataFrame(
        [
            {
                "rate_Hz_cm2": RATE_HZ_CM2,
                "q_dep_per_gap_pC": Q_PER_GAP_PC,
                "layout": "staggered",
                "nominal_E0_kV_cm": e0_kv_cm,
                "visual_threshold_ratio": USABLE_RATIO,
                "visual_threshold_kV_cm": threshold_kv_cm,
                "local_gas_p05_kV_cm": float(np.percentile(gas_values, 5.0)),
                "local_gas_p50_kV_cm": float(np.percentile(gas_values, 50.0)),
                "local_gas_p95_kV_cm": float(np.percentile(gas_values, 95.0)),
                "local_gas_fraction_below_0p95E0": float(np.mean(gas_values < threshold_kv_cm)),
                "end_time_s": END_TIME_S,
                "note": "Pointwise local-field statistic; distinct from the gap-effective-field usability fraction quoted in the presentation.",
            }
        ]
    ).to_csv(SUMMARY, index=False)

    print(f"wrote {FIGURE}")
    print(f"wrote {SUMMARY}")


if __name__ == "__main__":
    main()
