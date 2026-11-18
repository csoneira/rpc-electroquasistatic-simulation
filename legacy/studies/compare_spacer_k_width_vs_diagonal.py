from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from mrpc_analysis.general.metrics import temporal_history_dataframe
from mrpc_analysis.general.requirements import OutputRequirements, TEMPORAL_FIELD_HISTORY, merge_requirements
from mrpc_sim.step_1_deposition.deposition import GAUSSIAN_SPECIES_SPREAD_BACKEND, ZERO_SPREAD_BACKEND
from mrpc_sim.step_2_eqs_evolution.simulation import (
    FixedTimeStop,
    PhaseSpaceRegion,
    execute_region,
    spec_from_case,
)


OUT = Path("results/spacer_k_sensitivity")
CHECKPOINTS = [0.0, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0]
LAYOUT = "staggered"


def load_cfg() -> dict:
    with open("configs/global/defaults/default.json", "r", encoding="utf-8") as handle:
        cfg = json.load(handle)
    cfg["geometry"]["stagger_offsets_mm"] = [0.0, 1000.0, 1000.0]
    return cfg


def finite_width_cfg(base: dict) -> dict:
    cfg = copy.deepcopy(base)
    cfg["deposition"] = {
        "backend": GAUSSIAN_SPECIES_SPREAD_BACKEND,
        "gaussian_species_spread": {
            "electron_sigma_mm": 0.20,
            "ion_sigma_mm": 0.05,
            "truncate_sigma": 4.0,
            "respect_blocked_segments": True,
        },
    }
    return cfg


def diagonal_cfg(base: dict) -> dict:
    cfg = copy.deepcopy(base)
    cfg["deposition"] = {"backend": ZERO_SPREAD_BACKEND}
    return cfg


def reduced_gap_percent(model, V) -> np.ndarray:
    return 100.0 * (np.abs(model.gap_effective_fields(V)) / model.E0 - 1.0)


def spacer_component_currents(result, model) -> dict[str, float]:
    spacer_rows = np.asarray(
        [i for i, kind in enumerate(result.kernel.receiver_kinds) if kind == "spacer_gas_face"],
        dtype=int,
    )
    if spacer_rows.size == 0:
        return {
            "spacer_net_A": 0.0,
            "spacer_abs_A": 0.0,
            "electron_spacer_A": 0.0,
            "positive_ion_spacer_A": 0.0,
            "electron_intercept_fraction": 0.0,
            "positive_ion_intercept_fraction": 0.0,
        }

    flux_Hz_m2 = np.broadcast_to(
        model.local_flux_Hz_cm2[None, :], model.deposition_geometry.source_shape
    ) * 1.0e4
    component_data = result.kernel.integrate_component_flux_Hz_m2(flux_Hz_m2)
    out = {}
    for component_id in ("electron", "positive_ion"):
        _, receiver_j = component_data[component_id]
        receiver_I = receiver_j * result.kernel.receiver_area_m2
        spacer_I = float(np.sum(receiver_I[spacer_rows]))
        total_abs = float(np.sum(np.abs(receiver_I)))
        out[f"{component_id}_spacer_A"] = spacer_I
        out[f"{component_id}_intercept_fraction"] = (
            float(np.sum(np.abs(receiver_I[spacer_rows]))) / total_abs if total_abs else 0.0
        )

    receiver_I_total = result.receiver_current_A
    out["spacer_net_A"] = float(np.sum(receiver_I_total[spacer_rows]))
    out["spacer_abs_A"] = float(np.sum(np.abs(receiver_I_total[spacer_rows])))
    return out


def checkpoint_table(diagonal, finite) -> pd.DataFrame:
    rows = []
    for time_s in CHECKPOINTS:
        rd = reduced_gap_percent(diagonal.model, diagonal.snapshots[time_s])
        rk = reduced_gap_percent(finite.model, finite.snapshots[time_s])
        active = ~diagonal.model.blocked_columns
        diff = rk - rd
        rows.append(
            {
                "time_s": time_s,
                "diag_mean_reduced_percent": float(np.mean(rd[active])),
                "finite_mean_reduced_percent": float(np.mean(rk[active])),
                "diag_min_reduced_percent": float(np.min(rd[active])),
                "finite_min_reduced_percent": float(np.min(rk[active])),
                "max_abs_difference_pp": float(np.max(np.abs(diff[active]))),
                "rms_difference_pp": float(np.sqrt(np.mean(diff[active] ** 2))),
            }
        )
    return pd.DataFrame(rows)


