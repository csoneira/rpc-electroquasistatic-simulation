from __future__ import annotations

from pathlib import Path
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings(
    "ignore",
    message="Unable to import Axes3D.*",
    category=UserWarning,
)
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Rectangle
from matplotlib.ticker import FormatStrFormatter, ScalarFormatter


def _case_labels():
    return {
        "lowR_cos": "Low-R + cosmic",
        "lowR_hi": "Low-R + 10 kHz/cm²",
        "highR_cos": "Float glass + cosmic",
        "highR_hi": "Float glass + 10 kHz/cm²",
    }


def _expected_equilibrium_time(cfg, case):
    simulation = cfg["simulation"]
    if case in simulation.get("case_end_times_s", {}):
        return float(simulation["case_end_times_s"][case])
    key = "cosmic_end_s" if case.endswith("cos") else "high_rate_end_s"
    return float(simulation[key])


def _validate_equilibrium_times(df, cfg):
    if "equilibrium_time_s" not in df:
        raise ValueError("Equilibrium data must include 'equilibrium_time_s'.")
    problems = []
    for case in _case_labels():
        expected = _expected_equilibrium_time(cfg, case)
        values = df.loc[df.case == case, "equilibrium_time_s"].unique()
        if len(values) != 1 or not np.isclose(values[0], expected):
            problems.append(f"{case}: found {values.tolist()}, expected {expected:g} s")
    if problems:
        raise ValueError(
            "Equilibrium results do not match the configured end times; rerun "
            "scripts/run_corners.py. " + "; ".join(problems)
        )


def plot_local_field_maps(profile_csv, outdir, cfg, cases=None, on_figure=None):
    df = pd.read_csv(profile_csv)
    _validate_equilibrium_times(df, cfg)
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"]); n_plates = n_gaps + 1
    gap_mm = float(g["gap_mm"]); glass_mm = float(g["glass_thickness_mm"])
    spacer_mm = float(g["spacer_width_mm"]); Lx = float(g["domain_mm"])
    E0 = float(cfg["electrical"]["voltage_per_gap_V"]) / (gap_mm * 1e-3) / 1e5
    plate_bottoms = np.array([p * (gap_mm + glass_mm) for p in range(n_plates)])
    gap_bottoms = plate_bottoms[:-1] + glass_mm
    center = Lx / 2
    stagger = {i+1:[center + float(v)] for i,v in enumerate(g["stagger_offsets_mm"])}
    aligned = {i+1:[center + float(g["aligned_offset_mm"])] for i in range(n_gaps)}
    labels = _case_labels()

    selected_cases = set(labels) if cases is None else set(cases)
    for case, label in labels.items():
        if case not in selected_cases:
            continue
        cdf = df[df.case == case]
        active = cdf.loc[~cdf.is_spacer, "E_kVcm"].to_numpy()
        data_min, data_max = float(active.min()), float(active.max())
        halfspan = max(abs(data_min-E0), abs(data_max-E0))
        vmin, vmax = E0-halfspan, E0+halfspan
        norm = TwoSlopeNorm(vmin=vmin, vcenter=E0, vmax=vmax)

        fig, axes = plt.subplots(1,2,figsize=(13,4.2),sharex=True,sharey=True)
        fig.subplots_adjust(left=0.06,right=0.79,bottom=0.15,top=0.84,wspace=0.16)
        pcm = None
        for ax, layout in zip(axes,("staggered","aligned")):
            sub = cdf[cdf.layout == layout]
            for gap_idx in range(1,n_gaps+1):
                d = sub[sub.gap == gap_idx].sort_values("x_mm")
                centers=d.x_mm.to_numpy(); widths=d.dx_mm.to_numpy(); vals=d.E_kVcm.to_numpy(); mask=d.is_spacer.to_numpy(bool)
                x_edges=np.r_[centers[0]-widths[0]/2, centers+widths/2]
                z0=gap_bottoms[gap_idx-1]; z1=z0+gap_mm
                Z=np.ma.array(vals[np.newaxis,:], mask=mask[np.newaxis,:])
                pcm=ax.pcolormesh(x_edges,[z0,z1],Z,shading="flat",cmap="seismic",norm=norm,zorder=1)
            for p in range(n_plates):
                ax.add_patch(Rectangle((0,plate_bottoms[p]),Lx,glass_mm,facecolor="0.82",edgecolor="0.45",linewidth=0.6,zorder=2))
            positions=stagger if layout=="staggered" else aligned
            for gap_idx in range(1,n_gaps+1):
                z0=gap_bottoms[gap_idx-1]
                for xc in positions[gap_idx]:
                    ax.add_patch(Rectangle((xc-spacer_mm/2,z0),spacer_mm,gap_mm,facecolor="0.30",edgecolor="0.15",linewidth=0.6,zorder=3))
            if cfg["plotting"]["equal_aspect"]:
                ax.set_aspect("equal", adjustable="box")
            else:
                ax.set_aspect("auto")
            ax.grid(True,alpha=0.18); ax.set_title(layout.capitalize()); ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
            ax.set_xlim(0,Lx); ax.set_ylim(0,plate_bottoms[-1]+glass_mm)

        ticks=np.linspace(vmin,vmax,7); ticks[3]=E0
        cax1=fig.add_axes([0.815,0.18,0.020,0.64]); cb1=fig.colorbar(pcm,cax=cax1,ticks=ticks); cb1.set_label("Local |E| [kV/cm]")
        cax2=fig.add_axes([0.900,0.18,0.020,0.64]); cb2=fig.colorbar(pcm,cax=cax2,ticks=ticks); cb2.set_label(r"$100(|E|/E_0-1)$")
        cb2.ax.set_yticklabels([f"{100*(t/E0-1):+.3g}%" for t in ticks])
        if cfg["plotting"].get("mark_actual_minmax", True):
            for cax in (cax1,cax2):
                cax.axhline(data_min,color="black",linestyle="--",linewidth=0.9)
                cax.axhline(data_max,color="black",linestyle="--",linewidth=0.9)
        fig.suptitle(label)
        filename = f"{case}_local_field_equilibrium_zoom_symmetric_marked.png"
        fig.savefig(outdir / filename,dpi=220,facecolor="white",bbox_inches="tight")
        plt.close(fig)
        if on_figure is not None:
            on_figure(filename)


