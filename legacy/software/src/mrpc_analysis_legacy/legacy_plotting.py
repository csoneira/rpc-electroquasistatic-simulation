from __future__ import annotations

"""Plotting helpers for the retained reduced-order 1D reference workflow.

This module intentionally lives in :mod:`mrpc_analysis`: it consumes persisted
reference-model outputs and creates figures, but it does not advance simulation
physics.
"""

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
from matplotlib.colors import LogNorm, SymLogNorm, TwoSlopeNorm
from matplotlib.patches import Rectangle
from matplotlib.ticker import FormatStrFormatter, ScalarFormatter


def _case_labels():
    return {
        "lowR_cos": "Low-R + cosmic",
        "lowR_hi": "Low-R + 10 kHz/cm²",
        "highR_cos": "Float glass + cosmic",
        "highR_hi": "Float glass + 10 kHz/cm²",
    }


def _selected_case_labels(cfg):
    labels = _case_labels()
    selected = cfg["plotting"].get("cases", list(labels))
    if not isinstance(selected, list) or not selected:
        raise ValueError("plotting.cases must be a non-empty JSON list.")
    unknown = [case for case in selected if case not in labels]
    duplicates = [case for case in selected if selected.count(case) > 1]
    if unknown or duplicates:
        details = []
        if unknown:
            details.append(f"unknown: {sorted(set(unknown))}")
        if duplicates:
            details.append(f"duplicated: {sorted(set(duplicates))}")
        raise ValueError("Invalid plotting.cases (" + "; ".join(details) + ").")
    return {case: labels[case] for case in selected}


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
            "legacy/free_scripts/run_corners.py. " + "; ".join(problems)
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


