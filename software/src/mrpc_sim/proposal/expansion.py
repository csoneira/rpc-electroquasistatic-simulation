from __future__ import annotations

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from typing import Any

import numpy as np

from mrpc_sim.stage0_setup.geometry_dimensions import fishing_line_diameter_mm
from mrpc_sim.shared.store_paths import safe_component
from mrpc_sim.shared.strict_json import load_strict_json
from mrpc_sim.shared.config import (
    load_config, load_config_pair, load_config_pair_with_sources, load_setup_variables,
)
from mrpc_sim.stage1_run.step_1_deposition.charge_closures import load_charge_closure_registry
from mrpc_sim.stage1_run.step_1_deposition.irradiation import IRRADIATION_PROFILES
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS


CONFIG_PARAMETER_PATHS = {
    "gap_mm": ("geometry", "gap_mm"),
    "glass_thickness_mm": ("geometry", "glass_thickness_mm"),
    # Preferred proposal variable name. In the x-z model this is the lateral width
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
        "geometry",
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
    "domain_x0_mm": ("domain", "x0_mm"),
    "domain_y0_mm": ("domain", "y0_mm"),
    "domain_z0_mm": ("domain", "z0_mm"),
    "domain_delta_x_mm": ("domain", "delta_x_mm"),
    "domain_delta_y_mm": ("domain", "delta_y_mm"),
    "domain_delta_z_mm": ("domain", "delta_z_mm"),
    "slice_theta_deg": ("geometry_slice_2d", "theta_deg"),
    "slice_b_mm": ("geometry_slice_2d", "b_mm"),
}
COMPUTATIONAL_DOMAIN_PARAMETERS = {
    "domain_x0_mm", "domain_y0_mm", "domain_z0_mm",
    "domain_delta_x_mm", "domain_delta_y_mm", "domain_delta_z_mm",
}
DIMENSION_PARAMETER = "dimension"
GEOMETRY_SLICE_PARAMETERS = {"slice_theta_deg", "slice_b_mm"}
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
    OPERATING_PARAMETERS
    | AUXILIARY_PARAMETERS
    | set(CONFIG_PARAMETER_PATHS)
    | {DIMENSION_PARAMETER}
)
REQUIRED_PARAMETERS = OPERATING_PARAMETERS | {
    "gap_mm",
    "glass_thickness_mm",
    "voltage_per_gap_V",
}


def load_proposal_catalog(path: str | Path) -> dict[str, Any]:
    """Load active proposal definitions from the proposal directory."""
    proposal_root = Path(path).resolve()
    if not proposal_root.is_dir():
        raise ValueError(f"proposal root must be a directory: {proposal_root}")
    proposal_paths = sorted(proposal_root.glob("*/proposal.json"))
    if not proposal_paths:
        raise ValueError(f"No proposal files found under {proposal_root}")

    proposals: dict[str, Any] = {}
    proposal_dir_by_id: dict[str, str] = {}
    for proposal_path in proposal_paths:
        proposal = load_strict_json(proposal_path)
        if not isinstance(proposal, dict):
            raise ValueError(f"Proposal root must be an object: {proposal_path}")
        status = proposal.get("status", "active")
        if status == "draft":
            continue
        if status != "active":
            raise ValueError(f"Proposal status must be 'active' or 'draft': {proposal_path}")
        proposal_id = proposal.get("proposal_id")
        safe_component(proposal_id, "proposal_id")
        if proposal_id in proposals:
            raise ValueError(f"Duplicate proposal_id '{proposal_id}' in {proposal_path}")
        if proposal.get("version") != 1:
            raise ValueError(f"Proposal version must be 1: {proposal_path}")
        experiments = proposal.get("abstract_experiments")
        if not isinstance(experiments, dict) or not experiments:
            raise ValueError(
                f"Proposal file needs a non-empty abstract_experiments object: {proposal_path}"
            )
        proposals[proposal_id] = proposal
        proposal_dir_by_id[proposal_id] = str(proposal_path.parent.resolve())

    if not proposals:
        raise ValueError(f"No active proposals found under {proposal_root}")
    return {
        "version": 1,
        "proposals": proposals,
        "proposal_dir_by_id": proposal_dir_by_id,
    }


