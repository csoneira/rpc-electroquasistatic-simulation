from __future__ import annotations

"""Post-run derivation of field, deposition, and electrical diagnostics.

The simulation store persists the potential and spatial/material inputs. This
module rebuilds the static EQS model from the point manifest, evaluates the
saved potential states, and writes analysis products outside the raw point
store. It never advances the transient solver.
"""

import json
from pathlib import Path
from typing import Any
import warnings

import numpy as np

from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.atomic_json import atomic_write_json
from mrpc_sim.shared.execution_identity import verify_point_parent_region, verify_region_point_identity
from mrpc_sim.shared.store_paths import managed_path, region_point_ids
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    stationary_residual_inf_A,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from .charge_closure_report import write_point_charge_closure_product
from .operating_state import final_scales, history_scales, restore_scales
from .electrode_currents import terminal_groups
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian_edge_balance
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TerminalReactionOperator
from .metrics import _source_weights
from .provenance import analysis_implementation_digest
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState


DERIVED_SCHEMA_VERSION = 7
DERIVED_STATE_KEYS = frozenset(
    {
        "gap_effective_fields_V_m",
        "active_source_area_m2",
        "gap_current_density_A_cm2",
        "deposition_current_A",
        "receiver_current_A",
        "receiver_area_m2",
        "receiver_nodes",
        "element_Ex_V_m",
        "element_Ey_V_m",
        "element_Ez_V_m",
        "element_E_magnitude_V_m",
    }
)


def _jsonable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


def point_analysis_directory(point_directory: str | Path) -> Path:
    point_directory = Path(point_directory).resolve()
    run_directory = point_directory.parent.parent
    return run_directory / "analysis" / "common" / "points" / point_directory.name


def _spec_from_manifest(manifest: dict[str, Any]) -> WorldRPCSpec:
    point = manifest["point"]
    return WorldRPCSpec(
        cfg=dict(point["cfg"]),
        point_id=str(point["point_id"]),
        label=str(point["label"]),
        rho_ohm_cm=float(point["rho_ohm_cm"]),
        rate_hz_cm2=float(point["rate_hz_cm2"]),
        layout=str(point["layout"]),
        spacer_shape=str(point["spacer_shape"]),
        dimension=str(point["dimension"]),
    )


def _electrical_diagnostics(
    model, potential_V, dimension: str, deposition
) -> dict[str, float]:
    split = isinstance(potential_V, SplitVoltageState)
    V = potential_V.rounded_potential_V() if split else np.asarray(potential_V, dtype=float)
    if V.shape != (model.N,) or np.any(~np.isfinite(V)):
        raise ValueError("stored potential has incompatible shape or non-finite values")
    # Stationary reaction excludes displacement current. A transient terminal
    # current requires the actual accepted substep states (or integrated charge).
    reaction_vector = (
        laplacian_edge_balance(model.G, potential_V.reference_V, potential_V.correction_V)
        if split else laplacian_edge_balance(model.G, V)
    ) - deposition.current_A
    edge_residual = float(np.max(np.abs(reaction_vector[model.free_idx]), initial=0.0))
    residual = edge_residual if split else stationary_residual_inf_A(model, V)
    operator = TerminalReactionOperator(model)
    cond, dep = operator.stationary_terms(
        potential_V, deposition_current_A=deposition.current_A
    )
    grouped_reaction = cond - dep
    if dimension == "2D":
        gap_j = np.asarray(deposition.gap_current_density_A_cm2, dtype=float)
        gap_currents = np.sum(
            gap_j * 1.0e4 * model.deposition_geometry.patch_area_m2, axis=1
        )
        terminal_groups(model)
        bottom_A, top_A = (float(grouped_reaction[operator.levels == level].sum())
                           for level in np.unique(operator.levels))
        gap_scale = max(float(np.max(np.abs(gap_currents))), 1e-30)
        electrode_scale = max(abs(bottom_A), abs(top_A), 1e-30)
        mean_gap_abs_A = max(float(np.mean(np.abs(gap_currents))), 1e-30)
        return {
            "stationary_residual_inf_A": residual,
            "stationary_edge_residual_inf_A": edge_residual,
            "stationary_edge_residual_rel_gap_current": edge_residual / gap_scale,
            "stationary_residual_rel_gap_current": residual / gap_scale,
            "net_deposition_current_A": float(np.sum(deposition.current_A)),
            "bottom_electrode_current_A_per_m_depth": abs(bottom_A),
            "top_electrode_current_A_per_m_depth": abs(top_A),
            "electrode_balance_rel": abs(bottom_A + top_A) / electrode_scale,
            "gap_current_spread_rel": float(
                (np.max(gap_currents) - np.min(gap_currents)) / mean_gap_abs_A
            ),
        }
    reaction = reaction_vector[model.fixed_idx]
    return {
        "stationary_residual_inf_A": residual,
        "stationary_edge_residual_inf_A": edge_residual,
        "net_deposition_current_A": float(np.sum(deposition.current_A)),
        "absolute_boundary_reaction_current_A": float(np.sum(np.abs(reaction))),
        "absolute_terminal_group_reaction_current_A": float(np.sum(np.abs(grouped_reaction))),
        "net_boundary_reaction_current_A": float(np.sum(grouped_reaction)),
    }


