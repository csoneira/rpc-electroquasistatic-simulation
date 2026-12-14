#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from scipy.optimize import brentq

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.geometry2d import spacer_centers_by_gap_mm
from mrpc_sim.step_1_deposition.lippmann_riegler_lut import charge_pC
from mrpc_sim.runner2d_nodal_adaptive import (
    build_operating_point_model,
    run_operating_point,
)


DEFAULT_CFG = REPO_ROOT / "configs/global/defaults/default.json"
DFH_CFG = REPO_ROOT / "legacy/configs/studies/dfh_disk_study/mariana_dfh_disk_study.json"


def _savefig(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _gap_bounds_mm(cfg: dict) -> list[tuple[float, float]]:
    g = cfg["geometry"]
    glass = float(g["glass_thickness_mm"])
    gap = float(g["gap_mm"])
    bounds = []
    z = 0.0
    for plate in range(int(g["n_gaps"]) + 1):
        z += glass
        if plate < int(g["n_gaps"]):
            bounds.append((z, z + gap))
            z += gap
    return bounds


def _stack_height_mm(cfg: dict) -> float:
    g = cfg["geometry"]
    return (
        (int(g["n_gaps"]) + 1) * float(g["glass_thickness_mm"])
        + int(g["n_gaps"]) * float(g["gap_mm"])
    )


def _draw_stack(ax, cfg: dict, layout: str, alpha: float = 1.0) -> None:
    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    glass = float(g["glass_thickness_mm"])
    width = float(g["spacer_width_mm"])
    domain = float(g["domain_mm"])
    bounds = _gap_bounds_mm(cfg)

    z = 0.0
    for plate in range(n_gaps + 1):
        ax.add_patch(
            Rectangle(
                (0.0, z),
                domain,
                glass,
                facecolor="0.88",
                edgecolor="0.45",
                linewidth=0.5,
                alpha=alpha,
                zorder=2,
            )
        )
        z += glass
        if plate < n_gaps:
            z += float(g["gap_mm"])

    centers = spacer_centers_by_gap_mm(cfg, layout)
    for gap_index, (z0, z1) in enumerate(bounds):
        for center in centers[gap_index]:
            ax.add_patch(
                Rectangle(
                    (float(center) - 0.5 * width, z0),
                    width,
                    z1 - z0,
                    facecolor="0.25",
                    edgecolor="0.08",
                    linewidth=0.7,
                    zorder=5,
                )
            )


def make_geometry_figure(cfg: dict, out: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(12.0, 5.6), constrained_layout=True)
    for ax, layout, title in zip(
        axes,
        ["aligned", "staggered"],
        ["Aligned disk spacers", "Staggered disk spacers"],
    ):
        _draw_stack(ax, cfg, layout)
        ax.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
        ax.set_ylim(0.0, _stack_height_mm(cfg))
        ax.set_aspect("auto")
        ax.set_ylabel("z [mm]")
        ax.set_title(title)
        ax.grid(True, alpha=0.15)
    axes[-1].set_xlabel("x [mm]")
    fig.suptitle("Same MRPC stack, different disk-spacer correlation across gaps")
    _savefig(fig, out / "01_geometry_aligned_vs_staggered.svg")


def _potential_map(
    model,
    V,
    cfg: dict,
    layout: str,
    title: str,
    path: Path,
    xlim: tuple[float, float] | None = None,
) -> None:
    grid = model.potential_grid(V) / 1e3
    x_mm = model.x * 1e3
    z_mm = model.z * 1e3
    fig, ax = plt.subplots(figsize=(11.5, 4.4), constrained_layout=True)
    pcm = ax.pcolormesh(x_mm, z_mm, grid, shading="auto")
    levels = np.linspace(0.0, model.V_HV / 1e3, 19)
    ax.contour(x_mm, z_mm, grid, levels=levels, linewidths=0.5, alpha=0.65)
    _draw_stack(ax, cfg, layout, alpha=0.22)
    ax.set_ylim(0.0, z_mm[-1])
    if xlim is None:
        ax.set_xlim(x_mm[0], x_mm[-1])
        ax.set_aspect("auto")
    else:
        ax.set_xlim(*xlim)
        ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.18)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title(title)
    cb = fig.colorbar(pcm, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Potential V [kV]")
    _savefig(fig, path)


def make_passive_electrostatic_and_relaxation(cfg: dict, out: Path) -> None:
    passive = deepcopy(cfg)
    passive["rate_loading"]["deposited_charge_model"] = "zero"
    rho = float(passive["electrical"]["rho_low_ohm_cm"])
    model = build_operating_point_model(passive, rho, 0.0, "staggered", "disk")
    V0 = model.initial_state()
    _potential_map(
        model,
        V0,
        passive,
        "staggered",
        "Instantaneous capacitive/electrostatic state at t = 0+",
        out / "02_static_staggered_potential_full.svg",
    )
    middle_gap = int(passive["geometry"]["n_gaps"]) // 2
    center = float(spacer_centers_by_gap_mm(passive, "staggered")[middle_gap][0])
    _potential_map(
        model,
        V0,
        passive,
        "staggered",
        "Potential and equipotentials around one staggered disk spacer",
        out / "02_static_staggered_potential_zoom.svg",
        xlim=(center - 4.0, center + 4.0),
    )

    checkpoints = [0.0, 0.01, 0.1, 1.0, 10.0]
    result = run_operating_point(
        passive,
        point_id="mariana_passive_relaxation",
        label="passive relaxation after HV step",
        rho_ohm_cm=rho,
        rate_hz_cm2=0.0,
        layout="staggered",
        shape="disk",
        end_time_s=10.0,
        checkpoints=checkpoints,
    )
    times = [t for t in checkpoints if t in result.snapshots]
    ncols = 3
    nrows = int(np.ceil(len(times) / ncols))
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(13.0, 3.4 * nrows),
        constrained_layout=True,
        squeeze=False,
    )
    vmin, vmax = 0.0, result.model.V_HV / 1e3
    pcm = None
    for ax, time_s in zip(axes.flat, times):
        grid = result.model.potential_grid(result.snapshots[time_s]) / 1e3
        pcm = ax.pcolormesh(
            result.model.x * 1e3,
            result.model.z * 1e3,
            grid,
            shading="auto",
            vmin=vmin,
            vmax=vmax,
        )
        _draw_stack(ax, passive, "staggered", alpha=0.18)
        ax.set_xlim(0.0, float(passive["geometry"]["domain_mm"]))
        ax.set_ylim(0.0, _stack_height_mm(passive))
        ax.set_title(f"t = {time_s:g} s")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.grid(True, alpha=0.14)
    for ax in axes.flat[len(times):]:
        ax.axis("off")
    if pcm is not None:
        cb = fig.colorbar(pcm, ax=axes, fraction=0.018, pad=0.015)
        cb.set_label("Potential V [kV]")
    fig.suptitle("Slow EQS relaxation after the instantaneous HV-step response")
    _savefig(fig, out / "03_passive_potential_time_frames.svg")
    result.history.to_csv(out / "03_passive_relaxation_history.csv", index=False)