def _expand_fixed_experiment_space(
    definition: dict[str, Any], proposal_id: str
) -> list[dict]:
    fixed = definition.get("fixed", {})
    axes = definition.get("axes", {})
    coupled = definition.get("coupled_axes", {})
    if (
        not isinstance(fixed, dict)
        or not isinstance(axes, dict)
        or not isinstance(coupled, dict)
    ):
        raise ValueError(
            f"Proposal '{proposal_id}' needs fixed/axes/coupled_axes objects."
        )
    groups = (set(fixed), set(axes), set(coupled))
    overlap = (groups[0] & groups[1]) | (groups[0] & groups[2]) | (
        groups[1] & groups[2]
    )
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
        or diameter_alias_conflict
        or empty
        or coupled_empty
        or len(coupled_lengths) > 1
    ):
        details = []
        if overlap:
            details.append(f"fixed/axes/coupled overlap: {sorted(overlap)}")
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
        raise ValueError(
            f"Invalid proposal '{proposal_id}' ({'; '.join(details)})."
        )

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
            raise ValueError(
                f"Proposal '{proposal_id}' fixed experiment is missing {sorted(missing)}."
            )
        if parameters["layout"] not in {"aligned", "staggered"}:
            raise ValueError("layout must be aligned or staggered")
        if parameters["spacer_shape"] not in {"disk", "fishing_line"}:
            raise ValueError("spacer_shape must be disk or fishing_line")
        if "dimension" in parameters and str(parameters["dimension"]).upper() not in {"2D", "3D"}:
            raise ValueError("dimension must be 2D or 3D")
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
        if "deposited_charge_model" in parameters:
            charge_model = str(parameters["deposited_charge_model"])
            known_closures = set(CHARGE_MODELS) | set(load_charge_closure_registry())
        else:
            charge_model = ""
            known_closures = set()
        if charge_model and charge_model not in known_closures:
            choices = ", ".join(sorted(known_closures))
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
        for nonnegative in (
            "rate_Hz_cm2",
            "baseline_rate_Hz_cm2",
            "noise_rate_Hz_cm2",
        ):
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
    return points


def _expand_abstract_experiments(
    proposal_id: str, definition: dict[str, Any]
) -> tuple[dict, list[dict]]:
    """Expand one proposal's physical/computational setups into fixed experiments."""
    abstract_experiments = definition["abstract_experiments"]
    if not isinstance(abstract_experiments, dict) or not abstract_experiments:
        raise ValueError(
            f"Proposal '{proposal_id}' abstract_experiments must be a non-empty object"
        )

    shared = {key: value for key, value in definition.items() if key != "abstract_experiments"}
    expanded_points: list[dict] = []
    for setup_id, setup in abstract_experiments.items():
        safe_component(setup_id, "abstract experiment ID")
        if not isinstance(setup, dict):
            raise TypeError(
                f"abstract experiment {setup_id!r} in proposal {proposal_id!r} must be an object"
            )
        unknown = set(setup) - {
            "display_name",
            "description",
            "physical_setup",
            "computational_setup",
            "physical_program",
            "computational_dimension",
            "fixed",
            "axes",
            "coupled_axes",
            "setup_label",
        }
        if unknown:
            raise ValueError(
                f"unknown keys in setup {setup_id!r}: {sorted(unknown)}"
            )

        merged = dict(shared)
        for key in ("fixed", "axes", "coupled_axes"):
            values = dict(shared.get(key, {}))
            setup_values = setup.get(key, {})
            if not isinstance(setup_values, dict):
                raise TypeError(
                    f"abstract experiment {setup_id!r} {key} must be an object"
                )
            values.update(setup_values)
            merged[key] = values
        # Setup-level values replace the corresponding shared definition.
        setup_fixed = set(setup.get("fixed", {}))
        setup_axes = set(setup.get("axes", {}))
        setup_coupled = set(setup.get("coupled_axes", {}))
        merged["fixed"] = {
            name: value
            for name, value in merged["fixed"].items()
            if name not in setup_axes | setup_coupled
        }
        for key in ("axes", "coupled_axes"):
            merged[key] = {
                name: values
                for name, values in merged[key].items()
                if name not in setup_fixed
                and not (key == "axes" and name in setup_coupled)
                and not (key == "coupled_axes" and name in setup_axes)
            }
        for key in (
            "physical_setup", "computational_setup", "physical_program",
            "computational_dimension",
        ):
            if key in setup:
                merged[key] = setup[key]

        points = _expand_fixed_experiment_space(merged, proposal_id)
        for point in points:
            point["point_id"] = f"{setup_id}__{point['point_id']}"
            point["setup_id"] = str(setup.get("setup_label", setup_id))
            point["abstract_experiment_id"] = str(setup_id)
            point["computational_dimension"] = str(
                point["parameters"].get(
                    "dimension",
                    setup.get("computational_dimension", merged.get("dimension", "2D")),
                )
            ).upper()
            point["setup_display_name"] = str(
                setup.get("display_name", setup_id)
            )
            expanded_points.append(point)

    return definition, expanded_points


