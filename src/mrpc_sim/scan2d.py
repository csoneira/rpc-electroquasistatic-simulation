from __future__ import annotations

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from typing import Any

import numpy as np

from .config import load_config
from .irradiation import IRRADIATION_PROFILES
from .rate_loading import CHARGE_MODELS


CONFIG_PARAMETER_PATHS = {
    "gap_mm": ("geometry", "gap_mm"),
    "glass_thickness_mm": ("geometry", "glass_thickness_mm"),
    # Preferred scan-facing name. In the x-z model this is the lateral width
    # of the through-gap disk cross-section stored by the historical geometry
    # key ``spacer_width_mm``.
    "disk_spacer_diameter_mm": ("geometry", "spacer_width_mm"),
    "spacer_width_mm": ("geometry", "spacer_width_mm"),
    "disk_profile": ("geometry", "disk_profile"),
    "disk_bottom_width_mm": ("geometry", "disk_bottom_width_mm"),
    "disk_top_width_mm": ("geometry", "disk_top_width_mm"),
    "disk_core_enabled": ("geometry", "disk_core_enabled"),
    "disk_core_radius_mm": ("geometry", "disk_core_radius_mm"),
    "voltage_per_gap_V": ("electrical", "voltage_per_gap_V"),
    "epsilon_r_glass": ("electrical", "epsilon_r_glass"),
    "epsilon_r_spacer": ("electrical", "epsilon_r_spacer"),
    "epsilon_r_gas": ("electrical", "epsilon_r_gas"),
    "sigma_gas_S_m": ("electrical", "sigma_gas_S_m"),
    "sigma_spacer_S_m": ("electrical", "sigma_spacer_S_m"),
    "disk_core_epsilon_r": ("electrical", "disk_core_epsilon_r"),
    "disk_core_sigma_S_m": ("electrical", "disk_core_sigma_S_m"),
    "fishing_line_diameter_mm": (
        "temporal2d",
        "fishing_line_diameter_mm",
    ),
    "deposited_charge_model": (
        "rate_loading",
        "deposited_charge_model",
    ),
    "irradiation_profile": ("irradiation", "profile"),
    "irradiation_normalization": ("irradiation", "normalization"),
    "irradiation_center_mm": ("irradiation", "parameters", "center_mm"),
    "irradiation_sigma_mm": ("irradiation", "parameters", "sigma_mm"),
    "irradiation_x_min_mm": ("irradiation", "parameters", "x_min_mm"),
    "irradiation_x_max_mm": ("irradiation", "parameters", "x_max_mm"),
}
OPERATING_PARAMETERS = {
    "rate_Hz_cm2",
    "rho_ohm_cm",
    "layout",
    "spacer_shape",
}
AUXILIARY_PARAMETERS = {
    "baseline_rate_Hz_cm2",
    "noise_rate_Hz_cm2",
    "spacer_distance_mm",
}
RATE_COMPONENT_PARAMETERS = {
    "baseline_rate_Hz_cm2",
    "noise_rate_Hz_cm2",
}
SUPPORTED_PARAMETERS = (
    OPERATING_PARAMETERS | AUXILIARY_PARAMETERS | set(CONFIG_PARAMETER_PATHS)
)
REQUIRED_PARAMETERS = OPERATING_PARAMETERS | {
    "gap_mm",
    "glass_thickness_mm",
    "voltage_per_gap_V",
}