def plot_profiles(diagonal, finite) -> None:
    x_mm = diagonal.model.x * 1e3
    center_mm = 0.5 * (
        diagonal.model.detector_x_min_m + diagonal.model.detector_x_max_m
    ) * 1e3
    rd = reduced_gap_percent(diagonal.model, diagonal.V)
    rk = reduced_gap_percent(finite.model, finite.V)

    fig, axes = plt.subplots(diagonal.model.n_gaps, 1, figsize=(9, 8), sharex=True)
    axes = np.atleast_1d(axes)
    for gap, ax in enumerate(axes):
        blocked = diagonal.model.blocked_columns[gap]
        rd_plot = rd[gap].astype(float).copy()
        rk_plot = rk[gap].astype(float).copy()
        rd_plot[blocked] = np.nan
        rk_plot[blocked] = np.nan
        ax.plot(x_mm, rd_plot, label="Diagonal K")
        ax.plot(x_mm, rk_plot, label="Finite-width K")
        if gap == 0:
            ax.axvspan(center_mm - 1.0, center_mm + 1.0, alpha=0.12, label="disk footprint")
        ax.set_ylabel(f"Gap {gap + 1}\nΔE/E0 [%]")
        ax.grid(True, alpha=0.25)
    axes[0].legend()
    axes[-1].set_xlabel("x [mm]")
    axes[-1].set_xlim(center_mm - 6.0, center_mm + 6.0)
    fig.suptitle("High-R, 10 kHz/cm²: one centered disk spacer in gap 1")
    fig.tight_layout()
    fig.savefig(OUT / "final_effective_gap_profiles.png", dpi=180)
    plt.close(fig)


def plot_difference(diagonal, finite) -> None:
    x_mm = diagonal.model.x * 1e3
    center_mm = 0.5 * (
        diagonal.model.detector_x_min_m + diagonal.model.detector_x_max_m
    ) * 1e3
    diff = reduced_gap_percent(finite.model, finite.V) - reduced_gap_percent(diagonal.model, diagonal.V)

    fig, axes = plt.subplots(diagonal.model.n_gaps, 1, figsize=(9, 7), sharex=True)
    axes = np.atleast_1d(axes)
    for gap, ax in enumerate(axes):
        diff_plot = diff[gap].astype(float).copy()
        diff_plot[diagonal.model.blocked_columns[gap]] = np.nan
        ax.plot(x_mm, diff_plot)
        ax.axhline(0.0, linewidth=0.8)
        if gap == 0:
            ax.axvspan(center_mm - 1.0, center_mm + 1.0, alpha=0.12)
        ax.set_ylabel(f"Gap {gap + 1}\nfinite − diag [pp]")
        ax.grid(True, alpha=0.25)
    axes[-1].set_xlabel("x [mm]")
    axes[-1].set_xlim(center_mm - 6.0, center_mm + 6.0)
    fig.suptitle("Correction caused only by finite-width K")
    fig.tight_layout()
    fig.savefig(OUT / "final_effective_gap_difference.png", dpi=180)
    plt.close(fig)


def plot_local_maps(diagonal, finite) -> None:
    center_mm = 0.5 * (
        diagonal.model.detector_x_min_m + diagonal.model.detector_x_max_m
    ) * 1e3
    maps = []
    for run in (diagonal, finite):
        _, _, emag = run.model.field_elements(run.V)
        reduced = 100.0 * (emag / run.model.E0 - 1.0)
        maps.append(np.ma.masked_where(~run.model.gas_elem, reduced))

    values = np.concatenate([m.compressed() for m in maps])
    limit = float(np.max(np.abs(values)))
    x_mm = diagonal.model.x * 1e3
    z_mm = diagonal.model.z * 1e3

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharex=True, sharey=True)
    meshes = []
    for ax, data, title in zip(axes, maps, ("Diagonal K", "Finite-width K")):
        mesh = ax.pcolormesh(x_mm, z_mm, data, shading="flat", vmin=-limit, vmax=limit, cmap="seismic")
        meshes.append(mesh)
        ax.set_title(title)
        ax.set_xlabel("x [mm]")
        ax.set_xlim(center_mm - 4.0, center_mm + 4.0)
    axes[0].set_ylabel("z [mm]")
    fig.colorbar(meshes[-1], ax=axes, label="100(|E|/E0 − 1) [%]")
    fig.suptitle("Final gas-field map near the single disk spacer (common scale)")
    fig.subplots_adjust(left=0.08, right=0.88, bottom=0.14, top=0.84, wspace=0.08)
    fig.savefig(OUT / "final_local_reduced_field_maps.png", dpi=180)
    plt.close(fig)