def make_interface_current_map(cfg: dict, out: Path) -> None:
    loaded = deepcopy(cfg)
    loaded["rate_loading"]["deposited_charge_model"] = "lippmann_riegler_qEg_lut"
    loaded["rate_loading"]["lippmann_riegler_qEg_lut"] = {
        "pressure_mbar": 1013.0,
        "low_field_turnoff_width_kV_cm": 2.0,
        "derivative_step_kV_cm": 0.001,
    }
    rho = float(loaded["electrical"]["rho_low_ohm_cm"])
    result = run_operating_point(
        loaded,
        point_id="mariana_interface_loading",
        label="50 kHz/cm2 interface loading",
        rho_ohm_cm=rho,
        rate_hz_cm2=50000.0,
        layout="staggered",
        shape="disk",
        end_time_s=30.0,
        checkpoints=[0.0, 0.01, 0.1, 1.0, 10.0, 30.0],
    )
    _, jmap = result.model.source_vector(result.V)
    gap_index = int(loaded["geometry"]["n_gaps"]) // 2
    center = float(spacer_centers_by_gap_mm(loaded, "staggered")[gap_index][0])
    x_mm = result.model.x * 1e3
    mask = (x_mm >= center - 6.0) & (x_mm <= center + 6.0)
    j = jmap[gap_index, mask] * 1e9
    signed_interfaces = np.vstack([j, -j])

    fig, ax = plt.subplots(figsize=(10.5, 3.4), constrained_layout=True)
    span = max(float(np.max(np.abs(signed_interfaces))), 1e-12)
    pcm = ax.imshow(
        signed_interfaces,
        extent=[x_mm[mask][0], x_mm[mask][-1], 0.0, 2.0],
        aspect="auto",
        origin="lower",
        cmap="seismic",
        norm=TwoSlopeNorm(vmin=-span, vcenter=0.0, vmax=span),
    )
    ax.axvspan(
        center - 0.5 * float(loaded["geometry"]["spacer_width_mm"]),
        center + 0.5 * float(loaded["geometry"]["spacer_width_mm"]),
        facecolor="0.35",
        alpha=0.35,
        label="spacer-blocked source",
    )
    ax.set_yticks([0.5, 1.5], ["upper interface  -j", "lower interface  +j"])
    ax.set_xlabel("x [mm]")
    ax.set_title("Equal/opposite deposited-current source around one disk spacer")
    ax.grid(True, axis="x", alpha=0.2)
    cb = fig.colorbar(pcm, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Interface source current density [nA/cm²]")
    _savefig(fig, out / "04_interface_current_density_around_spacer.svg")
    result.history.to_csv(out / "04_high_rate_loading_history.csv", index=False)


def _planar_equilibrium_field_ratio(
    rate_hz_cm2: float,
    rho_ohm_cm: float,
    gap_mm: float,
    glass_mm: float,
    voltage_V: float,
) -> float:
    if rate_hz_cm2 <= 0.0:
        return 1.0
    d_m = gap_mm * 1e-3
    t_m = glass_mm * 1e-3
    rho_ohm_m = rho_ohm_cm / 100.0
    E0_V_m = voltage_V / d_m

    def residual(E_V_m: float) -> float:
        E_kV_cm = max(E_V_m, 0.0) / 1e5
        q_C = float(
            charge_pC(
                E_kV_cm,
                gap_mm,
                pressure_mbar=1013.0,
                low_field_turnoff_width_kV_cm=2.0,
            )
        ) * 1e-12
        j_A_m2 = rate_hz_cm2 * q_C * 1e4
        predicted = (voltage_V - 2.0 * rho_ohm_m * t_m * j_A_m2) / d_m
        return E_V_m - predicted

    lo = 0.0
    hi = E0_V_m
    return float(brentq(residual, lo, hi) / E0_V_m)


def make_resistivity_rate_scan(out: Path) -> None:
    gap_mm = 0.25
    glass_mm = 0.7
    voltage_V = 2500.0
    rates = np.logspace(-2, 6, 90)
    rhos = [2.1e10, 1.0e11, 5.0e11, 1.3e12]
    labels = ["2.1e10 Ω cm", "1e11 Ω cm", "5e11 Ω cm", "1.3e12 Ω cm (float glass scale)"]
    rows = []
    fig, ax = plt.subplots(figsize=(9.2, 5.3), constrained_layout=True)
    for rho, label in zip(rhos, labels):
        ratio = np.asarray(
            [
                _planar_equilibrium_field_ratio(rate, rho, gap_mm, glass_mm, voltage_V)
                for rate in rates
            ]
        )
        reduced = 100.0 * (ratio - 1.0)
        ax.semilogx(rates, reduced, label=label)
        for rate, value in zip(rates, reduced):
            rows.append({"rate_Hz_cm2": rate, "rho_ohm_cm": rho, "reduced_field_percent": value})
    ax.axvline(50000.0, linestyle="--", linewidth=1.0, label="50 kHz/cm² study point")
    ax.grid(True, which="both", alpha=0.25)
    ax.set_xlabel("Irradiation rate [Hz/cm²]")
    ax.set_ylabel("100 (E/E0 - 1) [%]")
    ax.set_title("Planar DC control: field loss versus rate and glass resistivity")
    ax.legend(fontsize=8)
    _savefig(fig, out / "07_reduced_field_vs_rate_by_resistivity.svg")
    pd.DataFrame(rows).to_csv(out / "07_reduced_field_vs_rate_by_resistivity.csv", index=False)


def _result_metrics(result, closure: str, rate: float) -> tuple[dict, pd.DataFrame]:
    model = result.model
    E = np.abs(model.gap_effective_fields(result.V))
    ratio = E / model.E0
    active = ~model.blocked_columns
    values = ratio[active]
    row = {
        "closure": closure,
        "rate_Hz_cm2": rate,
        "layout": result.layout,
        "mean_E_over_E0_active": float(np.mean(values)),
        "median_E_over_E0_active": float(np.median(values)),
        "p05_E_over_E0_active": float(np.percentile(values, 5)),
        "p95_E_over_E0_active": float(np.percentile(values, 95)),
        "frac_active_below_0p95": float(np.mean(values < 0.95)),
        "frac_active_below_0p90": float(np.mean(values < 0.90)),
        "frac_active_below_0p80": float(np.mean(values < 0.80)),
        "last_step_change_fraction": float(result.history.iloc[-1]["max_gap_field_change_fraction"]),
    }
    counts = {}
    for threshold in (0.95, 0.90, 0.80):
        usable = (~model.blocked_columns) & (ratio >= threshold)
        count = np.sum(usable, axis=0)
        counts[threshold] = count
        row[f"mean_usable_gaps_Egt_{threshold:.2f}"] = float(np.mean(count))
        row[f"frac_x_all_5_usable_Egt_{threshold:.2f}"] = float(np.mean(count == model.n_gaps))
        row[f"frac_x_at_least_4_usable_Egt_{threshold:.2f}"] = float(np.mean(count >= model.n_gaps - 1))
        row[f"frac_x_zero_usable_Egt_{threshold:.2f}"] = float(np.mean(count == 0))

    rows = []
    x_mm = model.x * 1e3
    for ix, x in enumerate(x_mm):
        item = {"x_mm": x}
        for threshold, count in counts.items():
            item[f"usable_gaps_Egt_{threshold:.2f}"] = int(count[ix])
        rows.append(item)
    return row, pd.DataFrame(rows)


def _plot_reduced_field_map(result, cfg: dict, title: str, path: Path, span_percent: float) -> None:
    model = result.model
    _, _, E = model.field_elements(result.V)
    gas = model.region_elem == 1
    reduced = 100.0 * (E / model.E0 - 1.0)
    x_mm = 0.5 * (model.x[:-1] + model.x[1:]) * 1e3
    z_mm = 0.5 * (model.z[:-1] + model.z[1:]) * 1e3
    fig, ax = plt.subplots(figsize=(12.0, 4.5), constrained_layout=True)
    pcm = ax.pcolormesh(
        x_mm,
        z_mm,
        np.ma.masked_where(~gas, reduced),
        shading="nearest",
        cmap="seismic",
        norm=TwoSlopeNorm(vmin=-span_percent, vcenter=0.0, vmax=span_percent),
    )
    _draw_stack(ax, cfg, result.layout, alpha=0.18)
    ax.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
    ax.set_ylim(0.0, _stack_height_mm(cfg))
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title(title)
    ax.grid(True, alpha=0.15)
    cb = fig.colorbar(pcm, ax=ax, fraction=0.025, pad=0.02)
    cb.set_label("100 (|E|/E0 - 1) [%]")
    _savefig(fig, path)


def _plot_gap_profiles_pair(results: dict[str, object], cfg: dict, closure: str, rate: float, out: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 7.0), constrained_layout=True, sharex=True, sharey=True)
    for ax, layout in zip(axes, ["aligned", "staggered"]):
        result = results[layout]
        ratio = np.abs(result.model.gap_effective_fields(result.V)) / result.model.E0
        for gap in range(result.model.n_gaps):
            y = 100.0 * (ratio[gap] - 1.0)
            y = np.ma.masked_where(result.model.blocked_columns[gap], y)
            ax.plot(result.model.x * 1e3, y, label=f"gap {gap + 1}")
        ax.axhline(0.0, linewidth=0.8)
        ax.set_ylabel("100 (Eeff/E0 - 1) [%]")
        ax.set_title(layout.capitalize())
        ax.grid(True, alpha=0.23)
        ax.legend(ncol=5, fontsize=7)
    axes[-1].set_xlabel("x [mm]")
    fig.suptitle(f"DFH representative half-stack: {rate:g} Hz/cm², {closure}")
    _savefig(fig, out / f"08_dfh_gap_profiles_{closure}_{rate:g}.svg")


