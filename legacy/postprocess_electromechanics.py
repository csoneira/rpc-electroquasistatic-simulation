#!/usr/bin/env python3
from __future__ import annotations

"""One-way Maxwell-traction and glass-beam equilibrium post-processing."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np

from mrpc_sim.step_3_electromechanics.electromechanics import (
    gaussian_regularize_profile,
    maxwell_quantities_pa,
    solve_simply_supported_beam,
)
from mrpc_sim.geometry2d import spacer_centers_by_gap_mm


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Post-process a completed equilibrium_2d.npz into Maxwell stress, "
            "surface load, and glass-beam deflection results."
        )
    )
    parser.add_argument(
        "--point-dir",
        type=Path,
        default=Path(
            "results/scans/test_electromechanical_two_lines/data/points/p0001"
        ),
        help="Completed parameter-scan point directory.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output directory (default: POINT_DIR/electromechanics).",
    )
    return parser.parse_args()


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _write_csv(path: Path, columns: dict[str, np.ndarray]) -> None:
    names = list(columns)
    arrays = [np.asarray(columns[name]) for name in names]
    if len({len(array) for array in arrays}) != 1:
        raise ValueError("CSV columns do not have equal lengths")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(names)
        writer.writerows(zip(*arrays))


def _surface_rows(z_elem: np.ndarray, lower_m: float, upper_m: float) -> tuple[int, int]:
    inside = np.flatnonzero((z_elem > lower_m) & (z_elem < upper_m))
    if not len(inside):
        raise ValueError("No element rows were found inside the selected gas gap")
    return int(inside[0]), int(inside[-1])


def _draw_geometry(axis, cfg: dict, gap_index: int, centers_mm: np.ndarray) -> None:
    geometry = cfg["geometry"]
    glass_mm = float(geometry["glass_thickness_mm"])
    gap_mm = float(geometry["gap_mm"])
    n_gaps = int(geometry["n_gaps"])
    cursor = 0.0
    for plate in range(n_gaps + 1):
        axis.axhspan(cursor, cursor + glass_mm, color="white", alpha=0.12)
        cursor += glass_mm
        if plate < n_gaps:
            axis.axhline(cursor, color="white", lw=0.5, alpha=0.6)
            axis.axhline(cursor + gap_mm, color="white", lw=0.5, alpha=0.6)
            cursor += gap_mm
    diameter_mm = float(
        cfg["temporal2d"].get("fishing_line_diameter_mm", gap_mm)
    )
    lower_mm = glass_mm + gap_index * (glass_mm + gap_mm)
    for center_mm in centers_mm:
        axis.add_patch(
            Circle(
                (float(center_mm), lower_mm + 0.5 * gap_mm),
                0.5 * diameter_mm,
                fill=False,
                edgecolor="white",
                linewidth=0.9,
            )
        )


def _plot_maps(
    path: Path,
    data: dict[str, np.ndarray],
    cfg: dict,
    gap_index: int,
    centers_mm: np.ndarray,
    scalar_pa: np.ndarray,
    normal_pa: np.ndarray,
) -> None:
    x_mm = data["x_nodes_m"] * 1e3
    z_mm = data["z_nodes_m"] * 1e3
    scalar_map = scalar_pa
    normal_map = normal_pa
    limit = float(np.nanmax(np.abs(normal_map)))
    figure, axes = plt.subplots(2, 1, figsize=(12, 6.8), sharex=True, constrained_layout=True)
    first = axes[0].pcolormesh(x_mm, z_mm, scalar_map, shading="flat", cmap="viridis")
    second = axes[1].pcolormesh(
        x_mm,
        z_mm,
        normal_map,
        shading="flat",
        cmap="coolwarm",
        vmin=-limit,
        vmax=limit,
    )
    figure.colorbar(first, ax=axes[0], label=r"$u_E=\epsilon |E|^2/2$ [Pa]")
    figure.colorbar(second, ax=axes[1], label=r"$T_{zz}$ [Pa]")
    for axis in axes:
        _draw_geometry(axis, cfg, gap_index, centers_mm)
        axis.set_ylabel("z [mm]")
        axis.grid(True, alpha=0.18)
    axes[1].set_xlabel("x [mm]")
    axes[0].set_title("Scalar electrostatic pressure / energy density by material")
    axes[1].set_title(r"Maxwell normal stress $T_{zz}=\epsilon(E_z^2-E_x^2)/2$")
    figure.suptitle(
        "Equilibrium Maxwell quantities in every element "
        "(raw tangent-contact extrema are mesh-sensitive)"
    )
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def _plot_surface_profiles(
    path: Path,
    x_mm: np.ndarray,
    supports_mm: np.ndarray,
    surfaces: dict[str, np.ndarray],
) -> None:
    figure, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True, constrained_layout=True)
    labels = (("lower", "Lower glass gas-facing surface"), ("upper", "Upper glass gas-facing surface"))
    for axis, (key, title) in zip(axes, labels):
        axis.plot(x_mm, surfaces[f"{key}_normal_raw_pa"], color="0.55", lw=0.9, label="raw $T_{zz}$")
        axis.plot(x_mm, surfaces[f"{key}_normal_regularized_pa"], color="tab:blue", lw=1.8, label="regularized $T_{zz}$ (beam load)")
        axis.plot(x_mm, surfaces[f"{key}_scalar_raw_pa"], color="tab:orange", lw=1.0, alpha=0.75, label=r"raw $\epsilon |E|^2/2$")
        for support in supports_mm:
            axis.axvline(support, color="black", ls="--", lw=0.8)
        axis.set_title(title)
        axis.set_ylabel("Pressure [Pa]")
        axis.grid(True, alpha=0.3)
        axis.legend(fontsize=8)
    axes[-1].set_xlabel("x [mm]")
    figure.suptitle("Equilibrium gas-side Maxwell pressure and conservative regularization")
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def _plot_deflection(path: Path, profiles: dict[str, np.ndarray], supports_mm: np.ndarray) -> None:
    x_mm = profiles["x_m"] * 1e3
    max_abs = max(
        float(np.max(np.abs(profiles[name])))
        for name in ("lower_eb_m", "lower_timo_m", "upper_eb_m", "upper_timo_m")
    )
    scale, unit = (1e9, "nm") if max_abs < 1e-6 else (1e6, r"$\mu$m")
    figure, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True, constrained_layout=True)
    for axis, key, title in (
        (axes[0], "lower", "Lower glass: positive toward the gas gap"),
        (axes[1], "upper", "Upper glass: positive toward the gas gap"),
    ):
        axis.plot(x_mm, profiles[f"{key}_eb_m"] * scale, label="Euler–Bernoulli", lw=1.8)
        axis.plot(x_mm, profiles[f"{key}_timo_m"] * scale, label="Timoshenko", lw=1.5, ls="--")
        for support in supports_mm:
            axis.axvline(support, color="black", ls=":", lw=0.8)
        axis.set_title(title)
        axis.set_ylabel(f"w [{unit}]")
        axis.grid(True, alpha=0.3)
        axis.legend()
    axes[-1].set_xlabel("x [mm]")
    figure.suptitle("One-way simply supported glass-beam deflection")
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def main() -> None:
    args = _arguments()
    point_dir = args.point_dir.resolve()
    out = (args.out or point_dir / "electromechanics").resolve()
    out.mkdir(parents=True, exist_ok=True)
    cfg = _read_json(point_dir / "resolved_config.json")
    spec = _read_json(point_dir / "point_spec.json")
    mechanics = cfg.get("mechanics", {})
    if not mechanics.get("enabled", False):
        raise ValueError("resolved config does not enable the mechanics post-processor")
    if mechanics.get("load_model", "maxwell_normal") != "maxwell_normal":
        raise ValueError("only load_model='maxwell_normal' is currently implemented")
    parameters = spec["parameters"]
    layout = str(parameters["layout"])
    gap_index = int(mechanics.get("gap_index", 0))
    centers_mm = spacer_centers_by_gap_mm(cfg, layout)[gap_index]
    if len(centers_mm) != 2:
        raise ValueError("beam post-processing currently requires exactly two spacer supports")
    supports_m = np.sort(centers_mm) * 1e-3

    with np.load(point_dir / "equilibrium_2d.npz", allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    electrical = cfg["electrical"]
    gas = data["region_elem"] == 1
    epsilon_r_elem = np.empty_like(data["Ex_elem_V_m"], dtype=float)
    epsilon_r_elem[data["region_elem"] == 0] = float(electrical["epsilon_r_glass"])
    epsilon_r_elem[gas] = float(electrical["epsilon_r_gas"])
    epsilon_r_elem[data["region_elem"] == 2] = float(electrical["epsilon_r_spacer"])
    scalar_pa, normal_pa, shear_pa = maxwell_quantities_pa(
        data["Ex_elem_V_m"], data["Ez_elem_V_m"], epsilon_r_elem
    )
    np.savez_compressed(
        out / "maxwell_stress_elements.npz",
        x_nodes_m=data["x_nodes_m"],
        z_nodes_m=data["z_nodes_m"],
        x_elem_m=data["x_elem_m"],
        z_elem_m=data["z_elem_m"],
        region_elem=data["region_elem"],
        epsilon_r_elem=epsilon_r_elem,
        gas_mask=gas,
        scalar_pressure_pa=scalar_pa,
        normal_stress_Tzz_pa=normal_pa,
        shear_stress_Txz_pa=shear_pa,
    )

    geometry = cfg["geometry"]
    glass_m = float(geometry["glass_thickness_mm"]) * 1e-3
    gap_m = float(geometry["gap_mm"]) * 1e-3
    lower_m = glass_m + gap_index * (glass_m + gap_m)
    upper_m = lower_m + gap_m
    lower_row, upper_row = _surface_rows(data["z_elem_m"], lower_m, upper_m)
    x = data["x_elem_m"]
    widths = np.diff(data["x_nodes_m"])
    sigma_m = float(mechanics["pressure_regularization_sigma_mm"]) * 1e-3
    surfaces: dict[str, np.ndarray] = {}
    for name, row in (("lower", lower_row), ("upper", upper_row)):
        surface_gas = gas[row] & (data["gap_index_elem"][row] == gap_index)
        surfaces[f"{name}_is_gas"] = surface_gas
        for quantity, values in (
            ("scalar", scalar_pa), ("normal", normal_pa), ("shear", shear_pa)
        ):
            raw = np.where(surface_gas, values[row], np.nan)
            surfaces[f"{name}_{quantity}_raw_pa"] = raw
            if quantity in {"scalar", "normal"}:
                surfaces[f"{name}_{quantity}_regularized_pa"] = gaussian_regularize_profile(
                    x, raw, widths, sigma_m, tuple(supports_m)
                )
    _write_csv(
        out / "surface_traction_profiles.csv",
        {"x_mm": x * 1e3, **surfaces},
    )

    beam_x = np.linspace(supports_m[0], supports_m[1], int(mechanics["beam_nodes"]))
    E = float(mechanics["youngs_modulus_Pa"])
    nu = float(mechanics["poisson_ratio"])
    G = E / (2.0 * (1.0 + nu))
    kappa = float(mechanics["shear_correction_factor"])
    width_m = float(mechanics["beam_width_m"])
    beam_profiles: dict[str, np.ndarray] = {"x_m": beam_x}
    solutions = {}
    for name in ("lower", "upper"):
        pressure = np.interp(beam_x, x, surfaces[f"{name}_normal_regularized_pa"])
        line_load = pressure * width_m
        eb = solve_simply_supported_beam(beam_x, line_load, E, width_m, glass_m)
        timo = solve_simply_supported_beam(
            beam_x,
            line_load,
            E,
            width_m,
            glass_m,
            shear_modulus_pa=G,
            shear_correction_factor=kappa,
        )
        solutions[name] = (eb, timo)
        beam_profiles[f"{name}_pressure_pa"] = pressure
        beam_profiles[f"{name}_line_load_N_m"] = line_load
        beam_profiles[f"{name}_eb_m"] = eb.deflection_m
        beam_profiles[f"{name}_timo_m"] = timo.deflection_m
    _write_csv(
        out / "beam_deflection_profiles.csv",
        {
            "x_mm": beam_x * 1e3,
            **{name: values for name, values in beam_profiles.items() if name != "x_m"},
        },
    )

    span_m = float(supports_m[1] - supports_m[0])
    summary = {
        "source_point_directory": str(point_dir),
        "electrical_end_time_s": float(np.asarray(data["end_time_s"])),
        "coupling": "one_way_equilibrium_postprocessing",
        "load_model": "gas_side_Maxwell_Tzz",
        "contact_regularization_sigma_mm": sigma_m * 1e3,
        "gap_index_zero_based": gap_index,
        "support_positions_mm": (supports_m * 1e3).tolist(),
        "span_mm": span_m * 1e3,
        "glass_thickness_mm": glass_m * 1e3,
        "span_to_thickness_ratio": span_m / glass_m,
        "beam_width_m": width_m,
        "youngs_modulus_Pa": E,
        "poisson_ratio": nu,
        "shear_modulus_Pa": G,
        "shear_correction_factor": kappa,
        "surfaces": {},
        "warnings": [
            "Raw field and Maxwell-stress extrema at ideal tangent fishing-line/glass contacts are mesh/contact-model sensitive.",
            "Pressure regularization is an explicit numerical/contact-length assumption; inspect sensitivity to its configured sigma.",
            "The structure is represented as a unit-depth simply supported beam, not a finite-width plate or full 3D solid.",
            "The beam load is the gas-side Tzz traction only; it is not a constitutive derivation of the net Maxwell-stress jump or electrostriction inside dielectric glass.",
            "Deflection does not feed back into geometry or the electrical solution.",
        ],
    }
    if span_m / glass_m < 10.0:
        summary["warnings"].append(
            "The support-span/thickness ratio is below 10, so Euler–Bernoulli "
            "slender-beam assumptions are marginal; prefer the Timoshenko "
            "comparison and ultimately a plate/solid model."
        )
    for name, (eb, timo) in solutions.items():
        max_eb = float(np.max(np.abs(eb.deflection_m)))
        max_timo = float(np.max(np.abs(timo.deflection_m)))
        summary["surfaces"][name] = {
            "integrated_line_load_N": eb.integrated_load_N,
            "euler_bernoulli_support_reactions_N": eb.support_reactions_N.tolist(),
            "timoshenko_support_reactions_N": timo.support_reactions_N.tolist(),
            "max_abs_euler_bernoulli_deflection_m": max_eb,
            "max_abs_timoshenko_deflection_m": max_timo,
            "timoshenko_to_euler_bernoulli_max_ratio": max_timo / max(max_eb, 1e-300),
            "max_timoshenko_deflection_over_gap": max_timo / gap_m,
        }
    with (out / "electromechanical_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")

    _plot_maps(out / "maxwell_pressure_maps.png", data, cfg, gap_index, centers_mm, scalar_pa, normal_pa)
    _plot_surface_profiles(out / "surface_pressure_and_load.png", x * 1e3, supports_m * 1e3, surfaces)
    _plot_deflection(out / "glass_deflection_eb_vs_timoshenko.png", beam_profiles, supports_m * 1e3)
    print(f"Electromechanical post-processing complete: {out}")
    for surface in ("lower", "upper"):
        values = summary["surfaces"][surface]
        print(
            f"  {surface}: max |w| Timoshenko = "
            f"{values['max_abs_timoshenko_deflection_m']:.6e} m; "
            f"w/gap = {values['max_timoshenko_deflection_over_gap']:.6e}"
        )


if __name__ == "__main__":
    main()