def plot_time(table: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    t = table["time_s"].replace(0.0, 0.1)
    ax.semilogx(t, table["max_abs_difference_pp"], marker="o", label="max |finite − diagonal|")
    ax.semilogx(t, table["rms_difference_pp"], marker="s", label="RMS difference")
    ax.set_xlabel("time [s] (0 s shown at 0.1 for log axis)")
    ax.set_ylabel("effective-gap field difference [percentage points]")
    ax.grid(True, alpha=0.25)
    ax.legend()
    ax.set_title("Growth of the finite-width-K correction")
    fig.tight_layout()
    fig.savefig(OUT / "difference_vs_time.png", dpi=180)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = load_cfg()

    diagonal_point = replace(
        spec_from_case(diagonal_cfg(base), "highR_hi", LAYOUT, "disk"),
        point_id="diagonal_K",
        label="diagonal K",
    )
    finite_point = replace(
        spec_from_case(finite_width_cfg(base), "highR_hi", LAYOUT, "disk"),
        point_id="finite_width_K",
        label="finite-width K",
    )
    region = PhaseSpaceRegion(
        region_id="single_disk_K_sensitivity",
        points=(diagonal_point, finite_point),
        metadata={"comparison": "finite-width K versus diagonal K"},
    )

    requirements = merge_requirements(
        TEMPORAL_FIELD_HISTORY,
        OutputRequirements(snapshot_times_s=tuple(CHECKPOINTS)),
    )
    region_result = execute_region(
        region,
        FixedTimeStop(300.0),
        recording_policy=requirements.recording_policy(),
    )
    results = region_result.by_id()
    diagonal = results["diagonal_K"]
    finite = results["finite_width_K"]

    table = checkpoint_table(diagonal, finite)
    table.to_csv(OUT / "checkpoint_comparison.csv", index=False)
    temporal_history_dataframe(diagonal).to_csv(OUT / "history_diagonal.csv", index=False)
    temporal_history_dataframe(finite).to_csv(OUT / "history_finite_width.csv", index=False)

    rd = reduced_gap_percent(diagonal.model, diagonal.V)
    rk = reduced_gap_percent(finite.model, finite.V)
    active = ~diagonal.model.blocked_columns
    final_diff = rk - rd
    finite_dep = finite.model.deposition_result(finite.V)
    diagonal_dep = diagonal.model.deposition_result(diagonal.V)
    spacer_currents = spacer_component_currents(finite_dep, finite.model)

    summary = {
        "case": "highR_hi",
        "layout_backend": LAYOUT,
        "geometry_description": "full 3-gap stack; one centered disk in gap 1; gaps 2-3 have off-domain spacer centers",
        "shape": "disk",
        "end_time_s": 300.0,
        "n_gaps": diagonal.model.n_gaps,
        "physical_spacer_count": 1,
        "spacer_gap_index": 0,
        "disk_width_mm": float(base["geometry"]["spacer_width_mm"]),
        "domain_mm": float(base["geometry"]["domain_mm"]),
        "flux_Hz_cm2": float(diagonal.model.flux_Hz_cm2),
        "rho_high_ohm_cm": float(base["electrical"]["rho_high_ohm_cm"]),
        "charge_closure": base["rate_loading"]["deposited_charge_model"],
        "finite_width_K": {
            "backend": GAUSSIAN_SPECIES_SPREAD_BACKEND,
            "electron_sigma_mm": 0.20,
            "ion_sigma_mm": 0.05,
            "truncate_sigma": 4.0,
        },
        "diagonal_K": {"backend": ZERO_SPREAD_BACKEND},
        "final_metrics": {
            "diagonal_mean_reduced_percent": float(np.mean(rd[active])),
            "finite_mean_reduced_percent": float(np.mean(rk[active])),
            "diagonal_min_reduced_percent": float(np.min(rd[active])),
            "finite_min_reduced_percent": float(np.min(rk[active])),
            "diagonal_max_reduced_percent": float(np.max(rd[active])),
            "finite_max_reduced_percent": float(np.max(rk[active])),
            "max_abs_difference_pp": float(np.max(np.abs(final_diff[active]))),
            "rms_difference_pp": float(np.sqrt(np.mean(final_diff[active] ** 2))),
            "mean_abs_difference_pp": float(np.mean(np.abs(final_diff[active]))),
            "diagonal_net_Idep_A": float(diagonal_dep.net_deposition_current_A),
            "finite_net_Idep_A": float(finite_dep.net_deposition_current_A),
            **spacer_currents,
        },
    }
    with open(OUT / "summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    plot_profiles(diagonal, finite)
    plot_difference(diagonal, finite)
    plot_local_maps(diagonal, finite)
    plot_time(table)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