def run_dfh_campaign(cfg: dict, out: Path, mode: str) -> None:
    E0_kV_cm = float(cfg["electrical"]["voltage_per_gap_V"]) / float(cfg["geometry"]["gap_mm"]) / 100.0
    q_nom_pC = float(
        charge_pC(
            E0_kV_cm,
            float(cfg["geometry"]["gap_mm"]),
            pressure_mbar=1013.0,
            low_field_turnoff_width_kV_cm=2.0,
        )
    )
    rho = float(cfg["electrical"]["rho_low_ohm_cm"])
    end_time = 30.0 if mode == "pilot" else 100.0
    checkpoints = [0.0, 0.01, 0.1, 1.0, 10.0, end_time]
    metrics = []
    all_results: dict[tuple[str, float], dict[str, object]] = {}

    plan = [
        ("lippmann_riegler_qEg_lut", 0.013),
        ("lippmann_riegler_qEg_lut", 50000.0),
        ("constant", 50000.0),
    ]
    for closure, rate in plan:
        results: dict[str, object] = {}
        for layout in ("aligned", "staggered"):
            local = deepcopy(cfg)
            local["rate_loading"]["deposited_charge_model"] = closure
            if closure == "constant":
                local["rate_loading"]["reference_charge"] = {
                    "source": "fixed_pC",
                    "value_pC": q_nom_pC,
                }
            result = run_operating_point(
                local,
                point_id=f"dfh_{closure}_{rate:g}_{layout}",
                label="DFH representative half-stack",
                rho_ohm_cm=rho,
                rate_hz_cm2=rate,
                layout=layout,
                shape="disk",
                end_time_s=end_time,
                checkpoints=checkpoints,
            )
            results[layout] = result
            row, counts = _result_metrics(result, closure, rate)
            metrics.append(row)
            counts.to_csv(out / f"08_dfh_usable_gaps_{closure}_{rate:g}_{layout}.csv", index=False)
            result.history.to_csv(out / f"08_dfh_history_{closure}_{rate:g}_{layout}.csv", index=False)
        all_results[(closure, rate)] = results

        active_values = []
        for result in results.values():
            _, _, E = result.model.field_elements(result.V)
            gas = result.model.region_elem == 1
            active_values.extend((100.0 * (E[gas] / result.model.E0 - 1.0)).tolist())
        robust = float(np.percentile(np.abs(active_values), 99.0)) if active_values else 5.0
        span = max(5.0, min(80.0, robust))
        for layout, result in results.items():
            _plot_reduced_field_map(
                result,
                cfg,
                f"DFH representative half-stack: {layout}, {rate:g} Hz/cm², {closure}",
                out / f"08_dfh_reduced_field_{closure}_{rate:g}_{layout}.svg",
                span,
            )
        _plot_gap_profiles_pair(results, cfg, closure, rate, out)

    table = pd.DataFrame(metrics)
    table.to_csv(out / "08_dfh_layout_metrics.csv", index=False)
    provenance = {
        "nominal_field_kV_cm": E0_kV_cm,
        "matched_constant_q_pC": q_nom_pC,
        "rho_ohm_cm": rho,
        "end_time_s": end_time,
        "stagger_offsets_mm": cfg["geometry"]["stagger_offsets_mm"],
        "interpretation": (
            "Representative published-geometry IFIN/CBM disk-spacer electrical half-stack. "
            "The Lippmann-Riegler q(E,gap) LUT is not calibrated to the reported DFH gas mixture; "
            "constant-q is matched to the LUT at nominal field to isolate source-feedback sensitivity."
        ),
    }
    with (out / "08_dfh_provenance.json").open("w", encoding="utf-8") as handle:
        json.dump(provenance, handle, indent=2)


