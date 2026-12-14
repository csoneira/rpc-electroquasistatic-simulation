#!/usr/bin/env python3
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.progress import ProgressBar

FIGURE_FILES = {
    "lowR_cos_local_field": "lowR_cos_local_field_equilibrium_zoom_symmetric_marked.png",
    "lowR_hi_local_field": "lowR_hi_local_field_equilibrium_zoom_symmetric_marked.png",
    "highR_cos_local_field": "highR_cos_local_field_equilibrium_zoom_symmetric_marked.png",
    "highR_hi_local_field": "highR_hi_local_field_equilibrium_zoom_symmetric_marked.png",
    "all_cases_local_field": "all_cases_local_field_equilibrium_zoom_symmetric_marked.png",
    "glass_charge_density_equilibrium": "glass_charge_density_equilibrium.png",
    "glass_charge_density_equilibrium_zoom": "glass_charge_density_equilibrium_zoom.png",
    "glass_charge_density_equilibrium_symlog": "glass_charge_density_equilibrium_symlog.png",
    "glass_current_density_equilibrium": "glass_current_density_equilibrium.png",
    "glass_current_density_equilibrium_zoom": "glass_current_density_equilibrium_zoom.png",
    "field_per_gap_vs_x_equilibrium_4x2": "field_per_gap_vs_x_equilibrium_4x2.png",
    "mean_reduced_field_vs_x_equilibrium_4x2": "mean_reduced_field_vs_x_equilibrium_4x2.png",
    "efficiency_vs_x_four_corners": "efficiency_vs_x_four_corners.png",
    "efficiency_vs_x_zoom_left_group": "efficiency_vs_x_zoom_left_group.png",
    "highR_high_mu_and_efficiency": "highR_high_mu_and_efficiency.png",
    "field_statistics_vs_time": "field_statistics_vs_time.png",
    "mean_current_vs_time": "mean_current_vs_time.png",
    "highrate_multitime_field_2x2": "highrate_multitime_field_2x2.png",
    "cosmic_multitime_field_2x2": "cosmic_multitime_field_2x2.png",
    "median_effective_field_vs_nominal": "median_effective_field_vs_nominal.png",
    "cosmic_stationarity_validation": "cosmic_stationarity_validation.png",
    "mesh_resolution_staggered": "mesh_resolution_staggered.png",
    "mesh_resolution_aligned": "mesh_resolution_aligned.png",
    "mean_field_compare_staggered": "mean_field_compare_staggered.png",
    "mean_field_compare_aligned": "mean_field_compare_aligned.png",
    "relative_deviation_staggered": "relative_deviation_staggered.png",
    "relative_deviation_aligned": "relative_deviation_aligned.png",
}

PROFILE_FIGURES = {
    "lowR_cos_local_field",
    "lowR_hi_local_field",
    "highR_cos_local_field",
    "highR_hi_local_field",
    "all_cases_local_field",
    "field_per_gap_vs_x_equilibrium_4x2",
    "mean_reduced_field_vs_x_equilibrium_4x2",
    "efficiency_vs_x_four_corners",
    "efficiency_vs_x_zoom_left_group",
    "highR_high_mu_and_efficiency",
}
CHARGE_FIGURES = {
    "glass_charge_density_equilibrium",
    "glass_charge_density_equilibrium_zoom",
    "glass_charge_density_equilibrium_symlog",
}
CURRENT_FIGURES = {
    "glass_current_density_equilibrium",
    "glass_current_density_equilibrium_zoom",
}
HISTORY_FIGURES = {"field_statistics_vs_time", "mean_current_vs_time"}
SNAPSHOT_FIGURES = {
    "highrate_multitime_field_2x2",
    "cosmic_multitime_field_2x2",
    "cosmic_stationarity_validation",
}
SUMMARY_FIGURES = {"median_effective_field_vs_nominal"}
MESH_FIGURES = {name for name in FIGURE_FILES if name.startswith(("mesh_", "mean_field_compare_", "relative_deviation_"))}
LEGACY_FIGURE_FILES = {
    "lowR_cos_local_field.png",
    "lowR_hi_local_field.png",
    "highR_cos_local_field.png",
    "highR_hi_local_field.png",
    "mean_field_vs_x_4x2.png",
    "mean_field_vs_x_equilibrium_4x2.png",
    "mean_reduced_field_vs_x_4x2.png",
    "efficiency_vs_x_4x2.png",
    "mean_field_vs_time.png",
}
FIGURE_SUFFIXES = {".png", ".pdf", ".svg"}
STAGING_DIRECTORY = ".NEXT"
LAST_DIRECTORY = "LAST"
ALL_CASES = {"lowR_cos", "lowR_hi", "highR_cos", "highR_hi"}


