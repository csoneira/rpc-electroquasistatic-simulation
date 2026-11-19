from __future__ import annotations

"""Small, categorical mesh/material maps from persisted final-state arrays."""

import csv
import hashlib
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import numpy as np


def _mesh_key(state: dict[str, np.ndarray]) -> str:
    digest = hashlib.sha256()
    for name in ("x_nodes_m", "y_nodes_m", "z_nodes_m", "region_elem"):
        if name in state:
            value = np.ascontiguousarray(state[name])
            digest.update(name.encode("ascii"))
            digest.update(value.dtype.str.encode("ascii"))
            digest.update(np.asarray(value.shape, dtype=np.int64).tobytes())
            digest.update(value.tobytes())
    return digest.hexdigest()[:12]


def _categorical_plot(
    axis, x, y, values, title: str, *, xlabel: str = "x", ylabel: str = "z"
) -> None:
    categories = np.unique(values)
    base = plt.get_cmap("tab20")
    cmap = ListedColormap(base(np.linspace(0.0, 1.0, max(len(categories), 1))))
    boundaries = np.r_[categories - 0.5, categories[-1] + 0.5]
    image = axis.pcolormesh(
        x * 1e3,
        y * 1e3,
        values,
        shading="flat",
        cmap=cmap,
        norm=BoundaryNorm(boundaries, cmap.N),
    )
    # Show mesh spacing as a restrained, sampled overlay. Capping each axis at
    # about 100 lines keeps large 3D cross-sections quick to draw and inspect.
    for coords, horizontal in ((x, True), (y, False)):
        stride = max(1, int(np.ceil(len(coords) / 100)))
        for value in coords[::stride]:
            if horizontal:
                axis.axvline(value * 1e3, color="white", linewidth=0.22, alpha=0.35)
            else:
                axis.axhline(value * 1e3, color="white", linewidth=0.22, alpha=0.35)
    axis.set_aspect("equal", adjustable="box")
    axis.set_xlabel(f"{xlabel} [mm]")
    axis.set_ylabel(f"{ylabel} [mm]")
    axis.set_title(title)
    colorbar = axis.figure.colorbar(
        image,
        ax=axis,
        fraction=0.046,
        pad=0.025,
        ticks=categories,
        label="Region ID",
    )
    colorbar.ax.set_yticklabels([f"{value:g}" for value in categories])


def _plot_mesh(
    state: dict[str, np.ndarray], output: Path, title: str, *, xlabel: str = "x"
) -> None:
    x = np.asarray(state["x_nodes_m"])
    z = np.asarray(state["z_nodes_m"])
    region = np.asarray(state["region_elem"])
    if "y_nodes_m" not in state:
        fig, ax = plt.subplots(figsize=(7.0, 4.2), constrained_layout=True)
        _categorical_plot(ax, x, z, region, title, xlabel=xlabel)
    else:
        y = np.asarray(state["y_nodes_m"])
        # Three orthogonal categorical sections communicate the actual 3D cell
        # layout without rendering a slow, opaque voxel volume.
        middle_y = region.shape[1] // 2
        middle_z = region.shape[0] // 2
        middle_x = region.shape[2] // 2
        fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.8), constrained_layout=True)
        _categorical_plot(axes[0], x, z, region[:, middle_y, :], "x-z, central y")
        _categorical_plot(
            axes[1], x, y, region[middle_z, :, :], "x-y, central z", ylabel="y"
        )
        _categorical_plot(
            axes[2], y, z, region[:, :, middle_x], "y-z, central x", xlabel="y"
        )
        fig.suptitle(title)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=100, facecolor="white")
    plt.close(fig)


def write_region_mesh_maps(region, output_dir: str | Path) -> list[Path]:
    """Write one lightweight mesh map per distinct geometry and an index."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    index_rows = []
    written: dict[str, Path] = {}
    for point in region.points:
        state = dict(point.final_state)
        if not {"x_nodes_m", "z_nodes_m", "region_elem"}.issubset(state):
            continue
        key = _mesh_key(state)
        cfg = point.manifest.get("point", {}).get("cfg", {})
        section = (cfg.get("geometry_slice_2d") or {}) if isinstance(cfg, dict) else {}
        if section:
            key += "_" + hashlib.sha256(
                repr(sorted(section.items())).encode("utf-8")
            ).hexdigest()[:8]
        path = written.get(key)
        if path is None:
            path = output_dir / f"mesh_{key}.png"
            dim = "3D" if "y_nodes_m" in state else "2D"
            if "theta_deg" in section or "b_mm" in section:
                xlabel = "u"
                suffix = f" — θ={section.get('theta_deg')}°, b={section.get('b_mm')} mm"
            else:
                plane = str(section.get("plane", "xz")).lower()
                xlabel = "y" if plane == "yz" else "x"
                suffix = (
                    f" — {plane} at {section.get('coordinate_mm')} mm"
                    if section else ""
                )
            _plot_mesh(
                state,
                path,
                f"{dim} mesh / region map — {point.point_id}{suffix}",
                xlabel=xlabel,
            )
            written[key] = path
            paths.append(path)
        index_rows.append({"point_id": point.point_id, "mesh_image": path.name, "mesh_key": key})
    index_path = output_dir / "mesh_index.csv"
    with index_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=("point_id", "mesh_image", "mesh_key"))
        writer.writeheader()
        writer.writerows(index_rows)
    return paths