def expand_proposal(
    catalog: dict[str, Any],
    proposal_id: str,
    abstract_experiment_ids: set[str] | None = None,
) -> tuple[dict, list[dict]]:
    """Resolve one proposal into fixed experiments across its abstract experiments."""
    proposals = catalog["proposals"]
    try:
        proposal = proposals[proposal_id]
    except KeyError as exc:
        raise ValueError(
            f"Unknown proposal {proposal_id!r}. Available proposals: "
            + ", ".join(sorted(proposals))
        ) from exc
    if abstract_experiment_ids is not None:
        configured = proposal["abstract_experiments"]
        unknown = set(abstract_experiment_ids) - set(configured)
        if unknown:
            raise ValueError("unknown abstract experiment(s): " + ", ".join(sorted(unknown)))
        if not abstract_experiment_ids:
            raise ValueError("select at least one abstract experiment")
        proposal = dict(proposal)
        proposal["abstract_experiments"] = {
            key: value for key, value in configured.items()
            if key in abstract_experiment_ids
        }
    return _expand_abstract_experiments(proposal_id, proposal)


def resolve_setup_configs(
    proposal_dir: str | Path, definition: dict[str, Any], *,
    setup_provenance: dict[str, Any] | None = None,
) -> tuple[Path, Path, dict[str, Any], dict[str, Any]]:
    """Load the physical and computational setup that define an experiment."""
    proposal_dir = Path(proposal_dir)
    if proposal_dir.is_file():
        raise ValueError("setup paths must be resolved relative to a proposal directory")
    physical_ref = definition.get("physical_setup")
    computational_ref = definition.get("computational_setup")
    if not isinstance(physical_ref, str) or not physical_ref.strip():
        raise ValueError("abstract experiment needs a non-empty physical_setup path")
    if not isinstance(computational_ref, str) or not computational_ref.strip():
        raise ValueError("abstract experiment needs a non-empty computational_setup path")
    proposal_dir = proposal_dir.resolve()
    allowed_roots = [proposal_dir]
    allowed_roots.extend(parent for parent in proposal_dir.parents if parent.name == "configs")
    physical_path = (proposal_dir / physical_ref).resolve()
    computational_path = (proposal_dir / computational_ref).resolve()
    for setup_path in (physical_path, computational_path):
        if not any(setup_path.is_relative_to(root) for root in allowed_roots):
            raise ValueError(
                "abstract-experiment setup paths must stay inside the proposal or configs/shared"
            )
    if setup_provenance is not None:
        cfg, computational, provenance = load_config_pair_with_sources(
            physical_path, computational_path
        )
        setup_provenance.update(provenance)
        return physical_path, computational_path, cfg, computational
    return (
        physical_path,
        computational_path,
        load_config_pair(physical_path, computational_path),
        load_config(computational_path),
    )


