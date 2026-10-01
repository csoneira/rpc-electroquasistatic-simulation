from __future__ import annotations

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from typing import Any

from .config import load_config


CONFIG_PARAMETER_PATHS = {
    "gap_mm": ("geometry", "gap_mm"),
    "glass_thickness_mm": ("geometry", "glass_thickness_mm"),
    "spacer_width_mm": ("geometry", "spacer_width_mm"),
    "voltage_per_gap_V": ("electrical", "voltage_per_gap_V"),
    "epsilon_r_glass": ("electrical", "epsilon_r_glass"),
    "epsilon_r_spacer": ("electrical", "epsilon_r_spacer"),
    "epsilon_r_gas": ("electrical", "epsilon_r_gas"),
    "fishing_line_diameter_mm": (
        "temporal2d",
        "fishing_line_diameter_mm",
    ),
}
OPERATING_PARAMETERS = {
    "rate_Hz_cm2",
    "rho_ohm_cm",
    "layout",
    "spacer_shape",
}
SUPPORTED_PARAMETERS = OPERATING_PARAMETERS | set(CONFIG_PARAMETER_PATHS)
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
    if not isinstance(fixed, dict) or not isinstance(axes, dict) or not axes:
        raise ValueError(f"Scan '{label}' needs fixed and non-empty axes objects.")
    overlap = set(fixed) & set(axes)
    unknown = (set(fixed) | set(axes)) - SUPPORTED_PARAMETERS
    empty = [name for name, values in axes.items() if not isinstance(values, list) or not values]
    if overlap or unknown or empty:
        details = []
        if overlap:
            details.append(f"fixed/axes overlap: {sorted(overlap)}")
        if unknown:
            details.append(f"unsupported: {sorted(unknown)}")
        if empty:
            details.append(f"empty/non-list axes: {sorted(empty)}")
        raise ValueError(f"Invalid scan '{label}' ({'; '.join(details)}).")

    names = list(axes)
    points = []
    for index, values in enumerate(product(*(axes[name] for name in names)), start=1):
        parameters = dict(fixed)
        parameters.update(dict(zip(names, values)))
        missing = REQUIRED_PARAMETERS - set(parameters)
        if missing:
            raise ValueError(f"Scan '{label}' point is missing {sorted(missing)}.")
        if parameters["layout"] not in {"aligned", "staggered"}:
            raise ValueError("layout must be aligned or staggered")
        if parameters["spacer_shape"] not in {"disk", "fishing_line"}:
            raise ValueError("spacer_shape must be disk or fishing_line")
        for positive in (
            "rate_Hz_cm2",
            "rho_ohm_cm",
            "gap_mm",
            "glass_thickness_mm",
            "voltage_per_gap_V",
        ):
            if float(parameters[positive]) <= 0:
                raise ValueError(f"{positive} must be positive")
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
            node = node[part]
        node[path[-1]] = parameters[parameter]
    return cfg