def configured_plot_cases(cfg):
    cases = cfg["plotting"].get("cases", list(ALL_CASES))
    if not isinstance(cases, list) or not cases:
        raise ValueError("plotting.cases must be a non-empty JSON list.")
    unknown = sorted(set(cases) - ALL_CASES)
    duplicates = sorted({case for case in cases if cases.count(case) > 1})
    if unknown or duplicates:
        details = []
        if unknown:
            details.append(f"unknown: {unknown}")
        if duplicates:
            details.append(f"duplicated: {duplicates}")
        raise ValueError("Invalid plotting.cases (" + "; ".join(details) + ").")
    return set(cases)


def figures_for_cases(selected, cases):
    """Remove manifest outputs that cannot exist for the configured cases."""
    selected = set(selected)
    for case in ALL_CASES - cases:
        selected.discard(f"{case}_local_field")
    if "highR_hi" not in cases:
        selected.discard("highR_high_mu_and_efficiency")
    if not cases & {"lowR_hi", "highR_hi"}:
        selected.discard("highrate_multitime_field_2x2")
    if not cases & {"lowR_cos", "highR_cos"}:
        selected.discard("cosmic_multitime_field_2x2")
        selected.discard("cosmic_stationarity_validation")
    return selected


def load_figure_selection(path):
    with Path(path).open(encoding="utf-8") as f:
        selection = json.load(f)
    if set(selection) != {"plot", "non-plot"}:
        raise ValueError("Figure selection must contain exactly 'plot' and 'non-plot'.")
    if not all(isinstance(selection[key], list) for key in selection):
        raise ValueError("Both figure-selection categories must be JSON lists.")

    plotted = selection["plot"]
    skipped = selection["non-plot"]
    entries = plotted + skipped
    unknown = sorted(set(entries) - set(FIGURE_FILES))
    missing = sorted(set(FIGURE_FILES) - set(entries))
    duplicates = sorted({name for name in entries if entries.count(name) > 1})
    if unknown or missing or duplicates:
        details = []
        if unknown:
            details.append(f"unknown: {unknown}")
        if missing:
            details.append(f"missing: {missing}")
        if duplicates:
            details.append(f"duplicated: {duplicates}")
        raise ValueError("Invalid figure selection (" + "; ".join(details) + ").")
    return set(plotted)


def validate_snapshot_stationarity(path, cfg):
    df = pd.read_csv(path)
    tolerance = float(
        cfg["simulation"].get("equilibrium_max_snapshot_change_kVcm", 0.001)
    )
    problems = []
    for (case, layout), group in df.groupby(["case", "layout"]):
        times = sorted(group.time_s.unique())
        if len(times) < 2:
            problems.append(f"{case}/{layout}: fewer than two snapshots")
            continue
        expected = float(
            cfg["simulation"].get("case_end_times_s", {}).get(
                case,
                cfg["simulation"][
                    "cosmic_end_s" if case.endswith("cos") else "high_rate_end_s"
                ],
            )
        )
        if not np.isclose(times[-1], expected):
            problems.append(
                f"{case}/{layout}: final snapshot {times[-1]:g} s, expected {expected:g} s"
            )
            continue
        previous = group[group.time_s == times[-2]].sort_values(["gap", "x_mm"])
        final = group[group.time_s == times[-1]].sort_values(["gap", "x_mm"])
        if len(previous) != len(final):
            problems.append(f"{case}/{layout}: snapshot meshes do not match")
            continue
        active = ~final.is_spacer.to_numpy(bool)
        change = np.max(
            np.abs(
                final.E_kVcm.to_numpy()[active]
                - previous.E_kVcm.to_numpy()[active]
            )
        )
        if change > tolerance:
            problems.append(
                f"{case}/{layout}: max last-snapshot change {change:.6g} kV/cm "
                f"> {tolerance:g} kV/cm"
            )
    if problems:
        raise ValueError(
            "Results are not validated equilibrium states; rerun "
            "legacy/free_scripts/run_corners.py. " + "; ".join(problems)
        )


