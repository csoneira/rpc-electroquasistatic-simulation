#!/usr/bin/env python3
"""Export Campaign 1 3D scalar fields as an AMIDE-readable Analyze 7.5 volume.

Analyze stores a 4D image as a .hdr/.img pair. The fourth axis here contains,
in order, permittivity, conductivity, potential, and electric-field magnitude.
The irregular solver mesh is interpolated onto a regular physical grid. A short
run exports its final accepted state; a full run exports the state immediately
before the HV-off event that actually occurred.
"""

from __future__ import annotations

import json
from pathlib import Path
import struct
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator


VARIABLES = (
    ("epsilon", "ε", "F/m"),
    ("sigma", "σ", "S/m"),
    ("V", "V", "V"),
    ("electric_field_magnitude", "|E|", "V/m"),
)


def _write_analyze_header(path: Path, shape_xyzt: tuple[int, int, int, int],
                          spacing_mm: tuple[float, float, float],
                          origin_index: tuple[int, int, int],
                          proposal_title: str = "Passive EQS relaxation and HV turn-on (3D)",
                          dimensionality: int = 4) -> None:
    """Write a little-endian Analyze 7.5 348-byte header for float32 data."""
    nx, ny, nz, nt = shape_xyzt
    header = bytearray(348)
    struct.pack_into("<i", header, 0, 348)  # sizeof_hdr
    # Analyze 7.5 header_key fields required by readers such as AMIDE.
    # `regular` means that all images in the volume have the same dimensions.
    struct.pack_into("<i", header, 32, 16384)  # extents
    header[38] = ord("r")  # regular
    if dimensionality not in (3, 4):
        raise ValueError("Analyze export dimensionality must be 3 or 4")
    struct.pack_into("<8h", header, 40, dimensionality, nx, ny, nz, nt, 1, 1, 1)
    header[56:60] = b"mm  "
    header[60:68] = b"scalar  "
    struct.pack_into("<h", header, 70, 16)  # DT_FLOAT
    struct.pack_into("<h", header, 72, 32)  # bitpix
    pixdim = (0.0, *spacing_mm, 1.0, 1.0, 1.0, 1.0)
    struct.pack_into("<8f", header, 76, *pixdim)
    struct.pack_into("<f", header, 108, 0.0)  # vox_offset
    struct.pack_into("<i", header, 140, 0)  # glmax (unused)
    struct.pack_into("<i", header, 144, 0)  # glmin (unused)
    header[252] = 0  # transverse orientation; axis mapping documented in sidecar
    # Analyze's originator field is a 5-short array; use 1-based voxel indices.
    struct.pack_into("<5h", header, 253,
                     origin_index[0] + 1, origin_index[1] + 1,
                     origin_index[2] + 1, 0, 0)
    header[148:228] = f"{proposal_title} EQS scalar fields".encode("ascii")[:80].ljust(80, b"\0")
    header[228:252] = f"RPC-EQS {proposal_title}".encode("ascii")[:24].ljust(24, b"\0")
    path.write_bytes(header)


