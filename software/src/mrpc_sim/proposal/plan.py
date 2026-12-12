from __future__ import annotations

"""Resolve proposal definitions into canonical simulation and run plans.

Physical coordinates, numerical policy, and primitive output requests are
resolved here. The outer workflow caller resolves only the optional post-run
analysis entry-point location; this module never imports or calls proposal-
specific analysis code.
"""

from copy import deepcopy
from dataclasses import dataclass, field, replace
from math import isfinite
from pathlib import Path
from types import MappingProxyType
from typing import Mapping
import warnings

from mrpc_sim.shared.phase_space import NumericalPolicy
from mrpc_sim.stage1_run.step_2_eqs_evolution.adaptive_time import AdaptiveTimeControl
from mrpc_sim.stage0_setup.mesh_policy import validate_mesh_configuration
from mrpc_sim.stage1_run.step_2_eqs_evolution.configuration_keys import stationary_settings
from mrpc_sim.stage1_run.step_2_eqs_evolution.numerical_policy import resolve_transient_newton_policy
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.shared.operations import OperationSchedule, operation_schedule_from_definition
from mrpc_sim.shared.recording import RecordingPolicy, outputs_from_definition
from mrpc_sim.shared.run_contracts import (
    EquilibriumStop, FixedTimeStop, PhaseSpaceRegion, StepCountStop, StopPolicy,
    WallClockStop,
)
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.proposal.expansion import (
    config_for_point,
    expand_proposal,
    load_proposal_catalog,
    resolve_setup_configs,
    validate_setup_variables,
)
from mrpc_sim.stage1_run.step_1_deposition.charge_closures import (
    charge_closure_scope_warnings,
)


@dataclass(frozen=True)
class ProposalPlan:
    """A proposal's resolved phase-space region and fixed experiments."""

    proposal_id: str
    region: PhaseSpaceRegion
    fixed_experiment_parameters: Mapping[str, Mapping[str, object]]
    numerical_policy: NumericalPolicy | Mapping[str, NumericalPolicy]
    stop_policy: StopPolicy
    recording_policy: RecordingPolicy = field(default_factory=RecordingPolicy.final_only)
    operation_schedule: OperationSchedule | Mapping[str, OperationSchedule] | None = None

@dataclass(frozen=True)
class ProposalSummary:
    """Proposal metadata without planning or executing physics."""

    proposal_id: str
    display_name: str
    description: str
    fixed_experiment_count: int



def list_proposal_summaries(
    catalog_path: str | Path,
) -> tuple[ProposalSummary, ...]:
    """List proposals and their fixed-experiment counts without building solvers."""

    catalog = load_proposal_catalog(Path(catalog_path))
    summaries = []
    for proposal_id, definition in catalog["proposals"].items():
        _, expanded = expand_proposal(catalog, proposal_id)
        summaries.append(
            ProposalSummary(
                proposal_id=str(proposal_id),
                display_name=str(definition.get("display_name", proposal_id)),
                description=str(definition.get("description", "")),
                fixed_experiment_count=len(expanded),
            )
        )
    return tuple(summaries)


def numerical_policy_from_config(cfg: dict, *, dimension: str = "2D") -> NumericalPolicy:
    """Extract numerical choices without promoting them to physical coordinates."""

    backend = backend_for_dimension(dimension)
    backend_policy = backend.numerical_policy(cfg)
    return NumericalPolicy(
        mesh=deepcopy(backend_policy["mesh"]),
        time_integration=deepcopy(backend_policy["time_integration"]),
        coupling={"mode": "implicit_newton"},
        solver=deepcopy(backend_policy["solver"]),
    )


