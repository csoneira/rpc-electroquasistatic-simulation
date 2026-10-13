from __future__ import annotations

"""Visualization of the primary nodal electrostatic potential solution."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def plot_nodal_potential_map(
    x_nodes_m,
    z_nodes_m,
    potential_V,
    path: str | Path,
    *,
    title: str | None = None,
    contour_levels: int = 13,
    dpi: int = 240,
):
    """Plot the complete solved nodal potential V(x,z)."""

    x = np.asarray(x_nodes_m, dtype=float)
    z = np.asarray(z_nodes_m, dtype=float)
    V = np.asarray(potential_V, dtype=float)

    if x.ndim != 1 or z.ndim != 1:
        raise ValueError("x_nodes_m and z_nodes_m must be one-dimensional")
    if V.shape != (len(z), len(x)):
        raise ValueError(
            "potential_V must have shape "
            f"({len(z)}, {len(x)}), got {V.shape}"
        )
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(z)):
        raise ValueError("node coordinates must be finite")
    if not np.all(np.isfinite(V)):
        raise ValueError("potential_V must contain only finite values")
    if len(x) < 2 or len(z) < 2:
        raise ValueError("potential map requires at least two nodes per axis")
    if np.any(np.diff(x) <= 0.0) or np.any(np.diff(z) <= 0.0):
        raise ValueError("node coordinates must increase strictly")

    x_mm = x * 1e3
    z_mm = z * 1e3
    V_kV = V * 1e-3

    figure, axis = plt.subplots(figsize=(11.5, 4.8))
    pcm = axis.pcolormesh(x_mm, z_mm, V_kV, shading="gouraud")

    if contour_levels and contour_levels > 1:
        vmin = float(np.min(V_kV))
        vmax = float(np.max(V_kV))
        if vmax > vmin:
            axis.contour(
                x_mm,
                z_mm,
                V_kV,
                levels=np.linspace(vmin, vmax, int(contour_levels)),
                linewidths=0.45,
                alpha=0.65,
            )

    axis.set_xlim(float(x_mm[0]), float(x_mm[-1]))
    axis.set_ylim(float(z_mm[0]), float(z_mm[-1]))
    axis.set_xlabel("x [mm]")
    axis.set_ylabel("z [mm]")
    axis.set_title(title or "Nodal electrostatic potential V(x,z)")

    colorbar = figure.colorbar(pcm, ax=axis, fraction=0.028, pad=0.02)
    colorbar.set_label("Potential [kV]")

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(output, dpi=int(dpi), bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return output


def plot_saved_potential_npz(
    npz_path: str | Path,
    output_path: str | Path,
    *,
    title: str | None = None,
    contour_levels: int = 13,
    dpi: int = 240,
):
    """Plot potential from either canonical or archived 2D NPZ output.

    Canonical ``result_store`` points use ``final_state.npz`` with
    ``potential_V``. Archived pandas-oriented outputs use ``equilibrium_2d.npz``
    with ``V``. The plotting layer accepts both without changing persistence
    conventions.
    """

    with np.load(npz_path, allow_pickle=False) as source:
        missing = {"x_nodes_m", "z_nodes_m"}.difference(source.files)
        if missing:
            raise ValueError(
                f"{npz_path} is missing required coordinate arrays: "
                + ", ".join(sorted(missing))
            )
        if "potential_V" in source.files:
            potential = source["potential_V"]
        elif "V" in source.files:
            potential = source["V"]
        else:
            raise ValueError(
                f"{npz_path} is missing a potential array ('potential_V' or 'V')"
            )
        x = source["x_nodes_m"]
        z = source["z_nodes_m"]

    return plot_nodal_potential_map(
        x,
        z,
        potential,
        output_path,
        title=title,
        contour_levels=contour_levels,
        dpi=dpi,
    )


def plot_equilibrium_potential_npz(*args, **kwargs):
    """Backward-compatible name for archived ``equilibrium_2d.npz`` callers."""

    return plot_saved_potential_npz(*args, **kwargs)