def _evaluate_state(model, potential_V, dimension: str):
    split = isinstance(potential_V, SplitVoltageState)
    if split:
        solver = SplitEQSSolver(model)
        shape = (model.n_gaps, model.nx) if dimension == "2D" else (model.n_gaps, model.ny, model.nx)
        gap_fields = solver.fields(potential_V).reshape(shape)
        deposition = model.deposition_from_gap_fields(gap_fields)
        ref_fields = model.field_elements(potential_V.reference_V)
        corr_fields = model.field_elements(potential_V.correction_V)
        components = tuple(a + b for a, b in zip(ref_fields[:-1], corr_fields[:-1]))
        fields = (*components, np.sqrt(sum(a*a for a in components)))
    else:
        V = np.asarray(potential_V, dtype=float)
        gap_fields = model.gap_effective_fields(V)
        deposition = model.deposition_result(V)
        fields = model.field_elements(V)
    arrays = {
        "gap_effective_fields_V_m": np.asarray(gap_fields, dtype=float),
        "gap_current_density_A_cm2": np.asarray(
            deposition.gap_current_density_A_cm2, dtype=float
        ),
        "deposition_current_A": np.asarray(deposition.current_A, dtype=float),
        "receiver_current_A": np.asarray(deposition.receiver_current_A, dtype=float),
        "receiver_area_m2": np.asarray(
            deposition.kernel.receiver_area_m2, dtype=float
        ),
        "receiver_nodes": np.asarray(deposition.kernel.receiver_nodes, dtype=int),
    }
    arrays["active_source_area_m2"] = _source_weights(
        model, arrays["gap_effective_fields_V_m"].shape
    )
    if dimension == "2D":
        ex, ez, emag = fields
        arrays.update(
            element_Ex_V_m=np.asarray(ex, dtype=float),
            element_Ez_V_m=np.asarray(ez, dtype=float),
            element_E_magnitude_V_m=np.asarray(emag, dtype=float),
        )
    else:
        ex, ey, ez, emag = fields
        arrays.update(
            element_Ex_V_m=np.asarray(ex, dtype=float),
            element_Ey_V_m=np.asarray(ey, dtype=float),
            element_Ez_V_m=np.asarray(ez, dtype=float),
            element_E_magnitude_V_m=np.asarray(emag, dtype=float),
        )
    return arrays, deposition


from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file


def _check_input_provenance(point_directory, manifest, allow_changed_simulation_inputs):
    """Check producing inputs before rebuilding a historical model."""
    region_path = point_directory.parent.parent / "region_manifest.json"
    region_digest = None
    if region_path.is_file():
        region_digest = json.loads(region_path.read_text(encoding="utf-8")).get(
            "simulation_input_digest"
        )
    point_digest = manifest.get("simulation_input_digest")
    current_digest = simulation_code_digest()
    if point_digest and region_digest and point_digest != region_digest:
        raise RuntimeError("point and region simulation input digests disagree")
    producing_digest = point_digest or region_digest
    if producing_digest is None:
        status = "unverified"
        warnings.warn("historical point has no simulation input digest", RuntimeWarning, stacklevel=2)
    elif producing_digest == current_digest:
        status = "matched"
    else:
        status = "reinterpretation"
        if not allow_changed_simulation_inputs:
            raise RuntimeError(
                "simulation input digest differs from the producing run; "
                "use the producing revision or explicitly allow reinterpretation"
            )
        warnings.warn("reinterpreting stored potential with changed simulation inputs",
                      RuntimeWarning, stacklevel=2)
    return {
        "status": status,
        "producing_simulation_input_digest": producing_digest,
        "analysis_simulation_input_digest": current_digest,
    }