def limit_proposal_plan_steps(plan: ProposalPlan, max_steps: int = 1) -> ProposalPlan:
    """Apply a generic accepted-step stopping limit to a proposal plan.

    Zero stores the initialized state without advancing the solver.
    """

    if isinstance(max_steps, bool) or int(max_steps) != max_steps or max_steps < 0:
        raise ValueError("stop-after-steps must be a non-negative integer")
    if isinstance(plan.stop_policy, FixedTimeStop):
        configured_horizon_s = plan.stop_policy.end_time_s
    elif isinstance(plan.stop_policy, (EquilibriumStop, WallClockStop)):
        configured_horizon_s = plan.stop_policy.max_time_s
    else:
        raise TypeError(f"unsupported stop policy {type(plan.stop_policy)!r}")
    recording_policy = replace(
        plan.recording_policy,
        snapshot_times_s=(),
    )
    return replace(
        plan,
        stop_policy=StepCountStop(int(max_steps), float(configured_horizon_s)),
        recording_policy=recording_policy,
    )


def limit_proposal_plan_wall_clock(
    plan: ProposalPlan, max_wall_time_s: float
) -> ProposalPlan:
    """Set a per-launch wall budget while preserving the physical safety horizon."""

    if isinstance(max_wall_time_s, bool) or not isfinite(max_wall_time_s) or max_wall_time_s <= 0.0:
        raise ValueError("stop-after-wall-seconds must be finite and positive")
    if isinstance(plan.stop_policy, FixedTimeStop):
        horizon_s = plan.stop_policy.end_time_s
        target_policy = plan.stop_policy
    elif isinstance(plan.stop_policy, WallClockStop):
        horizon_s = plan.stop_policy.max_time_s
        target_policy = plan.stop_policy.target_policy
    else:
        horizon_s = plan.stop_policy.max_time_s
        target_policy = plan.stop_policy
    if horizon_s <= 0.0:
        raise ValueError("wall-clock stopping requires a positive simulated-time horizon")
    return replace(
        plan,
        stop_policy=WallClockStop(
            max_wall_time_s=float(max_wall_time_s),
            max_time_s=float(horizon_s),
            target_policy=target_policy,
        ),
    )


def stop_policy_from_definition(definition: Mapping[str, object]) -> StopPolicy:
    """Resolve the proposal's explicit stopping rule.

    Definitions that only provide ``end_time_s`` retain their fixed-time
    behavior. A proposal may instead provide a ``stop`` mapping with fixed-time,
    equilibrium, or wall-clock semantics.
    """

    def numeric(value, field):
        if isinstance(value, bool):
            raise ValueError(f"{field} must be numeric")
        return float(value)

    raw = definition.get("stop")
    if raw is None:
        if "end_time_s" not in definition:
            raise ValueError("proposal needs end_time_s or an explicit stop block")
        return FixedTimeStop(numeric(definition["end_time_s"], "end_time_s"))
    if not isinstance(raw, Mapping):
        raise TypeError("proposal stop block must be a mapping")

    mode = str(raw.get("mode", "")).strip().lower()
    allowed_by_mode = {
        "fixed_time": {"mode", "end_time_s"},
        "equilibrium": {
            "mode", "residual_inf_A", "min_time_s", "max_time_s", "consecutive_steps",
            "current_density_atol_A_m3", "local_current_rtol",
            "surface_current_atol_A_m2", "stability_window_s", "stability_atol_V",
        },
        "wall_clock": {"mode", "max_wall_time_s", "max_time_s"},
    }
    if mode in allowed_by_mode:
        unknown = set(raw) - allowed_by_mode[mode]
        if unknown:
            raise ValueError(f"unknown {mode} stop keys: {sorted(unknown)}")
    if mode == "fixed_time":
        if "end_time_s" in raw:
            end_time_s = raw["end_time_s"]
        elif "end_time_s" in definition:
            end_time_s = definition["end_time_s"]
        else:
            raise ValueError("fixed_time stop needs end_time_s")
        return FixedTimeStop(numeric(end_time_s, "end_time_s"))

    if mode == "equilibrium":
        defaults = EquilibriumStop()
        return EquilibriumStop(
            residual_inf_A=numeric(raw.get("residual_inf_A", defaults.residual_inf_A), "residual_inf_A"),
            min_time_s=numeric(raw.get("min_time_s", defaults.min_time_s), "min_time_s"),
            max_time_s=numeric(raw.get("max_time_s", defaults.max_time_s), "max_time_s"),
            consecutive_steps=raw.get("consecutive_steps", defaults.consecutive_steps),
            current_density_atol_A_m3=(
                numeric(raw["current_density_atol_A_m3"], "current_density_atol_A_m3")
                if raw.get("current_density_atol_A_m3") is not None else None
            ),
            local_current_rtol=numeric(raw.get("local_current_rtol", defaults.local_current_rtol), "local_current_rtol"),
            stability_window_s=(
                numeric(raw["stability_window_s"], "stability_window_s")
                if raw.get("stability_window_s") is not None else None
            ),
            stability_atol_V=(
                numeric(raw["stability_atol_V"], "stability_atol_V")
                if raw.get("stability_atol_V") is not None else None
            ),
            surface_current_atol_A_m2=(
                numeric(raw["surface_current_atol_A_m2"], "surface_current_atol_A_m2")
                if raw.get("surface_current_atol_A_m2") is not None else None
            ),
        )

    if mode == "wall_clock":
        if "max_wall_time_s" not in raw:
            raise ValueError("wall_clock stop needs max_wall_time_s")
        max_time_s = numeric(raw.get("max_time_s", definition.get("end_time_s", 1e6)), "max_time_s")
        return WallClockStop(
            max_wall_time_s=numeric(raw["max_wall_time_s"], "max_wall_time_s"),
            max_time_s=max_time_s,
        )

    raise ValueError(
        "proposal stop mode must be 'fixed_time', 'equilibrium', or 'wall_clock'"
    )