def prepare_staging_directory(outdir):
    outdir = Path(outdir)
    resolved = outdir.resolve()
    if resolved == Path(resolved.anchor) or resolved == Path.home().resolve():
        raise ValueError(f"Refusing to use broad output directory: {resolved}")
    outdir.mkdir(parents=True, exist_ok=True)
    staging = outdir / STAGING_DIRECTORY
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir()
    return staging


def promote_staged_figures(outdir, staging):
    """Archive the prior figures and expose only the new successful run."""
    outdir = Path(outdir)
    staging = Path(staging)
    last = outdir / LAST_DIRECTORY
    if last.exists():
        shutil.rmtree(last)
    last.mkdir()

    for path in list(outdir.iterdir()):
        if path in (last, staging):
            continue
        if path.is_file() and path.suffix.lower() in FIGURE_SUFFIXES:
            shutil.move(str(path), str(last / path.name))

    for path in list(staging.iterdir()):
        shutil.move(str(path), str(outdir / path.name))
    staging.rmdir()
    return last


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default=REPO_ROOT / "configs/global/defaults/default.json")
    p.add_argument(
        "--selection", default=REPO_ROOT / "legacy/configs/postprocessing/figure_selection.json"
    )
    p.add_argument("--results", default=REPO_ROOT / "results/generated")
    p.add_argument(
        "--mesh-results",
        default=None,
        help="Directory containing mesh_benchmark_profiles.csv (defaults to --results)",
    )
    p.add_argument("--out", default=REPO_ROOT / "results/selected_figures")
    a = p.parse_args()

    cfg = load_config(a.config)
    plot_cases = configured_plot_cases(cfg)
    selected = load_figure_selection(a.selection)
    selected = figures_for_cases(selected, plot_cases)
    r = Path(a.results)
    mesh_results = Path(a.mesh_results) if a.mesh_results else r
    o = Path(a.out)

    required_inputs = []
    if PROFILE_FIGURES & selected:
        required_inputs.append(r / "equilibrium_local_field_per_gap.csv")
    if CHARGE_FIGURES & selected:
        required_inputs.append(r / "equilibrium_glass_charge_density.csv")
    if CURRENT_FIGURES & selected:
        required_inputs.append(r / "equilibrium_glass_current_density.csv")
    if HISTORY_FIGURES & selected:
        required_inputs.append(r / "time_history.csv")
    equilibrium_figures = (
        PROFILE_FIGURES
        | CHARGE_FIGURES
        | CURRENT_FIGURES
        | SUMMARY_FIGURES
        | SNAPSHOT_FIGURES
    )
    if equilibrium_figures & selected:
        required_inputs.append(r / "time_snapshots_local_field_per_gap.csv")
    if SUMMARY_FIGURES & selected:
        required_inputs.append(r / "equilibrium_summary.csv")
    if MESH_FIGURES & selected:
        required_inputs.append(mesh_results / "mesh_benchmark_profiles.csv")
    missing_inputs = [path for path in required_inputs if not path.is_file()]
    if missing_inputs:
        missing_text = "\n  ".join(str(path) for path in missing_inputs)
        p.error(
            "missing simulation result file(s):\n  "
            + missing_text
            + "\nGenerate standard results with: python3 legacy/free_scripts/run_corners.py"
            + "\nGenerate mesh-validation results with: python3 legacy/free_scripts/benchmark_mesh.py"
        )

    if equilibrium_figures & selected:
        validate_snapshot_stationarity(
            r / "time_snapshots_local_field_per_gap.csv", cfg
        )

    from mrpc_analysis.general.legacy_plotting import (
        plot_combined_local_field_maps,
        plot_cosmic_stationarity,
        plot_efficiency_suite,
        plot_local_field_maps,
        plot_glass_charge_density,
        plot_glass_current_density,
        plot_mean_profiles,
        plot_mesh_validation,
        plot_multitime_profiles,
        plot_requested_vs_achieved,
        plot_time_history,
    )

    staging = prepare_staging_directory(o)

    bar = ProgressBar("Plot generation")
    completed = 0

    def figure_done(filename):
        nonlocal completed
        completed += 1
        bar.update(completed / len(selected), filename)

    if not selected:
        last = promote_staged_figures(o, staging)
        bar.finish("No figures selected")
        print(f"Saved 0 selected figure(s) to {o}; previous figures moved to {last}")
        return

    bar.update(0.0, "Starting")

    local_cases = {
        figure_id.removesuffix("_local_field")
        for figure_id in selected
        if figure_id.endswith("_local_field")
        and figure_id != "all_cases_local_field"
    } & plot_cases
    if local_cases:
        plot_local_field_maps(
            r / "equilibrium_local_field_per_gap.csv",
            staging,
            cfg,
            cases=local_cases,
            on_figure=figure_done,
        )
    if "all_cases_local_field" in selected:
        plot_combined_local_field_maps(
            r / "equilibrium_local_field_per_gap.csv",
            staging,
            cfg,
            on_figure=figure_done,
        )
    if CHARGE_FIGURES & selected:
        plot_glass_charge_density(
            r / "equilibrium_glass_charge_density.csv",
            staging,
            cfg,
            variants=selected & CHARGE_FIGURES,
            on_figure=figure_done,
        )
    if CURRENT_FIGURES & selected:
        plot_glass_current_density(
            r / "equilibrium_glass_current_density.csv",
            staging,
            cfg,
            variants=selected & CURRENT_FIGURES,
            on_figure=figure_done,
        )
    plot_mean_profiles(
        r / "equilibrium_local_field_per_gap.csv",
        staging,
        cfg,
        plot_mean="field_per_gap_vs_x_equilibrium_4x2" in selected,
        plot_reduced="mean_reduced_field_vs_x_equilibrium_4x2" in selected,
        on_figure=figure_done,
    )
    plot_efficiency_suite(
        r / "equilibrium_local_field_per_gap.csv",
        staging,
        cfg,
        plot_full="efficiency_vs_x_four_corners" in selected,
        plot_zoom="efficiency_vs_x_zoom_left_group" in selected,
        plot_highr="highR_high_mu_and_efficiency" in selected,
        on_figure=figure_done,
    )
    plot_time_history(
        r / "time_history.csv",
        staging,
        cfg,
        plot_field="field_statistics_vs_time" in selected,
        plot_current="mean_current_vs_time" in selected,
        on_figure=figure_done,
    )
    if "highrate_multitime_field_2x2" in selected:
        plot_multitime_profiles(
            r / "time_snapshots_local_field_per_gap.csv",
            staging,
            cfg,
            "highrate",
            on_figure=figure_done,
        )
    if "cosmic_multitime_field_2x2" in selected:
        plot_multitime_profiles(
            r / "time_snapshots_local_field_per_gap.csv",
            staging,
            cfg,
            "cosmic",
            on_figure=figure_done,
        )
    if "cosmic_stationarity_validation" in selected:
        plot_cosmic_stationarity(
            r / "time_snapshots_local_field_per_gap.csv",
            staging,
            cfg,
            on_figure=figure_done,
        )
    if "median_effective_field_vs_nominal" in selected:
        plot_requested_vs_achieved(
            r / "equilibrium_summary.csv",
            staging,
            cfg,
            on_figure=figure_done,
        )
    plot_mesh_validation(
        mesh_results / "mesh_benchmark_profiles.csv",
        staging,
        cfg,
        selected & MESH_FIGURES,
        on_figure=figure_done,
    )
    last = promote_staged_figures(o, staging)
    bar.finish("Figures saved")
    print(
        f"Saved {completed} figure(s) for {len(plot_cases)} configured case(s) to {o}; "
        f"previous figures moved to {last}"
    )


if __name__ == "__main__":
    main()