def _geometry_values(cfg, layout):
    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    gap_mm = float(g["gap_mm"])
    glass_mm = float(g["glass_thickness_mm"])
    domain_mm = float(g["domain_mm"])
    center_mm = domain_mm / 2.0
    if layout == "staggered":
        centers = [center_mm + float(offset) for offset in g["stagger_offsets_mm"]]
    else:
        centers = [center_mm + float(g["aligned_offset_mm"])] * n_gaps
    plate_bottoms = np.array(
        [plate * (gap_mm + glass_mm) for plate in range(n_gaps + 1)]
    )
    return g, centers, plate_bottoms


def _draw_geometry(ax, cfg, layout, xlim=None, show_xlabel=True):
    g, centers, plate_bottoms = _geometry_values(cfg, layout)
    gap_mm = float(g["gap_mm"])
    glass_mm = float(g["glass_thickness_mm"])
    spacer_mm = float(g["spacer_width_mm"])
    domain_mm = float(g["domain_mm"])
    for bottom in plate_bottoms:
        ax.add_patch(
            Rectangle(
                (0, bottom),
                domain_mm,
                glass_mm,
                facecolor="0.82",
                edgecolor="0.45",
                linewidth=0.5,
            )
        )
    for gap_idx, center in enumerate(centers):
        bottom = plate_bottoms[gap_idx] + glass_mm
        ax.add_patch(
            Rectangle(
                (center - spacer_mm / 2, bottom),
                spacer_mm,
                gap_mm,
                facecolor="0.25",
                edgecolor="0.1",
                linewidth=0.5,
            )
        )
    ax.set_xlim(*(xlim or (0, domain_mm)))
    ax.set_ylim(0, plate_bottoms[-1] + glass_mm)
    ax.set_yticks([])
    ax.set_ylabel("stack", fontsize=7)
    ax.grid(True, axis="x", alpha=0.18)
    if show_xlabel:
        ax.set_xlabel("x [mm]")
    else:
        ax.tick_params(labelbottom=False)