def build_proposal_plan(
    catalog_path: str | Path,
    proposal_id: str,
    *,
    abstract_experiment_ids: set[str] | None = None,
    dimensions: set[str] | None = None,
) -> ProposalPlan:
    """Resolve one proposal into its independent fixed experiments.

    Each point is a fixed experiment: a resolved physical setup and physical
    program paired with a computational setup and dimension. Numerical policy
    remains independently available for execution planning.
    """

    catalog_path = Path(catalog_path)
    catalog = load_proposal_catalog(catalog_path)
    definition, expanded = expand_proposal(
        catalog, proposal_id, abstract_experiment_ids=abstract_experiment_ids
    )
    if dimensions is not None:
        normalized_dimensions = {str(value).upper() for value in dimensions}
        invalid_dimensions = normalized_dimensions - {"2D", "3D"}
        if invalid_dimensions:
            raise ValueError("dimensions must contain only 2D and/or 3D")
        expanded = [
            entry for entry in expanded
            if str(entry.get("computational_dimension", "2D")).upper()
            in normalized_dimensions
        ]
        if not expanded:
            raise ValueError(
                f"proposal {proposal_id!r} has no fixed experiments in "
                + ", ".join(sorted(normalized_dimensions))
            )
    dimensions_by_point = {
        str(entry["point_id"]): str(
            entry.get("computational_dimension", definition.get("dimension", "2D"))
        ).strip().upper()
        for entry in expanded
    }
    dimensions = set(dimensions_by_point.values())
    dimension = next(iter(dimensions)) if len(dimensions) == 1 else "mixed"
    # Resolve early, so unsupported dimensions are rejected before any points
    # or output directories are created.
    for selected_dimension in dimensions:
        backend_for_dimension(selected_dimension)
    setup_definitions = definition["abstract_experiments"]
    proposal_dir = Path(
        catalog.get("proposal_dir_by_id", {}).get(proposal_id, catalog_path.parent)
    )
    physical_paths: dict[str, Path] = {}
    computational_paths: dict[str, Path] = {}
    numerical_policies: dict[str, NumericalPolicy] = {}
    recording_policy = outputs_from_definition(
        definition.get("outputs")
    ).recording_policy()
    stop_policy = stop_policy_from_definition(definition)
    default_program = definition.get("physical_program")
    operation_schedules: dict[str, OperationSchedule] = {}
    experiment_manifest: dict[str, dict[str, object]] = {}
    inheritance_by_experiment: dict[str, dict[str, object]] = {}
    closure_scope_warnings: set[str] = set()

    points = []
    coordinates: dict[str, Mapping[str, object]] = {}
    for entry in expanded:
        point_id = str(entry["point_id"])
        point_dimension = dimensions_by_point[point_id]
        abstract_experiment_id = str(
            entry.get("abstract_experiment_id", entry.get("setup_id", "default"))
        )
        setup_label = str(entry.get("setup_id", abstract_experiment_id))
        setup_definition = setup_definitions.get(abstract_experiment_id, {})
        config_definition = dict(definition)
        for key in ("physical_setup", "computational_setup"):
            if key in setup_definition:
                config_definition[key] = setup_definition[key]
        setup_provenance = {}
        physical_path, computational_path, cfg, _ = resolve_setup_configs(
            proposal_dir, config_definition, setup_provenance=setup_provenance
        )
        previous = inheritance_by_experiment.setdefault(abstract_experiment_id, setup_provenance)
        if previous != setup_provenance:
            raise ValueError(f"proposal {proposal_id!r}, point {point_id!r}: setup sources changed during planning")
        varied_parameters = set(definition.get("axes", {}))
        varied_parameters.update(setup_definition.get("axes", {}))
        varied_parameters.difference_update(setup_definition.get("fixed", {}))
        parameters = deepcopy(dict(entry["parameters"]))
        variable_paths = validate_setup_variables(
            physical_path,
            cfg,
            computational_setup_path=computational_path,
            setup_provenance=setup_provenance,
            varied_parameters=varied_parameters,
            parameters=parameters,
        )
        physical_paths[abstract_experiment_id] = physical_path
        computational_paths[abstract_experiment_id] = computational_path
        cfg = config_for_point(cfg, parameters, variable_paths=variable_paths)
        point_numerical_policy = numerical_policy_from_config(
            cfg, dimension=point_dimension
        )
        try:
            validate_mesh_configuration(cfg, point_dimension)
            AdaptiveTimeControl.from_mapping(point_numerical_policy.time_integration)
            temporal_key = f"temporal{point_dimension.lower()}"
            resolve_transient_newton_policy(cfg, temporal_key)
            stationary_settings(cfg, temporal_key)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"proposal {proposal_id!r}, point {point_id!r}: {error}"
            ) from error
        numerical_policies[point_id] = point_numerical_policy
        closure_scope_warnings.update(charge_closure_scope_warnings(cfg))
        if (
            "dimension" in parameters
            and point_dimension == "2D"
            and isinstance(cfg.get("world3d"), dict)
            and not isinstance(cfg.get("geometry_slice_2d"), dict)
        ):
            raise ValueError(
                "A 2D realization of a 3D setup needs geometry_slice_2d; "
                "define theta_deg and b_mm (or a supported legacy slice) in the computational setup."
            )
        program = deepcopy(cfg.get("physical_program", default_program))
        computational_stopping = cfg.get("stopping", {})
        if computational_stopping:
            if not isinstance(program, dict):
                raise ValueError(
                    "computational stopping rules need a physical program definition"
                )
            stop_after_hv_off = computational_stopping.get(
                "after_hv_off_equilibrium"
            )
            if stop_after_hv_off is not None:
                program["equilibrium_stop_after_hv_off"] = deepcopy(
                    stop_after_hv_off
                )
        point_schedule = operation_schedule_from_definition(program)
        if point_schedule is not None:
            horizon_s = (
                stop_policy.end_time_s
                if isinstance(stop_policy, FixedTimeStop)
                else stop_policy.max_time_s
            )
            point_schedule.validate_horizon(horizon_s)
            operation_schedules[point_id] = point_schedule
        physical_variables = set(setup_provenance["physical"]["variable_targets"])
        computational_variables = set(setup_provenance["computational"]["variable_targets"])
        experiment_manifest[point_id] = {
            "fixed_experiment_id": point_id,
            "abstract_experiment_id": abstract_experiment_id,
            "setup_label": setup_label,
            "computational_dimension": point_dimension,
            "physical_setup": str(physical_path),
            "computational_setup": str(computational_path),
            "physical_variables": {
                key: parameters[key] for key in sorted(physical_variables) if key in parameters
            },
            "computational_variables": {
                key: parameters[key] for key in sorted(computational_variables) if key in parameters
            },
            "physical_program": deepcopy(cfg.get("physical_program")),
            "computational_stopping": deepcopy(cfg.get("stopping", {})),
        }
        points.append(
            WorldRPCSpec(
                cfg=cfg,
                point_id=point_id,
                label=f"{proposal_id}/{point_id}",
                rho_ohm_cm=float(parameters["rho_ohm_cm"]),
                rate_hz_cm2=float(parameters["rate_Hz_cm2"]),
                layout=str(parameters["layout"]),
                spacer_shape=str(parameters["spacer_shape"]),
                dimension=point_dimension,
            )
        )
        resolved_coordinates = dict(parameters)
        if "setup_id" in entry:
            resolved_coordinates["setup_id"] = setup_label
        coordinates[point_id] = MappingProxyType(resolved_coordinates)

    if not numerical_policies:
        raise ValueError(f"proposal {proposal_id!r} resolved no numerical policy")
    for message in sorted(closure_scope_warnings):
        warnings.warn(f"proposal {proposal_id}: {message}", RuntimeWarning, stacklevel=2)
    first_policy = next(iter(numerical_policies.values()))
    numerical_policy: NumericalPolicy | Mapping[str, NumericalPolicy]
    if all(value == first_policy for value in numerical_policies.values()):
        numerical_policy = first_policy
    else:
        numerical_policy = MappingProxyType(numerical_policies)
    region = PhaseSpaceRegion(
        region_id=proposal_id,
        points=tuple(points),
        metadata=MappingProxyType(
            {
                "display_name": definition.get("display_name", proposal_id),
                "description": definition.get("description", ""),
                "proposal_id": proposal_id,
                "post_analysis": definition.get("post_analysis"),
                "physical_model_scope_warnings": tuple(
                    sorted(closure_scope_warnings)
                ),
                "dimension": dimension,
                "dimensions_by_point": dimensions_by_point,
                "abstract_experiments": {
                    abstract_id: {
                        "display_name": setup.get("display_name", abstract_id),
                        "setup_label": setup.get("setup_label", abstract_id),
                        "computational_dimension": setup.get(
                            "computational_dimension", dimension
                        ),
                        "physical_setup": str(physical_paths[abstract_id]),
                        "setup_inheritance": inheritance_by_experiment[abstract_id],
                        "computational_setup": (
                            str(computational_paths[abstract_id])
                            if abstract_id in computational_paths
                            else None
                        ),
                    }
                    for abstract_id, setup in setup_definitions.items()
                },
                "fixed_experiments": experiment_manifest,
            }
        ),
    )
    return ProposalPlan(
        proposal_id=proposal_id,
        region=region,
        fixed_experiment_parameters=MappingProxyType(coordinates),
        numerical_policy=numerical_policy,
        stop_policy=stop_policy,
        recording_policy=recording_policy,
        operation_schedule=(
            operation_schedules if len(expanded) > 1
            else next(iter(operation_schedules.values())) if operation_schedules
            else None
        ),
    )