def load_scan_catalog(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    with path.open(encoding="utf-8") as handle:
        catalog = json.load(handle)
    if catalog.get("version") != 1 or not isinstance(catalog.get("scans"), dict):
        raise ValueError("Scan catalog must contain version=1 and a scans object.")
    return catalog


def expand_scan(catalog: dict[str, Any], label: str) -> tuple[dict, list[dict]]:
    try:
        definition = catalog["scans"][label]
    except KeyError as exc:
        available = ", ".join(sorted(catalog["scans"]))
        raise ValueError(f"Unknown scan '{label}'. Available scans: {available}") from exc

    fixed = definition.get("fixed", {})
    axes = definition.get("axes", {})
    coupled = definition.get("coupled_axes", {})
    if (
        not isinstance(fixed, dict)
        or not isinstance(axes, dict)
        or not isinstance(coupled, dict)
        or (not axes and not coupled)
    ):
        raise ValueError(
            f"Scan '{label}' needs fixed/axes objects and at least one axis."
        )
    groups = (set(fixed), set(axes), set(coupled))
    overlap = (groups[0] & groups[1]) | (groups[0] & groups[2]) | (
        groups[1] & groups[2]
    )
    unknown = set().union(*groups) - SUPPORTED_PARAMETERS
    diameter_alias_conflict = {
        "disk_spacer_diameter_mm",
        "spacer_width_mm",
    } <= set().union(*groups)
    empty = [
        name
        for name, values in axes.items()
        if not isinstance(values, list) or not values
    ]
    coupled_empty = [
        name
        for name, values in coupled.items()
        if not isinstance(values, list) or not values
    ]
    coupled_lengths = (
        {len(values) for values in coupled.values()}
        if not coupled_empty
        else set()
    )
    if (
        overlap
        or unknown
        or diameter_alias_conflict
        or empty
        or coupled_empty
        or len(coupled_lengths) > 1
    ):
        details = []
        if overlap:
            details.append(f"fixed/axes/coupled overlap: {sorted(overlap)}")
        if unknown:
            details.append(f"unsupported: {sorted(unknown)}")
        if diameter_alias_conflict:
            details.append(
                "disk_spacer_diameter_mm and legacy spacer_width_mm are aliases"
            )
        if empty:
            details.append(f"empty/non-list axes: {sorted(empty)}")
        if coupled_empty:
            details.append(f"empty/non-list coupled axes: {sorted(coupled_empty)}")
        if len(coupled_lengths) > 1:
            details.append("coupled axes have different lengths")
        raise ValueError(f"Invalid scan '{label}' ({'; '.join(details)}).")

    names = list(axes)
    independent_values = list(product(*(axes[name] for name in names)))
    if not names:
        independent_values = [()]
    coupled_names = list(coupled)
    coupled_values = (
        list(zip(*(coupled[name] for name in coupled_names)))
        if coupled_names
        else [()]
    )
    points = []
    combinations = product(independent_values, coupled_values)
    for index, (values, linked_values) in enumerate(combinations, start=1):
        parameters = dict(fixed)
        parameters.update(dict(zip(names, values)))
        parameters.update(dict(zip(coupled_names, linked_values)))
        missing = REQUIRED_PARAMETERS - set(parameters)
        if missing:
            raise ValueError(f"Scan '{label}' point is missing {sorted(missing)}.")
        if parameters["layout"] not in {"aligned", "staggered"}:
            raise ValueError("layout must be aligned or staggered")
        if parameters["spacer_shape"] not in {"disk", "fishing_line"}:
            raise ValueError("spacer_shape must be disk or fishing_line")
        if (
            "disk_spacer_diameter_mm" in parameters
            and parameters["spacer_shape"] != "disk"
        ):
            raise ValueError(
                "disk_spacer_diameter_mm is valid only for spacer_shape='disk'"
            )
        disk_specific = {
            "disk_profile",
            "disk_bottom_width_mm",
            "disk_top_width_mm",
            "disk_core_enabled",
            "disk_core_radius_mm",
            "disk_core_epsilon_r",
            "disk_core_sigma_S_m",
        }
        if set(parameters) & disk_specific and parameters["spacer_shape"] != "disk":
            raise ValueError("disk profile/core parameters require spacer_shape='disk'")
        if "disk_profile" in parameters and str(parameters["disk_profile"]) not in {
            "flat",
            "trapezoid",
        }:
            raise ValueError("disk_profile must be flat or trapezoid")
        if "disk_core_enabled" in parameters and not isinstance(
            parameters["disk_core_enabled"], bool
        ):
            raise ValueError("disk_core_enabled must be a boolean")
        if (
            "deposited_charge_model" in parameters
            and parameters["deposited_charge_model"] not in CHARGE_MODELS
        ):
            choices = ", ".join(sorted(CHARGE_MODELS))
            raise ValueError(
                "deposited_charge_model must be a registered model: " + choices
            )
        if "irradiation_profile" in parameters:
            profile = str(parameters["irradiation_profile"])
            if profile not in IRRADIATION_PROFILES:
                choices = ", ".join(sorted(IRRADIATION_PROFILES))
                raise ValueError(
                    "irradiation_profile must be a registered profile: " + choices
                )
        if "irradiation_normalization" in parameters and str(
            parameters["irradiation_normalization"]
        ) not in {"mean", "peak"}:
            raise ValueError("irradiation_normalization must be mean or peak")
        for positive in (
            "rate_Hz_cm2",
            "rho_ohm_cm",
            "gap_mm",
            "glass_thickness_mm",
            "voltage_per_gap_V",
            "disk_spacer_diameter_mm",
            "spacer_width_mm",
            "disk_bottom_width_mm",
            "disk_top_width_mm",
            "disk_core_radius_mm",
            "disk_core_epsilon_r",
            "disk_core_sigma_S_m",
            "fishing_line_diameter_mm",
            "spacer_distance_mm",
            "irradiation_sigma_mm",
        ):
            if positive in parameters and float(parameters[positive]) <= 0:
                raise ValueError(f"{positive} must be positive")
        for nonnegative in ("baseline_rate_Hz_cm2", "noise_rate_Hz_cm2"):
            if nonnegative in parameters and float(parameters[nonnegative]) < 0:
                raise ValueError(f"{nonnegative} must be nonnegative")
        if {
            "irradiation_x_min_mm",
            "irradiation_x_max_mm",
        } <= set(parameters) and float(parameters["irradiation_x_max_mm"]) <= float(
            parameters["irradiation_x_min_mm"]
        ):
            raise ValueError(
                "irradiation_x_max_mm must be greater than irradiation_x_min_mm"
            )
        if RATE_COMPONENT_PARAMETERS <= set(parameters):
            expected_rate = float(parameters["baseline_rate_Hz_cm2"]) + float(
                parameters["noise_rate_Hz_cm2"]
            )
            if not np.isclose(
                float(parameters["rate_Hz_cm2"]),
                expected_rate,
                rtol=1e-12,
                atol=1e-15,
            ):
                raise ValueError(
                    "rate_Hz_cm2 must equal baseline_rate_Hz_cm2 + "
                    "noise_rate_Hz_cm2"
                )
        points.append(
            {
                "point_id": f"p{index:04d}",
                "parameters": parameters,
            }
        )
    return definition, points


def resolve_base_config(
    catalog_path: str | Path, definition: dict[str, Any]
) -> tuple[Path, dict]:
    catalog_path = Path(catalog_path)
    base_path = catalog_path.parent / definition.get("base_config", "default.json")
    return base_path, load_config(base_path)


def config_for_point(base_cfg: dict, parameters: dict[str, Any]) -> dict:
    cfg = deepcopy(base_cfg)
    for parameter, path in CONFIG_PARAMETER_PATHS.items():
        if parameter not in parameters:
            continue
        node = cfg
        for part in path[:-1]:
            node = node.setdefault(part, {})
        node[path[-1]] = parameters[parameter]
    if "spacer_distance_mm" in parameters:
        distance_mm = float(parameters["spacer_distance_mm"])
        half_distance_mm = 0.5 * distance_mm
        shape = str(parameters.get("spacer_shape", "fishing_line"))
        if shape == "fishing_line":
            spacer_radius_mm = 0.5 * float(
                cfg["temporal2d"]["fishing_line_diameter_mm"]
            )
        else:
            spacer_radius_mm = 0.5 * float(cfg["geometry"]["spacer_width_mm"])
        half_domain_mm = 0.5 * float(cfg["geometry"]["domain_mm"])
        if distance_mm <= 2.0 * spacer_radius_mm:
            raise ValueError("spacer_distance_mm must exceed the spacer diameter")
        if half_distance_mm + spacer_radius_mm >= half_domain_mm:
            raise ValueError("both spacers must fit completely inside the x domain")
        n_gaps = int(cfg["geometry"]["n_gaps"])
        cfg["geometry"]["spacer_center_offsets_mm_by_gap"] = [
            [-half_distance_mm, half_distance_mm] for _ in range(n_gaps)
        ]
    return cfg