def config_for_point(
    base_cfg: dict,
    parameters: dict[str, Any],
    *,
    variable_paths: dict[str, str] | None = None,
) -> dict:
    cfg = deepcopy(base_cfg)
    paths = dict(CONFIG_PARAMETER_PATHS)
    for parameter, target in (variable_paths or {}).items():
        if target.startswith("@point."):
            continue
        paths[parameter] = tuple(target.split("."))
    for parameter, path in paths.items():
        if parameter not in parameters:
            continue
        node = cfg
        parts = list(path)
        for part in parts[:-1]:
            if isinstance(node, list):
                node = node[int(part)]
            elif isinstance(node, dict):
                if node.get(part) is None:
                    node[part] = {}
                node = node.setdefault(part, {})
            else:
                raise ValueError(f"cannot traverse config path {'.'.join(parts)!r}")
        final = parts[-1]
        if isinstance(node, list):
            node[int(final)] = parameters[parameter]
        elif isinstance(node, dict):
            node[final] = parameters[parameter]
        else:
            raise ValueError(f"cannot set config path {'.'.join(parts)!r}")
    if "spacer_distance_mm" in parameters:
        distance_mm = float(parameters["spacer_distance_mm"])
        half_distance_mm = 0.5 * distance_mm
        shape = str(parameters.get("spacer_shape", "fishing_line"))
        if shape == "fishing_line":
            spacer_radius_mm = 0.5 * fishing_line_diameter_mm(cfg)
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


def validate_setup_variables(
    physical_setup_path: str | Path,
    cfg: dict[str, Any],
    *,
    computational_setup_path: str | Path | None = None,
    setup_provenance: dict[str, Any] | None = None,
    varied_parameters: set[str],
    parameters: dict[str, Any],
) -> dict[str, str]:
    """Require varied setup properties to be declared and explicitly null."""

    if setup_provenance is not None:
        physical_variables = setup_provenance["physical"]["variable_targets"]
        computational_variables = setup_provenance["computational"]["variable_targets"]
    else:
        physical_variables = load_setup_variables(physical_setup_path)
        computational_variables = (
            load_setup_variables(computational_setup_path)
            if computational_setup_path is not None
            else {}
        )
    overlap = set(physical_variables) & set(computational_variables)
    if overlap:
        raise ValueError(f"variables declared in both setup domains: {sorted(overlap)}")
    variables = {**physical_variables, **computational_variables}
    unsupported = set(parameters) - SUPPORTED_PARAMETERS - set(variables)
    if unsupported:
        raise ValueError(
            f"parameters {sorted(unsupported)} are neither supported built-in "
            "coordinates nor declared by either paired setup"
        )
    undeclared = (
        varied_parameters
        - set(variables)
        - COMPUTATIONAL_DOMAIN_PARAMETERS
        - GEOMETRY_SLICE_PARAMETERS
        - {DIMENSION_PARAMETER}
    )
    if undeclared:
        raise ValueError(
            f"varied parameters {sorted(undeclared)} are not declared by either paired setup"
        )
    unresolved = set(variables) - set(parameters)
    if unresolved:
        raise ValueError(
            f"setup variables {sorted(unresolved)} have no fixed value or varied parameter "
            f"in the proposal using {physical_setup_path}"
        )
    for name, target in variables.items():
        if target.startswith("@point."):
            if target.removeprefix("@point.") not in {
                "layout",
                "rate_Hz_cm2",
                "rho_ohm_cm",
                "spacer_shape",
            }:
                raise ValueError(
                    f"setup variable {name!r} has unsupported point target {target!r}"
                )
            continue
        node: Any = cfg
        for part in target.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            elif isinstance(node, list):
                try:
                    node = node[int(part)]
                except (ValueError, IndexError) as exc:
                    raise ValueError(
                        f"setup variable {name!r} targets missing property {target!r} "
                        "in the paired setup configuration"
                    ) from exc
            else:
                raise ValueError(
                    f"setup variable {name!r} targets missing property {target!r} "
                    "in the paired setup configuration"
                )
        if node is not None:
            raise ValueError(
                f"setup variable {name!r} must be explicitly undetermined (null) "
                f"at {target!r} in the paired setup configuration"
            )
    return variables