def export_point(point_dir: Path, output_dir: Path,
                 proposal_title: str = "Passive EQS relaxation and HV turn-on (3D)") -> tuple[Path, Path]:
    """Export combined 4D channels and independently viewable 3D scalar volumes."""
    point_dir = Path(point_dir)
    output_dir = Path(output_dir)
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    execution = manifest["execution"]
    cfg = manifest["point"].get("cfg", {})
    sampling_mode = str(
        cfg.get("analysis", {}).get("amide_sampling_mode", "robust_reference")
    )
    if sampling_mode not in {"robust_reference", "minimum_cell_spacing"}:
        raise ValueError(
            "analysis.amide_sampling_mode must be 'robust_reference' "
            "or 'minimum_cell_spacing'"
        )
    sampling_fraction = float(
        cfg.get("analysis", {}).get("amide_sampling_fraction", 0.8)
    )
    if not np.isfinite(sampling_fraction) or not 0.0 <= sampling_fraction <= 1.0:
        raise ValueError("analysis.amide_sampling_fraction must be between 0 and 1")
    if not execution.get("completed"):
        raise ValueError(f"point {point_dir.name} is not complete")
    schedule = execution.get("operation_schedule")
    if not schedule:
        raise ValueError(f"point {point_dir.name} has no operation schedule")
    applied = execution.get("applied_operation_events", [])
    # A scheduled HV-off event is not an executed event in a one-step smoke
    # run. Select the actual event only when it appears in the stored execution;
    # otherwise export the final accepted short-run state and label its time.
    hv_off_events = [event for event in applied if event.get("hv_scale") == 0.0]
    hv_off_time_s = float(hv_off_events[0]["time_s"]) if hv_off_events else None
    scheduled_hv_off = [
        event for event in schedule.get("events", [])
        if event.get("hv_scale") == 0.0
    ]
    scheduled_hv_off_time_s = (
        float(scheduled_hv_off[0]["time_s"]) if scheduled_hv_off else None
    )

    with np.load(point_dir / "final_state.npz") as archive:
        x_nodes_m = np.asarray(archive["x_nodes_m"], dtype=float)
        y_nodes_m = np.asarray(archive["y_nodes_m"], dtype=float)
        z_nodes_m = np.asarray(archive["z_nodes_m"], dtype=float)
        conductivity_zyx = np.asarray(archive["material_conductivity_S_m"], dtype=float)
        permittivity_zyx = np.asarray(archive["material_permittivity_F_m"], dtype=float)
        final_potential = np.asarray(archive["potential_V"], dtype=float)

    history_path = point_dir / "history.npz"
    if history_path.is_file():
        with np.load(history_path) as archive:
            times_s = np.asarray(archive["time_s"], dtype=float)
            history = np.asarray(archive["potential_V"], dtype=float)
    else:
        # A final-state-only request is sufficient when the analysis time is the
        # run endpoint. This keeps AMIDE export available without retaining a
        # potentially large 3D V(x,y,z,t) history.
        times_s = np.asarray([float(execution["end_time_s"])], dtype=float)
        history = final_potential[None, :]

    if hv_off_time_s is None or not history_path.is_file():
        state_index = len(times_s) - 1
        state_label = "last stored state at run endpoint"
    else:
        event_indices = np.flatnonzero(
            np.isclose(times_s, hv_off_time_s, rtol=0.0, atol=1e-10)
        )
        if len(event_indices) >= 2:
            state_index = int(event_indices[0])
        else:
            earlier = np.flatnonzero(times_s < hv_off_time_s)
            if not len(earlier):
                raise ValueError(f"no stored state before HV-off at {hv_off_time_s:g} s")
            state_index = int(earlier[-1])
        state_label = "last stored state before HV turn-off"

    nz, ny, nx = len(z_nodes_m), len(y_nodes_m), len(x_nodes_m)
    potential_zyx = history[state_index].reshape(nz, ny, nx)
    ez, ey, ex = np.gradient(
        potential_zyx, z_nodes_m, y_nodes_m, x_nodes_m, edge_order=1
    )
    field_zyx = np.sqrt(
        _average_to_cells(ex) ** 2 + _average_to_cells(ey) ** 2
        + _average_to_cells(ez) ** 2
    )
    potential_cells_zyx = _average_to_cells(potential_zyx)

    # The solver's material and field values are cell-centered. Interpolate
    # them to a uniform voxel grid because Analyze/AMIDE volumes use regular
    # voxel spacing while the solver mesh is locally refined and nonuniform.
    axes_m = (
        0.5 * (x_nodes_m[:-1] + x_nodes_m[1:]),
        0.5 * (y_nodes_m[:-1] + y_nodes_m[1:]),
        0.5 * (z_nodes_m[:-1] + z_nodes_m[1:]),
    )
    fields_xyz = (
        np.transpose(permittivity_zyx, (2, 1, 0)),
        np.transpose(conductivity_zyx, (2, 1, 0)),
        np.transpose(potential_cells_zyx, (2, 1, 0)),
        np.transpose(field_zyx, (2, 1, 0)),
    )
    regular_axes_m: list[np.ndarray] = []
    reference_counts: list[int] = []
    for axis in axes_m:
        # The robust default ignores isolated tiny intervals at material
        # boundaries. The minimum-cell mode retains the finest actual spacing
        # for mesh-resolution inspection; it still interpolates cell-centered
        # solver values onto a regular AMIDE grid.
        cell_center_steps = np.diff(axis)
        spacing = (
            float(np.min(cell_center_steps))
            if sampling_mode == "minimum_cell_spacing"
            else float(np.quantile(cell_center_steps, 0.20))
        )
        reference_count = max(
            2, int(np.ceil((axis[-1] - axis[0]) / spacing)) + 1
        )
        count = max(
            2,
            int(np.ceil((reference_count - 1) * sampling_fraction)) + 1,
        )
        reference_counts.append(reference_count)
        regular_axes_m.append(np.linspace(axis[0], axis[-1], count))

    xx, yy = np.meshgrid(regular_axes_m[0], regular_axes_m[1], indexing="ij")
    volume_xyzt = np.empty(
        (len(regular_axes_m[0]), len(regular_axes_m[1]),
         len(regular_axes_m[2]), len(fields_xyz)), dtype="<f4"
    )
    for iframe, values_xyz in enumerate(fields_xyz):
        interpolator = RegularGridInterpolator(
            axes_m, values_xyz, method="linear", bounds_error=False,
            fill_value=None,
        )
        for iz, z_value in enumerate(regular_axes_m[2]):
            query_xyz = np.column_stack((xx.ravel(), yy.ravel(),
                                         np.full(xx.size, z_value)))
            volume_xyzt[:, :, iz, iframe] = interpolator(query_xyz).reshape(xx.shape)

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"amide_3d_{point_dir.name}"
    header_path = output_dir / f"{stem}.hdr"
    image_path = output_dir / f"{stem}.img"
    sidecar_path = output_dir / f"{stem}.json"
    spacing_mm = tuple(
        float(np.diff(axis).mean() * 1e3) for axis in regular_axes_m
    )
    origin_index = tuple(
        int(np.argmin(np.abs(axis))) for axis in regular_axes_m
    )
    _write_analyze_header(
        header_path, volume_xyzt.shape, spacing_mm, origin_index, proposal_title
    )
    # Analyze stores x as the fastest varying index; Fortran ordering matches
    # the x,y,z,frame dimension order in its header.
    image_path.write_bytes(volume_xyzt.tobytes(order="F"))
    scalar_volumes = []
    for iframe, (name, symbol, units) in enumerate(VARIABLES):
        scalar_stem = f"{stem}_{name}"
        scalar_header = output_dir / f"{scalar_stem}.hdr"
        scalar_image = output_dir / f"{scalar_stem}.img"
        scalar_values = volume_xyzt[:, :, :, iframe]
        _write_analyze_header(
            scalar_header,
            (*scalar_values.shape, 1),
            spacing_mm,
            origin_index,
            f"{proposal_title} {name}",
            dimensionality=3,
        )
        scalar_image.write_bytes(scalar_values.astype("<f4", copy=False).tobytes(order="F"))
        scalar_volumes.append({
            "name": name,
            "symbol": symbol,
            "units": units,
            "header": scalar_header.name,
            "binary_data": scalar_image.name,
            "dimensions": {
                "x": int(scalar_values.shape[0]),
                "y": int(scalar_values.shape[1]),
                "z": int(scalar_values.shape[2]),
            },
        })
    sidecar = {
        "format": "Analyze 7.5",
        "proposal_title": proposal_title,
        "files": {"header": header_path.name, "binary_data": image_path.name},
        "dimensions": {"x": int(volume_xyzt.shape[0]),
                       "y": int(volume_xyzt.shape[1]),
                       "z": int(volume_xyzt.shape[2]),
                       "variable": int(volume_xyzt.shape[3])},
        "sampling": {
            "mode": sampling_mode,
            "fraction_per_spatial_axis": sampling_fraction,
            "reference_dimensions": {
                "x": reference_counts[0],
                "y": reference_counts[1],
                "z": reference_counts[2],
            },
            "spacing_basis": (
                "minimum adjacent solver cell-center spacing per axis"
                if sampling_mode == "minimum_cell_spacing"
                else "20th percentile of adjacent solver cell-center spacing per axis"
            ),
            "zero_fraction_behavior": "two endpoint samples per spatial axis",
        },
        "axis_order": ["x", "y", "z", "variable"],
        "variable_frames": [
            {"index_1_based": index, "name": name, "symbol": symbol, "units": units}
            for index, (name, symbol, units) in enumerate(VARIABLES, start=1)
        ],
        "frame_order": [name for _, name, _ in VARIABLES],
        "separate_3d_scalar_volumes": scalar_volumes,
        "coordinate_axes": {
            "x_mm": [float(regular_axes_m[0][0] * 1e3),
                     float(regular_axes_m[0][-1] * 1e3)],
            "y_mm": [float(regular_axes_m[1][0] * 1e3),
                     float(regular_axes_m[1][-1] * 1e3)],
            "z_mm": [float(regular_axes_m[2][0] * 1e3),
                     float(regular_axes_m[2][-1] * 1e3)],
            "spacing_mm": list(spacing_mm),
            "origin_index_1_based": [index + 1 for index in origin_index],
        },
        "state": state_label,
        "time_s": float(times_s[state_index]),
        "hv_off_time_s": hv_off_time_s,
        "scheduled_hv_off_time_s": scheduled_hv_off_time_s,
        "applied_operation_events": applied,
        "resampling": "linear interpolation from the nonuniform cell-centered solver grid",
        "binary_type": "little-endian float32",
    }
    sidecar_path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")
    return header_path, image_path


def _average_to_cells(values_zyx: np.ndarray) -> np.ndarray:
    return sum(
        values_zyx[dz:dz + values_zyx.shape[0] - 1,
                   dy:dy + values_zyx.shape[1] - 1,
                   dx:dx + values_zyx.shape[2] - 1]
        for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)
    ) / 8.0


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: export_amide_3d.py <point-results-dir> <analysis-output-dir>")
    header, image = export_point(Path(sys.argv[1]), Path(sys.argv[2]))
    print(header)
    print(image)
    print(header.with_suffix(".json"))


if __name__ == "__main__":
    main()