def derive_point_outputs(
    point_directory: str | Path, *, allow_changed_simulation_inputs: bool = False
) -> Path:
    """Derive final and requested temporal observables for one raw point."""

    point_directory = Path(point_directory)
    raw_manifest_path = point_directory / "manifest.json"
    source_manifest_sha256 = sha256_file(raw_manifest_path)
    manifest = json.loads(raw_manifest_path.read_text())
    verify_point_parent_region(point_directory, manifest)
    verify_point_payloads(point_directory, manifest)
    if not manifest.get("execution", {}).get("completed"):
        raise ValueError(f"cannot analyze incomplete point {point_directory}")
    provenance = _check_input_provenance(
        point_directory, manifest, allow_changed_simulation_inputs
    )
    analysis_digest = analysis_implementation_digest()
    spec = _spec_from_manifest(manifest)
    model = build_model(spec)
    backend = backend_for_dimension(spec.dimension)
    with np.load(point_directory / "final_state.npz", allow_pickle=False) as source:
        potential = np.asarray(source["potential_V"], dtype=float)
        split_state = SplitVoltageState.from_stored(source)
        raw_mesh_keys = {
            "x_nodes_m",
            "y_nodes_m",
            "z_nodes_m",
            "region_elem",
            "gap_index_elem",
            "material_conductivity_S_m",
            "material_permittivity_F_m",
            "blocked_columns",
        }
        stored_mesh = {key: np.asarray(source[key]) for key in source.files if key in raw_mesh_keys}
    # A configured split state requires both authoritative components.
    # A rounded companion alone cannot establish electrical diagnostics.
    solver_settings = manifest.get("execution", {}).get("effective_solver_settings") or {}
    configured_solver = spec.cfg.get(f"temporal{spec.dimension.lower()}", {}).get("newton", {})
    if (solver_settings.get("potential_representation") == "split"
            or configured_solver.get("potential_representation") == "split") and split_state is None:
        raise ValueError("split point lacks authoritative final potential pair")
    # Refuse to silently derive against a changed mesh/configuration.
    rebuilt_mesh = backend.primitive_spatial_arrays(model)
    for name, values in rebuilt_mesh.items():
        if name not in stored_mesh or not np.array_equal(values, stored_mesh[name]):
            raise RuntimeError(
                f"analysis reconstruction differs from the persisted {name} mesh/material array"
            )

    execution = manifest["execution"]
    schedule = execution.get("operation_schedule")
    events = execution.get("applied_operation_events", ())
    final_operation = final_scales(schedule, events)
    restore_scales(model, final_operation)
    if not np.allclose(potential[model.fixed_idx], model.fixed_V, rtol=0.0, atol=1e-8):
        raise ValueError("stored final potential disagrees with applied HV")
    if split_state is not None:
        SplitEQSSolver(model)._validate(split_state)
    final_state = potential if split_state is None else split_state
    derived_state, deposition = _evaluate_state(model, final_state, spec.dimension)
    diagnostics = {
        f"final_{name}": np.asarray(value, dtype=float)
        for name, value in _electrical_diagnostics(
            model, final_state, spec.dimension, deposition
        ).items()
    }
    derived_history = {}
    history_V = None
    times_s = None
    history_path = point_directory / "history.npz"
    policy = manifest["execution"].get("recording_policy", {})
    omitted_split_history = []
    if history_path.is_file():
        if split_state is not None:
            # Raw histories are still available for visualization. Do not
            # publish rounded electrical quantities as solved-state results.
            omitted_split_history = [
                name for flag, name in (
                    ("record_gap_field_history", "gap_effective_fields_V_m"),
                    ("record_current_density_history", "gap_current_density_A_cm2"),
                    ("record_stationary_residual_history", "stationary_residual_inf_A"),
                ) if policy.get(flag)
            ]
            if omitted_split_history:
                warnings.warn(
                    "split run history is rounded; requested electrical history diagnostics omitted",
                    RuntimeWarning, stacklevel=2,
                )
        with np.load(history_path, allow_pickle=False) as source:
            history_V = np.asarray(source["potential_V"], dtype=float)
            times_s = np.asarray(source["time_s"], dtype=float)
        if len(history_V) != len(times_s):
            raise RuntimeError("potential history and time vector have different lengths")
        if split_state is None and policy.get("record_gap_field_history"):
            derived_history["gap_effective_fields_V_m"] = np.stack(
                [model.gap_effective_fields(V) for V in history_V]
            )
        if split_state is None and (
            policy.get("record_current_density_history") or policy.get("record_stationary_residual_history")
        ):
            with np.load(point_directory / "diagnostics.npz", allow_pickle=False) as source:
                steps = np.asarray(source["accepted_dt_s"], dtype=float)
            scales = history_scales(schedule, events, times_s, steps)
            currents, residuals = [], []
            try:
                for V, operation in zip(history_V, scales):
                    restore_scales(model, operation)
                    if policy.get("record_current_density_history"):
                        currents.append(model.deposition_result(V).gap_current_density_A_cm2)
                    if policy.get("record_stationary_residual_history"):
                        residuals.append(stationary_residual_inf_A(model, V))
            finally:
                restore_scales(model, final_operation)
            if policy.get("record_current_density_history"):
                derived_history["gap_current_density_A_cm2"] = np.stack(currents)
            if policy.get("record_stationary_residual_history"):
                diagnostics["stationary_residual_inf_A"] = np.asarray(residuals, dtype=float)
        if derived_history:
            derived_history["time_s"] = times_s

    snapshots_V = None
    snapshot_times_s = None
    snapshots_path = point_directory / "snapshots.npz"
    if (history_V is None or len(history_V) == 0) and snapshots_path.is_file():
        with np.load(snapshots_path, allow_pickle=False) as source:
            snapshots_V = np.asarray(source["potential_V"], dtype=float)
            snapshot_times_s = np.asarray(source["time_s"], dtype=float)

    output = point_analysis_directory(point_directory)
    output.mkdir(parents=True, exist_ok=True)
    if sha256_file(raw_manifest_path) != source_manifest_sha256:
        raise RuntimeError("raw point changed during analysis")
    if simulation_code_digest() != provenance["analysis_simulation_input_digest"]:
        raise RuntimeError("simulation inputs changed during analysis")
    if analysis_implementation_digest() != analysis_digest:
        raise RuntimeError("analysis implementation changed during analysis")
    # Invalidate the prior derived commit marker before replacing any payload.
    (output / "manifest.json").unlink(missing_ok=True)
    closure_metadata = write_point_charge_closure_product(
        output,
        model=model,
        cfg=spec.cfg,
        final_potential_V=potential,
        final_split_state=split_state,
        history_potential_V=history_V,
        history_times_s=times_s,
        snapshots_potential_V=snapshots_V,
        snapshot_times_s=snapshot_times_s,
    )
    np.savez_compressed(output / "derived_state.npz", **derived_state)
    np.savez_compressed(output / "diagnostics.npz", **diagnostics)
    history_output = output / "derived_history.npz"
    if derived_history:
        np.savez_compressed(history_output, **derived_history)
    else:
        history_output.unlink(missing_ok=True)
    payload_names = ["derived_state.npz", "diagnostics.npz"]
    if derived_history:
        payload_names.append("derived_history.npz")
    if sha256_file(raw_manifest_path) != source_manifest_sha256:
        raise RuntimeError("raw point changed during analysis")
    if analysis_implementation_digest() != analysis_digest:
        raise RuntimeError("analysis implementation changed during analysis")
    atomic_write_json(output / "manifest.json", {
                "schema_version": DERIVED_SCHEMA_VERSION,
                "source_manifest_sha256": source_manifest_sha256,
                "analysis_implementation_digest": analysis_digest,
                "derived_payload_sha256": {
                    name: sha256_file(output / name) for name in payload_names
                },
                "input_provenance": provenance,
                "electrical_diagnostic_method": (
                    "edge_differences_of_split_potentials" if split_state is not None
                    else "edge_differences_of_stored_potentials"
                ),
                "history_potential_precision": (
                    "rounded_split_view" if split_state is not None else "absolute_float64"
                ),
                "omitted_split_history_diagnostics": omitted_split_history,
                "point_id": spec.point_id,
                "physical_fingerprint": manifest["point"].get(
                    "physical_fingerprint"
                ),
                "deposition": {
                    "charge_closure": closure_metadata,
                    "closure_id": str(deposition.closure_id),
                    "backend_id": str(deposition.kernel.backend_id),
                    "component_ids": list(deposition.kernel.component_ids),
                    "receiver_surface_ids": list(
                        deposition.kernel.receiver_surface_ids
                    ),
                    "receiver_kinds": list(deposition.kernel.receiver_kinds),
                    "receiver_metadata": [
                        _jsonable(dict(item))
                        for item in deposition.kernel.receiver_metadata
                    ],
                },
            },
    )
    return output


def derive_proposal_run_outputs(
    run_directory: str | Path, *, allow_changed_simulation_inputs: bool = False
) -> tuple[Path, ...]:
    """Build the common derived products for a completed proposal run."""

    run_directory = Path(run_directory)
    region_manifest = json.loads(
        (run_directory / "region_manifest.json").read_text(encoding="utf-8")
    )
    if region_manifest.get("execution", {}).get("status") != "completed":
        raise ValueError("common analysis requires a completed proposal run")
    # Validate paths and membership of the complete campaign before deriving any point.
    point_ids = region_point_ids(region_manifest)
    for point_id in point_ids:
        marker = managed_path(run_directory, "points", point_id, "manifest.json")
        point_manifest = json.loads(marker.read_text(encoding="utf-8"))
        verify_region_point_identity(region_manifest, point_manifest, point_id)
    outputs = []
    for point_id in point_ids:
        point_directory = managed_path(run_directory, "points", point_id)
        outputs.append(derive_point_outputs(
            point_directory, allow_changed_simulation_inputs=allow_changed_simulation_inputs
        ))
    return tuple(outputs)