def _save_figure(fig, outdir, filename, on_figure):
    fig.savefig(Path(outdir) / filename, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    if on_figure is not None:
        on_figure(filename)


def _profile_grid(
    df,
    outdir,
    cfg,
    column,
    ylabel,
    filename,
    reference=None,
    ylim=None,
    xlim=None,
    per_gap=False,
    share_y_across_rows=False,
    on_figure=None,
):
    labels = _case_labels()
    cases = list(labels)
    layouts = ("staggered", "aligned")
    fig = plt.figure(figsize=(15, 17))
    outer = fig.add_gridspec(4, 2, hspace=0.34, wspace=0.32)
    figure_shared_y_ax = None
    for row, case in enumerate(cases):
        row_shared_y_ax = None
        for col, layout in enumerate(layouts):
            inner = outer[row, col].subgridspec(2, 1, height_ratios=(3.5, 1), hspace=0.04)
            shared_y_ax = figure_shared_y_ax if share_y_across_rows else row_shared_y_ax
            ax = fig.add_subplot(inner[0], sharey=shared_y_ax)
            if figure_shared_y_ax is None:
                figure_shared_y_ax = ax
            if row_shared_y_ax is None:
                row_shared_y_ax = ax
            geometry_ax = fig.add_subplot(inner[1], sharex=ax)
            panel = df[(df.case == case) & (df.layout == layout)]
            if per_gap:
                plotted_values = []
                for gap_idx in sorted(panel.gap.unique()):
                    s = panel[panel.gap == gap_idx].sort_values("x_mm")
                    plotted_values.append(s[column].to_numpy())
                    ax.plot(
                        s.x_mm,
                        s[column],
                        linestyle="--",
                        alpha=0.8,
                        marker="o",
                        markersize=2.0,
                        markevery=max(1, len(s) // 80),
                        label=f"Gap {int(gap_idx)}",
                    )
                formatter_values = np.concatenate(plotted_values)
                ax.legend(fontsize=7, ncol=3, loc="best")
            else:
                s = panel[panel.gap == 1].sort_values("x_mm")
                formatter_values = s[column].to_numpy()
                ax.plot(
                    s.x_mm,
                    s[column],
                    linestyle="--",
                    alpha=0.75,
                    marker="o",
                    markersize=2.2,
                    markevery=max(1, len(s) // 80),
                )
            if reference is not None:
                ax.axhline(reference, linestyle=":", linewidth=1.2, color="0.25")
            ax.grid(True, alpha=0.28)
            ax.set_title(f"{labels[case]} — {layout.capitalize()}", fontsize=10)
            ax.set_ylabel(ylabel)
            ax.tick_params(labelbottom=False)
            if np.ptp(formatter_values) < 0.01:
                ax.yaxis.set_major_formatter(FormatStrFormatter("%.6f"))
            else:
                formatter = ScalarFormatter(useOffset=False)
                formatter.set_scientific(False)
                ax.yaxis.set_major_formatter(formatter)
            if ylim is not None:
                ax.set_ylim(*ylim)
            if xlim is not None:
                ax.set_xlim(*xlim)
            _draw_geometry(
                geometry_ax,
                cfg,
                layout,
                xlim=xlim,
                show_xlabel=row == len(cases) - 1,
            )
    _save_figure(fig, outdir, filename, on_figure)


def plot_mean_profiles(
    profile_csv,
    outdir,
    cfg,
    plot_mean=True,
    plot_reduced=True,
    on_figure=None,
):
    if not plot_mean and not plot_reduced:
        return
    df = pd.read_csv(profile_csv)
    _validate_equilibrium_times(df, cfg)
    Path(outdir).mkdir(parents=True, exist_ok=True)
    e0 = float(cfg["electrical"]["voltage_per_gap_V"]) / (
        float(cfg["geometry"]["gap_mm"]) * 1e-3
    ) / 1e5
    if plot_mean:
        _profile_grid(
            df,
            outdir,
            cfg,
            "E_kVcm",
            "Gap |E| [kV/cm]",
            "field_per_gap_vs_x_equilibrium_4x2.png",
            reference=e0,
            per_gap=True,
            share_y_across_rows=True,
            on_figure=on_figure,
        )
    if plot_reduced:
        _profile_grid(
            df,
            outdir,
            cfg,
            "mean_reduced_deviation_percent",
            r"$100(\langle|E|\rangle/E_0-1)$ [%]",
            "mean_reduced_field_vs_x_equilibrium_4x2.png",
            reference=0.0,
            on_figure=on_figure,
        )


def plot_efficiency_suite(
    profile_csv,
    outdir,
    cfg,
    plot_full=True,
    plot_zoom=True,
    plot_highr=True,
    on_figure=None,
):
    if not any((plot_full, plot_zoom, plot_highr)):
        return
    df = pd.read_csv(profile_csv)
    _validate_equilibrium_times(df, cfg)
    Path(outdir).mkdir(parents=True, exist_ok=True)
    if plot_full:
        _profile_grid(
            df,
            outdir,
            cfg,
            "efficiency",
            "Efficiency",
            "efficiency_vs_x_four_corners.png",
            ylim=(-0.02, 1.02),
            on_figure=on_figure,
        )
    if plot_zoom:
        center = float(cfg["geometry"]["domain_mm"]) / 2
        left = center + min(float(v) for v in cfg["geometry"]["stagger_offsets_mm"])
        _profile_grid(
            df,
            outdir,
            cfg,
            "efficiency",
            "Efficiency",
            "efficiency_vs_x_zoom_left_group.png",
            ylim=(-0.02, 1.02),
            xlim=(left - 6.0, left + 6.0),
            on_figure=on_figure,
        )
    if plot_highr:
        fig = plt.figure(figsize=(12, 8.5))
        outer = fig.add_gridspec(1, 2, wspace=0.18)
        shared_mu_ax = None
        shared_eff_ax = None
        for col, layout in enumerate(("staggered", "aligned")):
            inner = outer[col].subgridspec(3, 1, height_ratios=(3, 3, 1), hspace=0.08)
            mu_ax = fig.add_subplot(inner[0], sharey=shared_mu_ax)
            eff_ax = fig.add_subplot(inner[1], sharex=mu_ax, sharey=shared_eff_ax)
            if shared_mu_ax is None:
                shared_mu_ax = mu_ax
            if shared_eff_ax is None:
                shared_eff_ax = eff_ax
            geometry_ax = fig.add_subplot(inner[2], sharex=mu_ax)
            s = df[
                (df.case == "highR_hi")
                & (df.layout == layout)
                & (df.gap == 1)
            ].sort_values("x_mm")
            mu = -np.log(np.clip(1.0 - s.efficiency.to_numpy(), 1e-12, 1.0))
            mu_ax.plot(s.x_mm, mu, "o--", markersize=2.2, markevery=max(1, len(s) // 80))
            eff_ax.plot(
                s.x_mm,
                s.efficiency,
                "o--",
                markersize=2.2,
                markevery=max(1, len(s) // 80),
            )
            mu_ax.set_title(f"Float glass + 10 kHz/cm² — {layout.capitalize()}")
            mu_ax.set_ylabel(r"Detectable-cluster mean $\mu$")
            eff_ax.set_ylabel("Efficiency")
            eff_ax.set_ylim(-0.02, 1.02)
            for ax in (mu_ax, eff_ax):
                ax.grid(True, alpha=0.28)
                ax.tick_params(labelbottom=False)
            _draw_geometry(geometry_ax, cfg, layout)
        _save_figure(fig, outdir, "highR_high_mu_and_efficiency.png", on_figure)


def _plot_times(s):
    times = s.time_s.to_numpy(float)
    positive = times[times > 0]
    substitute = positive.min() / 2 if len(positive) else 1e-6
    return np.where(times == 0, substitute, times)


def plot_time_history(
    history_csv,
    outdir,
    plot_field=True,
    plot_current=True,
    on_figure=None,
):
    if not plot_field and not plot_current:
        return
    df = pd.read_csv(history_csv)
    Path(outdir).mkdir(parents=True, exist_ok=True)
    labels = _case_labels()
    layout_styles = {"staggered": ("C0", "o"), "aligned": ("C1", "s")}
    if plot_field:
        required = {"median_active_E_kVcm", "std_active_E_kVcm"}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(
                "time_history.csv predates field-statistics output; rerun "
                "scripts/run_corners.py (missing: " + ", ".join(sorted(missing)) + ")"
            )
        fig, axes = plt.subplots(
            2, 2, figsize=(12.5, 8.5), sharex=False, sharey=True
        )
        for ax, case in zip(axes.flat, labels):
            for layout, (color, marker) in layout_styles.items():
                s = df[(df.case == case) & (df.layout == layout)].sort_values("time_s")
                t = _plot_times(s)
                markevery = max(1, len(s) // 35)
                mean = s.mean_active_E_kVcm.to_numpy()
                median = s.median_active_E_kVcm.to_numpy()
                std = s.std_active_E_kVcm.to_numpy()
                ax.fill_between(t, mean - std, mean + std, color=color, alpha=0.16)
                ax.semilogx(
                    t,
                    mean,
                    "--",
                    color=color,
                    marker=marker,
                    markersize=3,
                    markevery=markevery,
                    label=f"{layout.capitalize()} mean",
                )
                ax.semilogx(
                    t,
                    median,
                    ":",
                    color=color,
                    linewidth=1.6,
                    label=f"{layout.capitalize()} median",
                )
            ax.grid(True, alpha=0.28)
            ax.set_title(labels[case])
            ax.set_xlabel("time [s]")
            ax.set_ylabel("Active |E| [kV/cm]")
            ax.legend(fontsize=7, ncol=2)
        fig.suptitle("Field evolution (bands: mean ± one spatial standard deviation)")
        fig.tight_layout()
        _save_figure(fig, outdir, "field_statistics_vs_time.png", on_figure)

    if plot_current:
        fig, axes = plt.subplots(
            2, 2, figsize=(12.5, 8.5), sharex=False, sharey=True
        )
        for ax, case in zip(axes.flat, labels):
            for layout, (color, marker) in layout_styles.items():
                s = df[(df.case == case) & (df.layout == layout)].sort_values("time_s")
                ax.semilogx(
                    _plot_times(s),
                    s.mean_abs_j_nAcm2,
                    "--",
                    color=color,
                    marker=marker,
                    markersize=3,
                    markevery=max(1, len(s) // 35),
                    label=layout.capitalize(),
                )
            ax.grid(True, alpha=0.28)
            ax.set_title(labels[case])
            ax.set_xlabel("time [s]")
            ax.set_ylabel("Mean |j| [nA/cm²/gap]")
            ax.legend(fontsize=8)
        fig.tight_layout()
        _save_figure(fig, outdir, "mean_current_vs_time.png", on_figure)


def plot_multitime_profiles(snapshot_csv, outdir, cfg, rate, on_figure=None):
    df = pd.read_csv(snapshot_csv)
    if rate == "highrate":
        cases = ("lowR_hi", "highR_hi")
        filename = "highrate_multitime_field_2x2.png"
    elif rate == "cosmic":
        cases = ("lowR_cos", "highR_cos")
        filename = "cosmic_multitime_field_2x2.png"
    else:
        raise ValueError("rate must be 'highrate' or 'cosmic'")
    fig = plt.figure(figsize=(13, 9))
    outer = fig.add_gridspec(2, 2, hspace=0.30, wspace=0.18)
    for row, case in enumerate(cases):
        shared_y_ax = None
        for col, layout in enumerate(("staggered", "aligned")):
            inner = outer[row, col].subgridspec(2, 1, height_ratios=(4, 1), hspace=0.05)
            ax = fig.add_subplot(inner[0], sharey=shared_y_ax)
            if shared_y_ax is None:
                shared_y_ax = ax
            geometry_ax = fig.add_subplot(inner[1], sharex=ax)
            sub = df[(df.case == case) & (df.layout == layout) & (df.gap == 1)]
            times = sorted(sub.time_s.unique())
            colors = plt.cm.viridis(np.linspace(0.05, 0.95, len(times)))
            for time_s, color in zip(times, colors):
                s = sub[sub.time_s == time_s].sort_values("x_mm")
                ax.plot(
                    s.x_mm,
                    s.mean_E_over_gaps_kVcm,
                    color=color,
                    marker="o",
                    markersize=2,
                    markevery=max(1, len(s) // 70),
                    linestyle="--",
                    alpha=0.8,
                    label=f"{time_s:g} s",
                )
            ax.grid(True, alpha=0.28)
            ax.set_title(f"{_case_labels()[case]} — {layout.capitalize()}")
            ax.set_ylabel("Mean |E| [kV/cm]")
            ax.tick_params(labelbottom=False)
            ax.legend(fontsize=6, ncol=2)
            _draw_geometry(geometry_ax, cfg, layout, show_xlabel=row == 1)
    _save_figure(fig, outdir, filename, on_figure)


def plot_cosmic_stationarity(snapshot_csv, outdir, on_figure=None):
    df = pd.read_csv(snapshot_csv)
    final_reference_time = df[df.case.isin(("lowR_cos", "highR_cos"))].time_s.max()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, case in zip(axes, ("lowR_cos", "highR_cos")):
        for layout, color in (("staggered", "C0"), ("aligned", "C1")):
            sub = df[(df.case == case) & (df.layout == layout)].copy()
            final_time = sub.time_s.max()
            final = sub[sub.time_s == final_time].sort_values(["gap", "x_mm"])
            final_values = final.E_kVcm.to_numpy()
            final_active = ~final.is_spacer.to_numpy(bool)
            times, maximum, rms = [], [], []
            for time_s, state in sub.groupby("time_s"):
                state = state.sort_values(["gap", "x_mm"])
                delta = state.E_kVcm.to_numpy()[final_active] - final_values[final_active]
                times.append(time_s)
                maximum.append(np.max(np.abs(delta)))
                rms.append(np.sqrt(np.mean(delta**2)))
            positive = np.asarray(times)[np.asarray(times) > 0]
            zero_value = positive.min() / 2 if len(positive) else 1e-6
            plot_t = np.where(np.asarray(times) == 0, zero_value, times)
            ax.semilogx(plot_t, maximum, "o--", color=color, label=f"{layout} max")
            ax.semilogx(plot_t, rms, "s:", color=color, label=f"{layout} RMS")
        ax.grid(True, alpha=0.28)
        ax.set_title(_case_labels()[case])
        ax.set_xlabel("time [s]")
        ax.legend(fontsize=7)
    axes[0].set_ylabel(
        f"Difference from {final_reference_time:g} s field [kV/cm]"
    )
    fig.tight_layout()
    _save_figure(fig, outdir, "cosmic_stationarity_validation.png", on_figure)


def plot_requested_vs_achieved(summary_csv, outdir, cfg, on_figure=None):
    df = pd.read_csv(summary_csv)
    _validate_equilibrium_times(df, cfg)
    e0 = float(cfg["electrical"]["voltage_per_gap_V"]) / (
        float(cfg["geometry"]["gap_mm"]) * 1e-3
    ) / 1e5
    fig, ax = plt.subplots(figsize=(7.5, 6.0))
    markers = {"staggered": "o", "aligned": "s"}
    colors = dict(zip(_case_labels(), ("C0", "C1", "C2", "C3")))
    for _, row in df.iterrows():
        ax.scatter(
            e0,
            row.median_meanE_kVcm,
            color=colors[row.case],
            marker=markers[row.layout],
            s=65,
            label=f"{_case_labels()[row.case]} — {row.layout}",
        )
    values = np.r_[df.median_meanE_kVcm.to_numpy(), e0]
    span = max(2.0, np.ptp(values) * 0.15)
    low, high = values.min() - span, values.max() + span
    ax.plot([low, high], [low, high], "k:", label="Achieved = requested")
    ax.set_xlim(e0 - span, e0 + span)
    ax.set_ylim(low, high)
    ax.grid(True, alpha=0.28)
    ax.set_xlabel("Requested nominal field [kV/cm]")
    ax.set_ylabel("Achieved median mean field [kV/cm]")
    handles, labels = ax.get_legend_handles_labels()
    unique = dict(zip(labels, handles))
    ax.legend(unique.values(), unique.keys(), fontsize=7, loc="best")
    fig.tight_layout()
    _save_figure(fig, outdir, "median_effective_field_vs_nominal.png", on_figure)


def plot_mesh_validation(mesh_profile_csv, outdir, cfg, selected, on_figure=None):
    if not selected:
        return
    df = pd.read_csv(mesh_profile_csv)
    layout_data = {}
    for layout in ("staggered", "aligned"):
        uniform = df[(df.mesh == "uniform") & (df.layout == layout)].sort_values("x_mm")
        nonuniform = df[(df.mesh == "nonuniform") & (df.layout == layout)].sort_values("x_mm")
        relative = 100 * (
            nonuniform.mean_E_kVcm.to_numpy()
            / np.interp(
                nonuniform.x_mm,
                uniform.x_mm,
                uniform.mean_E_kVcm,
            )
            - 1
        )
        layout_data[layout] = (uniform, nonuniform, relative)

    def limits(values, fraction=0.05):
        values = np.concatenate([np.asarray(value) for value in values])
        span = np.ptp(values)
        margin = fraction * span if span else max(abs(values[0]) * fraction, 1e-9)
        return float(values.min() - margin), float(values.max() + margin)

    resolution_ylim = limits(
        [part.dx_mm for data in layout_data.values() for part in data[:2]]
    )
    field_ylim = limits(
        [part.mean_E_kVcm for data in layout_data.values() for part in data[:2]]
    )
    relative_ylim = limits([data[2] for data in layout_data.values()])

    for layout in ("staggered", "aligned"):
        uniform, nonuniform, relative = layout_data[layout]
        definitions = (
            (
                f"mesh_resolution_{layout}",
                "Lateral cell width [mm]",
                resolution_ylim,
                lambda ax: (
                    ax.step(uniform.x_mm, uniform.dx_mm, where="mid", label="Uniform"),
                    ax.step(nonuniform.x_mm, nonuniform.dx_mm, where="mid", label="Nonuniform"),
                ),
            ),
            (
                f"mean_field_compare_{layout}",
                "Mean |E| [kV/cm]",
                field_ylim,
                lambda ax: (
                    ax.plot(uniform.x_mm, uniform.mean_E_kVcm, label="Uniform 0.1 mm"),
                    ax.plot(nonuniform.x_mm, nonuniform.mean_E_kVcm, "o--", markersize=2.2, label="Nonuniform"),
                ),
            ),
            (
                f"relative_deviation_{layout}",
                "Nonuniform − uniform [%]",
                relative_ylim,
                lambda ax: ax.plot(
                    nonuniform.x_mm,
                    relative,
                    "o--",
                    markersize=2.2,
                ),
            ),
        )
        for figure_id, ylabel, ylim, draw in definitions:
            if figure_id not in selected:
                continue
            fig = plt.figure(figsize=(10.5, 5.8))
            grid = fig.add_gridspec(2, 1, height_ratios=(4, 1), hspace=0.05)
            ax = fig.add_subplot(grid[0])
            geometry_ax = fig.add_subplot(grid[1], sharex=ax)
            draw(ax)
            ax.set_ylim(*ylim)
            ax.grid(True, alpha=0.28)
            ax.set_title(f"Float glass + 10 kHz/cm² — {layout.capitalize()}")
            ax.set_ylabel(ylabel)
            ax.tick_params(labelbottom=False)
            if figure_id.startswith(("mesh_resolution", "mean_field_compare")):
                ax.legend(fontsize=8)
            if figure_id.startswith("relative_deviation"):
                ax.axhline(0, color="0.25", linestyle=":")
            _draw_geometry(geometry_ax, cfg, layout)
            _save_figure(fig, outdir, figure_id + ".png", on_figure)
