#!/usr/bin/env python3
from __future__ import annotations

"""Render the Mariana-presentation local-field map for the DFH staggered anchor case.

The case uses the production nodal 2D EQS model and the same 0.46 pC/gap
experimental sensitivity anchor as the archived DFH anchor study.  Because this
specific closure is constant charge, the stationary deposited-current source is
constant provided the normal gap-field polarity is preserved.  The stationary
state can therefore be solved exactly from

    Gff Vf = I_dep,free - Gfb Vfixed

instead of time-integrating to equilibrium.  The solution is accepted only if
all active gap columns preserve the reference field polarity and the stationary
free-node residual is numerically negligible.

The output shows the actual pointwise gas-field magnitude |E(x,z)| in kV/cm and
marks 0.95 E0 as a visual threshold.  The presentation's quoted 26.3% failing
fraction is defined from the gap-effective-field usability metric, not from a
pointwise local-field-area fraction.
"""

from copy import deepcopy
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import pandas as pd
from scipy.sparse.linalg import spsolve

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrpc_sim.config import load_config
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model
from run_mariana_presentation_campaign import _draw_stack, _stack_height_mm

CFG_PATH = REPO_ROOT / "configs" / "mariana_dfh_disk_study.json"
OUT = REPO_ROOT / "docs" / "publication" / "mariana_presentation_results"
FIGURE = OUT / "12_dfh_staggered_local_field_50000.svg"
SUMMARY = OUT / "12_dfh_staggered_local_field_50000_summary.csv"

RATE_HZ_CM2 = 50000.0
Q_PER_GAP_PC = 0.46
USABLE_RATIO = 0.95


def stationary_constant_charge_solution(cfg: dict):
    """Return the exact stationary state for the constant-q anchor."""
    rho = float(cfg["electrical"]["rho_low_ohm_cm"])
    model = build_operating_point_model(
        cfg,
        rho,
        RATE_HZ_CM2,
        "staggered",
        "disk",
    )

    # The capacitive state fixes the physical field orientation used to assign
    # the equal/opposite interface-current signs.
    Vref = model.initial_state()
    I_dep, _ = model.source_vector(Vref)
    rhs = I_dep[model.free_idx] - model.Gfb @ model.fixed_V
    vf = np.asarray(spsolve(model.Gff, rhs), dtype=float)
    if not np.all(np.isfinite(vf)):
        raise RuntimeError("non-finite stationary DFH anchor solution")
    V = model.full_from_free(vf)

    # Constant-q makes the source magnitude independent of field.  Verify that
    # no active column reversed polarity; otherwise the assumed signed source
    # would need a nonlinear sign iteration.
    Eeff = model.gap_effective_fields(V)
    active = ~model.blocked_columns
    reference_sign = np.sign(model.gap_effective_fields(Vref)[active])
    solved_sign = np.sign(Eeff[active])
    if np.any(reference_sign == 0.0) or np.any(solved_sign != reference_sign):
        raise RuntimeError("stationary solution changed active-gap field polarity")

    I_check, _ = model.source_vector(V)
    residual = (
        model.Gff @ V[model.free_idx]
        + model.Gfb @ model.fixed_V
        - I_check[model.free_idx]
    )
    residual_inf_A = float(np.max(np.abs(residual)))
    source_scale_A = max(float(np.max(np.abs(I_check[model.free_idx]))), 1e-30)
    relative_residual = residual_inf_A / source_scale_A
    if relative_residual > 1e-8:
        raise RuntimeError(
            f"stationary residual too large: {relative_residual:.3e} relative"
        )

    return model, V, residual_inf_A, relative_residual


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_config(CFG_PATH)
    local = deepcopy(cfg)
    local["rate_loading"]["deposited_charge_model"] = "constant"
    local["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": Q_PER_GAP_PC,
    }

    model, V, residual_inf_A, relative_residual = stationary_constant_charge_solution(local)

    _, _, field_v_m = model.field_elements(V)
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
                "stationary_solver": "direct constant-source Gff solve",
                "stationary_residual_inf_A": residual_inf_A,
                "stationary_relative_residual": relative_residual,
                "nominal_E0_kV_cm": e0_kv_cm,
                "visual_threshold_ratio": USABLE_RATIO,
                "visual_threshold_kV_cm": threshold_kv_cm,
                "local_gas_p05_kV_cm": float(np.percentile(gas_values, 5.0)),
                "local_gas_p50_kV_cm": float(np.percentile(gas_values, 50.0)),
                "local_gas_p95_kV_cm": float(np.percentile(gas_values, 95.0)),
                "local_gas_fraction_below_0p95E0": float(np.mean(gas_values < threshold_kv_cm)),
                "note": "Pointwise local-field statistic; distinct from the gap-effective-field usability fraction quoted in the presentation.",
            }
        ]
    ).to_csv(SUMMARY, index=False)

    print(f"stationary relative residual = {relative_residual:.3e}")
    print(f"wrote {FIGURE}")
    print(f"wrote {SUMMARY}")


if __name__ == "__main__":
    main()