def write_readme(out: Path) -> None:
    text = """# Mariana presentation generated results

Generated by `scripts/run_mariana_presentation_campaign.py` on the `presentation-mariana` branch.

The figures are deliberately organized by presentation section number. Existing literature-validation figures under `docs/documentation/publication/reference_data/` remain the canonical source for the Lippmann-Riegler and Carboni validation slides.

Important: `08_dfh_*` is a representative published-geometry electrical half-stack study, not a claim that the repository now contains a fully calibrated DFH detector model. The source-model caveat is archived in `08_dfh_provenance.json` and `MARIANA_PRESENTATION_CAMPAIGN.md`.
"""
    (out / "README.md").write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "docs/documentation/publication/mariana_presentation_results",
    )
    parser.add_argument("--mode", choices=["pilot", "full"], default="pilot")
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    reference = load_config(DEFAULT_CFG)
    dfh = load_config(DFH_CFG)
    make_geometry_figure(reference, out)
    make_passive_electrostatic_and_relaxation(reference, out)
    make_interface_current_map(reference, out)
    make_resistivity_rate_scan(out)
    run_dfh_campaign(dfh, out, args.mode)
    write_readme(out)
    print(f"Mariana presentation campaign outputs written to {out}")


if __name__ == "__main__":
    main()
