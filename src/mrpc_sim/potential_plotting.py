from __future__ import annotations

"""Primary-solution plotting for the nodal electroquasistatic solver.

The fundamental solved unknown is the nodal electrostatic potential V(x, z).
Electric fields, currents, surface charge, and rate-capability observables are
all derived from this solution.  This module therefore deliberately plots the
potential itself without masking materials or differentiating/interpolating it
into another observable.
"""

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
    """Plot the complete nodal potential solution V(x,z).

    Parameters
    ----------
    x_nodes_m, z_nodes_m
        Solver node coordinates in metres.
    potential_V
        Nodal potential array with shape ``(len(z_nodes_m), len(x_nodes_m))``.
    path
        Output image path.
    title
        Optional plot title.
    contour_levels
        Number of thin equipotential contours drawn over the colour map.
        Set to zero to disable contours.

    Notes
    -----
    No material region is masked.  The plotted scalar is the actual primary
    nodal unknown of the EQS solve, converted only from volts to kilovolts for
    display.  ``shading='gouraud'`` makes the nodal nature explicit while
    providing a continuous visual interpolation between solved nodes.
    """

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
    pcm = axis.pcolormesh(
        x_mm,
        z_mm,
        V_kV,
        shading="gouraud",
    )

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


def plot_equilibrium_potential_npz(
    npz_path: str | Path,
    output_path: str | Path,
    *,
    title: str | None = None,
    contour_levels: int = 13,
    dpi: int = 240,
):
    """Plot ``V`` directly from a saved ``equilibrium_2d.npz`` result."""

    with np.load(npz_path, allow_pickle=False) as source:
        required = {"x_nodes_m", "z_nodes_m", "V"}
        missing = required.difference(source.files)
        if missing:
            raise ValueError(
                f"{npz_path} is missing required potential arrays: "
                + ", ".join(sorted(missing))
            )
        x = source["x_nodes_m"]
        z = source["z_nodes_m"]
        V = source["V"]

    return plot_nodal_potential_map(
        x,
        z,
        V,
        output_path,
        title=title,
        contour_levels=contour_levels,
        dpi=dpi,
    )