def plot_combined_local_field_maps(profile_csv, outdir, cfg, on_figure=None):
    """Plot every operating case and layout with one shared field scale."""
    df = pd.read_csv(profile_csv)
    _validate_equilibrium_times(df, cfg)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    n_plates = n_gaps + 1
    gap_mm = float(g["gap_mm"])
    glass_mm = float(g["glass_thickness_mm"])
    spacer_mm = float(g["spacer_width_mm"])
    domain_mm = float(g["domain_mm"])
    e0 = float(cfg["electrical"]["voltage_per_gap_V"]) / (gap_mm * 1e-3) / 1e5
    plate_bottoms = np.array(
        [plate * (gap_mm + glass_mm) for plate in range(n_plates)]
    )
    gap_bottoms = plate_bottoms[:-1] + glass_mm
    center_mm = domain_mm / 2.0
    spacer_centers = {
        "staggered": [
            center_mm + float(offset) for offset in g["stagger_offsets_mm"]
        ],
        "aligned": [center_mm + float(g["aligned_offset_mm"])] * n_gaps,
    }

    active = df.loc[~df.is_spacer, "E_kVcm"].to_numpy()
    data_min, data_max = float(active.min()), float(active.max())
    halfspan = max(abs(data_min - e0), abs(data_max - e0))
    vmin, vmax = e0 - halfspan, e0 + halfspan
    norm = TwoSlopeNorm(vmin=vmin, vcenter=e0, vmax=vmax)
    cmap = cfg["plotting"].get("colormap", "seismic")

    labels = _selected_case_labels(cfg)
    layouts = ("staggered", "aligned")
    fig, axes = plt.subplots(
        len(labels),
        len(layouts),
        figsize=(15, 3.5 * len(labels)),
        sharex=True,
        sharey=True,
        squeeze=False,
    )
    fig.subplots_adjust(
        left=0.12, right=0.84, bottom=0.07, top=0.93, hspace=0.22, wspace=0.10
    )
    pcm = None
    for row, (case, label) in enumerate(labels.items()):
        for col, layout in enumerate(layouts):
            ax = axes[row, col]
            panel = df[(df.case == case) & (df.layout == layout)]
            for gap_idx in range(1, n_gaps + 1):
                gap_data = panel[panel.gap == gap_idx].sort_values("x_mm")
                centers = gap_data.x_mm.to_numpy()
                widths = gap_data.dx_mm.to_numpy()
                values = gap_data.E_kVcm.to_numpy()
                mask = gap_data.is_spacer.to_numpy(bool)
                x_edges = np.r_[centers[0] - widths[0] / 2, centers + widths / 2]
                z0 = gap_bottoms[gap_idx - 1]
                pcm = ax.pcolormesh(
                    x_edges,
                    [z0, z0 + gap_mm],
                    np.ma.array(values[np.newaxis, :], mask=mask[np.newaxis, :]),
                    shading="flat",
                    cmap=cmap,
                    norm=norm,
                    zorder=1,
                )
            for bottom in plate_bottoms:
                ax.add_patch(
                    Rectangle(
                        (0, bottom),
                        domain_mm,
                        glass_mm,
                        facecolor="0.82",
                        edgecolor="0.45",
                        linewidth=0.6,
                        zorder=2,
                    )
                )
            for gap_idx, spacer_center in enumerate(spacer_centers[layout]):
                ax.add_patch(
                    Rectangle(
                        (spacer_center - spacer_mm / 2, gap_bottoms[gap_idx]),
                        spacer_mm,
                        gap_mm,
                        facecolor="0.30",
                        edgecolor="0.15",
                        linewidth=0.6,
                        zorder=3,
                    )
                )
            ax.set_aspect(
                "equal" if cfg["plotting"].get("equal_aspect", False) else "auto",
                adjustable="box",
            )
            ax.grid(True, alpha=0.18)
            ax.set_xlim(0, domain_mm)
            ax.set_ylim(0, plate_bottoms[-1] + glass_mm)
            if row == 0:
                ax.set_title(layout.capitalize())
            if col == 0:
                ax.set_ylabel(f"{label}\nz [mm]")
            if row == len(labels) - 1:
                ax.set_xlabel("x [mm]")

    ticks = np.linspace(vmin, vmax, 7)
    ticks[3] = e0
    color_ax = fig.add_axes([0.875, 0.15, 0.022, 0.70])
    colorbar = fig.colorbar(pcm, cax=color_ax, ticks=ticks)
    colorbar.set_label("Local |E| [kV/cm]")
    relative_ax = color_ax.twinx()
    relative_ax.set_ylim(color_ax.get_ylim())
    relative_ax.set_yticks(ticks)
    relative_ax.set_yticklabels([f"{100 * (tick / e0 - 1):+.3g}%" for tick in ticks])
    relative_ax.set_ylabel(r"$100(|E|/E_0-1)$")
    if cfg["plotting"].get("mark_actual_minmax", True):
        color_ax.axhline(data_min, color="black", linestyle="--", linewidth=0.9)
        color_ax.axhline(data_max, color="black", linestyle="--", linewidth=0.9)

    fig.suptitle("Equilibrium local field — shared scale across all cases")
    filename = "all_cases_local_field_equilibrium_zoom_symmetric_marked.png"
    fig.savefig(outdir / filename, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    if on_figure is not None:
        on_figure(filename)


def plot_glass_charge_density(
    charge_csv, outdir, cfg, variants=None, on_figure=None
):
    """Map equilibrium RC-node charge as thin strips on the glass faces."""
    df = pd.read_csv(charge_csv)
    _validate_equilibrium_times(df, cfg)
    labels = _selected_case_labels(cfg)
    df = df[df.case.isin(labels)]
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    n_plates = n_gaps + 1
    gap_mm = float(g["gap_mm"])
    glass_mm = float(g["glass_thickness_mm"])
    spacer_mm = float(g["spacer_width_mm"])
    domain_mm = float(g["domain_mm"])
    plate_bottoms = np.array(
        [plate * (gap_mm + glass_mm) for plate in range(n_plates)]
    )
    gap_bottoms = plate_bottoms[:-1] + glass_mm
    center_mm = domain_mm / 2.0
    spacer_centers = {
        "staggered": [
            center_mm + float(offset) for offset in g["stagger_offsets_mm"]
        ],
        "aligned": [center_mm + float(g["aligned_offset_mm"])] * n_gaps,
    }

    values = df.surface_charge_density_nC_cm2.to_numpy(float)
    halfspan = max(float(np.max(np.abs(values))), np.finfo(float).eps)
    cmap = cfg["plotting"].get("colormap", "seismic")
    layouts = ("staggered", "aligned")
    surface_band_mm = min(
        float(cfg["plotting"].get("charge_surface_band_mm", 0.02)),
        glass_mm / 3,
    )
    zoom_margin_mm = float(cfg["plotting"].get("charge_zoom_margin_mm", 3.0))
    linthresh = float(
        cfg["plotting"].get(
            "charge_symlog_linthresh_nC_cm2", max(halfspan * 1e-3, 1e-9)
        )
    )
    requested = set(variants or {"glass_charge_density_equilibrium"})
    specifications = (
        (
            "glass_charge_density_equilibrium",
            "glass_charge_density_equilibrium.png",
            TwoSlopeNorm(vmin=-halfspan, vcenter=0.0, vmax=halfspan),
            False,
            "linear",
        ),
        (
            "glass_charge_density_equilibrium_zoom",
            "glass_charge_density_equilibrium_zoom.png",
            TwoSlopeNorm(vmin=-halfspan, vcenter=0.0, vmax=halfspan),
            True,
            "linear, spacer-focused zoom",
        ),
        (
            "glass_charge_density_equilibrium_symlog",
            "glass_charge_density_equilibrium_symlog.png",
            SymLogNorm(
                linthresh=linthresh,
                linscale=1.0,
                vmin=-halfspan,
                vmax=halfspan,
                base=10,
            ),
            False,
            f"symmetric log, linear below ±{linthresh:.3g} nC/cm²",
        ),
    )

    for figure_id, filename, norm, zoomed, scale_label in specifications:
        if figure_id not in requested:
            continue
        fig, axes = plt.subplots(
            len(labels),
            2,
            figsize=(15, 3.5 * len(labels)),
            sharex="col",
            sharey=True,
            squeeze=False,
        )
        fig.subplots_adjust(
            left=0.12,
            right=0.86,
            bottom=0.09,
            top=0.91,
            hspace=0.25,
            wspace=0.10,
        )
        pcm = None
        for row, (case, label) in enumerate(labels.items()):
            for col, layout in enumerate(layouts):
                ax = axes[row, col]
                panel = df[(df.case == case) & (df.layout == layout)]
                for plate in range(1, n_plates + 1):
                    plate_bottom = plate_bottoms[plate - 1]
                    ax.add_patch(
                        Rectangle(
                            (0, plate_bottom),
                            domain_mm,
                            glass_mm,
                            facecolor="0.82",
                            edgecolor="0.30",
                            linewidth=0.6,
                            zorder=1,
                        )
                    )
                    for face, z_edges in (
                        (
                            "lower",
                            [plate_bottom, plate_bottom + surface_band_mm],
                        ),
                        (
                            "upper",
                            [
                                plate_bottom + glass_mm - surface_band_mm,
                                plate_bottom + glass_mm,
                            ],
                        ),
                    ):
                        surface = panel[
                            (panel.plate == plate) & (panel.face == face)
                        ].sort_values("x_mm")
                        centers = surface.x_mm.to_numpy()
                        widths = surface.dx_mm.to_numpy()
                        x_edges = np.r_[
                            centers[0] - widths[0] / 2,
                            centers + widths / 2,
                        ]
                        pcm = ax.pcolormesh(
                            x_edges,
                            z_edges,
                            surface.surface_charge_density_nC_cm2.to_numpy()[
                                np.newaxis, :
                            ],
                            shading="flat",
                            cmap=cmap,
                            norm=norm,
                            zorder=2,
                        )
                for gap_idx, spacer_center in enumerate(spacer_centers[layout]):
                    ax.add_patch(
                        Rectangle(
                            (spacer_center - spacer_mm / 2, gap_bottoms[gap_idx]),
                            spacer_mm,
                            gap_mm,
                            facecolor="0.30",
                            edgecolor="0.15",
                            linewidth=0.6,
                            zorder=3,
                        )
                    )
                ax.set_aspect(
                    "equal"
                    if cfg["plotting"].get("equal_aspect", False)
                    else "auto",
                    adjustable="box",
                )
                ax.grid(True, alpha=0.18)
                if zoomed:
                    centers = spacer_centers[layout]
                    ax.set_xlim(
                        min(centers) - spacer_mm / 2 - zoom_margin_mm,
                        max(centers) + spacer_mm / 2 + zoom_margin_mm,
                    )
                else:
                    ax.set_xlim(0, domain_mm)
                ax.set_ylim(0, plate_bottoms[-1] + glass_mm)
                if row == 0:
                    ax.set_title(layout.capitalize())
                if col == 0:
                    ax.set_ylabel(f"{label}\nz [mm]")
                if row == len(labels) - 1:
                    ax.set_xlabel("x [mm]")

        color_ax = fig.add_axes([0.89, 0.16, 0.022, 0.68])
        colorbar = fig.colorbar(pcm, cax=color_ax)
        colorbar.set_label(r"RC-node surface charge density [nC/cm$^2$]")
        fig.suptitle(
            "Equilibrium charge on glass-face nodes "
            f"— {scale_label}; colored bands are schematic surfaces"
        )
        fig.savefig(
            outdir / filename, dpi=220, facecolor="white", bbox_inches="tight"
        )
        plt.close(fig)
        if on_figure is not None:
            on_figure(filename)


def plot_glass_current_density(
    current_csv, outdir, cfg, variants=None, on_figure=None
):
    """Plot reduced-order conductive-current vectors inside the glass plates."""
    df = pd.read_csv(current_csv)
    _validate_equilibrium_times(df, cfg)
    labels = _selected_case_labels(cfg)
    df = df[df.case.isin(labels)]
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    n_plates = n_gaps + 1
    gap_mm = float(g["gap_mm"])
    glass_mm = float(g["glass_thickness_mm"])
    spacer_mm = float(g["spacer_width_mm"])
    domain_mm = float(g["domain_mm"])
    plate_bottoms = np.array(
        [plate * (gap_mm + glass_mm) for plate in range(n_plates)]
    )
    gap_bottoms = plate_bottoms[:-1] + glass_mm
    center_mm = domain_mm / 2.0
    spacer_centers = {
        "staggered": [
            center_mm + float(offset) for offset in g["stagger_offsets_mm"]
        ],
        "aligned": [center_mm + float(g["aligned_offset_mm"])] * n_gaps,
    }
    layouts = ("staggered", "aligned")
    z_samples = max(3, int(cfg["plotting"].get("current_map_z_samples", 7)))
    arrow_columns = max(4, int(cfg["plotting"].get("current_quiver_columns", 24)))
    zoom_margin_mm = float(
        cfg["plotting"].get(
            "current_zoom_margin_mm",
            cfg["plotting"].get("charge_zoom_margin_mm", 3.0),
        )
    )

    magnitudes = []
    for _, row in df.iterrows():
        for jx in (row.Jx_lower_A_m2, row.Jx_upper_A_m2):
            magnitudes.append(np.hypot(jx, row.Jz_A_m2))
    magnitudes = np.asarray(magnitudes)
    positive = magnitudes[magnitudes > 0]
    if not len(positive):
        raise ValueError("Glass-current result contains no non-zero current density.")
    vmin = max(float(np.min(positive)), float(np.max(positive)) * 1e-12)
    vmax = float(np.max(positive))
    if np.isclose(vmin, vmax):
        vmin = vmax / 10.0
    norm = LogNorm(vmin=vmin, vmax=vmax)
    requested = set(variants or {"glass_current_density_equilibrium"})
    specifications = (
        (
            "glass_current_density_equilibrium",
            "glass_current_density_equilibrium.png",
            False,
        ),
        (
            "glass_current_density_equilibrium_zoom",
            "glass_current_density_equilibrium_zoom.png",
            True,
        ),
    )

    for figure_id, filename, zoomed in specifications:
        if figure_id not in requested:
            continue
        fig, axes = plt.subplots(
            len(labels),
            2,
            figsize=(15, 3.5 * len(labels)),
            sharex="col",
            sharey=True,
            squeeze=False,
        )
        fig.subplots_adjust(
            left=0.12,
            right=0.86,
            bottom=0.09,
            top=0.90,
            hspace=0.25,
            wspace=0.10,
        )
        pcm = None
        for row_idx, (case, label) in enumerate(labels.items()):
            for col, layout in enumerate(layouts):
                ax = axes[row_idx, col]
                panel = df[(df.case == case) & (df.layout == layout)]
                x_limits = (0.0, domain_mm)
                if zoomed:
                    centers = spacer_centers[layout]
                    x_limits = (
                        min(centers) - spacer_mm / 2 - zoom_margin_mm,
                        max(centers) + spacer_mm / 2 + zoom_margin_mm,
                    )
                for plate in range(1, n_plates + 1):
                    plate_data = panel[panel.plate == plate].sort_values("x_mm")
                    x = plate_data.x_mm.to_numpy(float)
                    widths = plate_data.dx_mm.to_numpy(float)
                    x_edges = np.r_[x[0] - widths[0] / 2, x + widths / 2]
                    jx_lower = plate_data.Jx_lower_A_m2.to_numpy(float)
                    jx_upper = plate_data.Jx_upper_A_m2.to_numpy(float)
                    jz = plate_data.Jz_A_m2.to_numpy(float)
                    fractions = np.linspace(0.0, 1.0, z_samples)
                    z_edges = plate_bottoms[plate - 1] + np.linspace(
                        0.0, glass_mm, z_samples + 1
                    )
                    jx_grid = np.array(
                        [(1.0 - f) * jx_lower + f * jx_upper for f in fractions]
                    )
                    jz_grid = np.broadcast_to(jz, jx_grid.shape)
                    magnitude = np.hypot(jx_grid, jz_grid)
                    pcm = ax.pcolormesh(
                        x_edges,
                        z_edges,
                        np.maximum(magnitude, vmin),
                        shading="flat",
                        cmap="viridis",
                        norm=norm,
                        zorder=1,
                    )

                    visible = np.flatnonzero(
                        (x >= x_limits[0]) & (x <= x_limits[1])
                    )
                    if len(visible):
                        stride = max(1, int(np.ceil(len(visible) / arrow_columns)))
                        sample = visible[::stride]
                        for fraction in (0.2, 0.5, 0.8):
                            jx_arrow = (
                                (1.0 - fraction) * jx_lower[sample]
                                + fraction * jx_upper[sample]
                            )
                            jz_arrow = jz[sample]
                            arrow_mag = np.hypot(jx_arrow, jz_arrow)
                            nonzero = arrow_mag > 0
                            if np.any(nonzero):
                                ax.quiver(
                                    x[sample][nonzero],
                                    np.full(np.count_nonzero(nonzero), plate_bottoms[plate - 1] + fraction * glass_mm),
                                    jx_arrow[nonzero] / arrow_mag[nonzero],
                                    jz_arrow[nonzero] / arrow_mag[nonzero],
                                    angles="uv",
                                    scale_units="inches",
                                    scale=5.5,
                                    width=0.0022,
                                    color="white",
                                    edgecolor="black",
                                    linewidth=0.25,
                                    pivot="middle",
                                    zorder=3,
                                )
                for gap_idx, spacer_center in enumerate(spacer_centers[layout]):
                    ax.add_patch(
                        Rectangle(
                            (spacer_center - spacer_mm / 2, gap_bottoms[gap_idx]),
                            spacer_mm,
                            gap_mm,
                            facecolor="0.38",
                            edgecolor="0.12",
                            linewidth=0.7,
                            zorder=4,
                        )
                    )
                ax.set_xlim(*x_limits)
                ax.set_ylim(0, plate_bottoms[-1] + glass_mm)
                ax.set_aspect("auto")
                ax.grid(True, alpha=0.18)
                if row_idx == 0:
                    ax.set_title(layout.capitalize())
                if col == 0:
                    ax.set_ylabel(f"{label}\nz [mm]")
                if row_idx == len(labels) - 1:
                    ax.set_xlabel("x [mm]")

        color_ax = fig.add_axes([0.89, 0.16, 0.022, 0.68])
        colorbar = fig.colorbar(pcm, cax=color_ax)
        colorbar.set_label(r"Conductive current-density magnitude $|\mathbf{J}|$ [A/m$^2$]")
        suffix = "spacer-focused zoom" if zoomed else "full domain"
        fig.suptitle(
            "Equilibrium conductive current in glass — "
            f"{suffix}; arrows show reduced-order $J_x$/$J_z$ direction"
        )
        fig.savefig(outdir / filename, dpi=220, facecolor="white", bbox_inches="tight")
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


def _mean_field_curve_values(x_mm, values, cfg, layout):
    """Mask spacer footprints when gas-only mean-field display is enabled."""
    plotted = np.asarray(values, dtype=float).copy()
    if not cfg["plotting"].get("gas_only_field_curves", False):
        return plotted
    g, centers, _ = _geometry_values(cfg, layout)
    spacer_halfwidth = float(g["spacer_width_mm"]) / 2.0
    x_mm = np.asarray(x_mm, dtype=float)
    in_any_spacer = np.zeros(len(x_mm), dtype=bool)
    for center in centers:
        in_any_spacer |= np.abs(x_mm - center) <= spacer_halfwidth
    plotted[in_any_spacer] = np.nan
    return plotted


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
    gas_only_field=False,
    on_figure=None,
):
    labels = _selected_case_labels(cfg)
    cases = list(labels)
    layouts = ("staggered", "aligned")
    fig = plt.figure(figsize=(15, 4.25 * len(cases)))
    outer = fig.add_gridspec(len(cases), 2, hspace=0.34, wspace=0.32)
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
                    values = s[column].to_numpy(dtype=float)
                    if gas_only_field:
                        values = values.copy()
                        values[s.is_spacer.to_numpy(bool)] = np.nan
                    plotted_values.append(values[np.isfinite(values)])
                    ax.plot(
                        s.x_mm,
                        values,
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
                plotted_values = s[column].to_numpy()
                if gas_only_field:
                    plotted_values = _mean_field_curve_values(
                        s.x_mm, plotted_values, cfg, layout
                    )
                formatter_values = plotted_values[np.isfinite(plotted_values)]
                ax.plot(
                    s.x_mm,
                    plotted_values,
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
            gas_only_field=True,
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
            gas_only_field=True,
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
    selected_cases = set(_selected_case_labels(cfg))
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
    if plot_highr and "highR_hi" in selected_cases:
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
    cfg,
    plot_field=True,
    plot_current=True,
    on_figure=None,
):
    if not plot_field and not plot_current:
        return
    df = pd.read_csv(history_csv)
    Path(outdir).mkdir(parents=True, exist_ok=True)
    labels = _selected_case_labels(cfg)
    layout_styles = {"staggered": ("C0", "o"), "aligned": ("C1", "s")}
    ncols = min(2, len(labels))
    nrows = int(np.ceil(len(labels) / ncols))
    if plot_field:
        required = {"median_active_E_kVcm", "std_active_E_kVcm"}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(
                "time_history.csv predates field-statistics output; rerun "
                "legacy/free_scripts/run_corners.py (missing: " + ", ".join(sorted(missing)) + ")"
            )
        fig, axes = plt.subplots(
            nrows,
            ncols,
            figsize=(6.25 * ncols, 4.25 * nrows),
            sharex=False,
            sharey=True,
            squeeze=False,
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
        for ax in axes.flat[len(labels):]:
            ax.set_visible(False)
        fig.suptitle("Field evolution (bands: mean ± one spatial standard deviation)")
        fig.tight_layout()
        _save_figure(fig, outdir, "field_statistics_vs_time.png", on_figure)

    if plot_current:
        fig, axes = plt.subplots(
            nrows,
            ncols,
            figsize=(6.25 * ncols, 4.25 * nrows),
            sharex=False,
            sharey=True,
            squeeze=False,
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
        for ax in axes.flat[len(labels):]:
            ax.set_visible(False)
        fig.tight_layout()
        _save_figure(fig, outdir, "mean_current_vs_time.png", on_figure)


def plot_multitime_profiles(snapshot_csv, outdir, cfg, rate, on_figure=None):
    df = pd.read_csv(snapshot_csv)
    selected_cases = set(_selected_case_labels(cfg))
    if rate == "highrate":
        cases = tuple(
            case for case in ("lowR_hi", "highR_hi") if case in selected_cases
        )
        filename = "highrate_multitime_field_2x2.png"
    elif rate == "cosmic":
        cases = tuple(
            case for case in ("lowR_cos", "highR_cos") if case in selected_cases
        )
        filename = "cosmic_multitime_field_2x2.png"
    else:
        raise ValueError("rate must be 'highrate' or 'cosmic'")
    if not cases:
        return
    fig = plt.figure(figsize=(13, 4.5 * len(cases)))
    outer = fig.add_gridspec(len(cases), 2, hspace=0.30, wspace=0.18)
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
                mean_field = _mean_field_curve_values(
                    s.x_mm,
                    s.mean_E_over_gaps_kVcm,
                    cfg,
                    layout,
                )
                ax.plot(
                    s.x_mm,
                    mean_field,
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
            _draw_geometry(
                geometry_ax, cfg, layout, show_xlabel=row == len(cases) - 1
            )
    _save_figure(fig, outdir, filename, on_figure)


def plot_cosmic_stationarity(snapshot_csv, outdir, cfg, on_figure=None):
    df = pd.read_csv(snapshot_csv)
    selected_cases = set(_selected_case_labels(cfg))
    cases = tuple(
        case for case in ("lowR_cos", "highR_cos") if case in selected_cases
    )
    if not cases:
        return
    fig, axes = plt.subplots(
        1, len(cases), figsize=(6 * len(cases), 4.8), sharey=True, squeeze=False
    )
    for ax, case in zip(axes.flat, cases):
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
    axes.flat[0].set_ylabel("Difference from each case's final field [kV/cm]")
    fig.tight_layout()
    _save_figure(fig, outdir, "cosmic_stationarity_validation.png", on_figure)


def plot_requested_vs_achieved(summary_csv, outdir, cfg, on_figure=None):
    df = pd.read_csv(summary_csv)
    _validate_equilibrium_times(df, cfg)
    df = df[df.case.isin(_selected_case_labels(cfg))]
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
        layout_data[layout] = (
            uniform,
            nonuniform,
            relative,
            _mean_field_curve_values(
                uniform.x_mm, uniform.mean_E_kVcm, cfg, layout
            ),
            _mean_field_curve_values(
                nonuniform.x_mm, nonuniform.mean_E_kVcm, cfg, layout
            ),
            _mean_field_curve_values(nonuniform.x_mm, relative, cfg, layout),
        )

    uniform_dx_mm = float(
        df.loc[df.mesh == "uniform", "dx_mm"].median()
    )

    def limits(values, fraction=0.05):
        values = np.concatenate([np.asarray(value) for value in values])
        values = values[np.isfinite(values)]
        span = np.ptp(values)
        margin = fraction * span if span else max(abs(values[0]) * fraction, 1e-9)
        return float(values.min() - margin), float(values.max() + margin)

    resolution_ylim = limits(
        [part.dx_mm for data in layout_data.values() for part in data[:2]]
    )
    field_ylim = limits(
        [field for data in layout_data.values() for field in data[3:5]]
    )
    relative_ylim = limits([data[5] for data in layout_data.values()])

    for layout in ("staggered", "aligned"):
        (
            uniform,
            nonuniform,
            relative,
            uniform_field,
            nonuniform_field,
            relative_field,
        ) = layout_data[layout]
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
                    ax.plot(
                        uniform.x_mm,
                        uniform_field,
                        label=f"Uniform {uniform_dx_mm:g} mm",
                    ),
                    ax.plot(
                        nonuniform.x_mm,
                        nonuniform_field,
                        "o--",
                        markersize=2.2,
                        label="Configured nonuniform",
                    ),
                ),
            ),
            (
                f"relative_deviation_{layout}",
                "Nonuniform − uniform [%]",
                relative_ylim,
                lambda ax: ax.plot(
                    nonuniform.x_mm,
                    relative_field,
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
