from __future__ import annotations

"""Canonical full-stack simulation facade.

The fundamental execution unit is one fully specified phase-space point. A point
owns its fixed WORLD/geometry/material/environment/irradiation/numerical setup
and is advanced by repeated slow-solver supersteps until an explicit stop policy
is satisfied. Analysis never advances the simulation; it only consumes finished
point results.

The core returns primitive simulation state/observables and solver diagnostics.
Study-level reductions, comparisons, validation metrics and plotting belong in
``mrpc_analysis``.

Within each accepted evolution step, the spatial model evaluates the Step 1
deposited current from the current potential as part of the coupled solve, then
Step 2 advances the potential. Step 3 is not called by this transient driver;
its electromechanical diagnostics remain an optional, separate operation.
"""

from bisect import bisect_right
from dataclasses import asdict, dataclass
from time import perf_counter
from types import MappingProxyType
from typing import Mapping

import numpy as np

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    StationaryEQSResult,
    solve_stationary_eqs,
    scaled_stationary_current_balance,
    stationary_residual_inf_A,
)
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.api import EQSSpatialModel, ImplicitStepFailure, SimulationPointSpec
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import (
    EquilibriumStop, FixedTimeStop, StepCountStop, StopPolicy, WallClockStop,
)
from mrpc_sim.shared.results import SimulationResult
from mrpc_sim.shared.execution_environment import execution_environment
from .split_eqs import (
    SplitEQSSolver, SplitVoltageState, StationaryContinuationResult,
    equipotential_reference_state, split_newton_controls,
)
from .numerical_policy import resolve_transient_newton_policy
from .ordinary_linear_policy import resolve_ordinary_linear_policy
from .capacitance_policy import resolve_capacitance_policy
from .terminal_reactions import TerminalReactionRecorder
from .capacitive_jump import certify_capacitive_jump, certify_ordinary_capacitive_jump
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.storage.fingerprint import resolved_execution_signature
from mrpc_sim.storage.potential_history import DiskPotentialHistory
from mrpc_sim.stage1_run.step_1_deposition.charge_closures import clear_charge_closure_caches


def _potential_window_span_V(times, potentials, start_s):
    """Maximum per-node excursion in a piecewise-linear observation window."""
    left = bisect_right(times, start_s) - 1
    if left < 0:
        return float("inf")
    reference = potentials[left]
    if times[left] != start_s:
        right = left + 1
        fraction = (start_s - times[left]) / (times[right] - times[left])
        reference = (1.0 - fraction) * reference + fraction * potentials[right]
    low, high = reference.copy(), reference.copy()
    for index in range(left + 1, len(potentials)):
        np.minimum(low, potentials[index], out=low)
        np.maximum(high, potentials[index], out=high)
    return float(np.max(high - low, initial=0.0))


def _correction_window_span_V(times, corrections, start_s):
    """Fixed-reference voltage span; interpolate differences, not voltages."""
    left = bisect_right(times, start_s) - 1
    if left < 0:
        return float("inf")
    anchor = np.asarray(corrections[left], dtype=np.longdouble)
    offset = np.zeros_like(anchor)
    if times[left] != start_s:
        right = left + 1
        fraction = (start_s - times[left]) / (times[right] - times[left])
        offset = fraction * (np.asarray(corrections[right], dtype=np.longdouble) - anchor)
    low, high = offset.copy(), offset.copy()
    for index in range(left + 1, len(corrections)):
        delta = np.asarray(corrections[index], dtype=np.longdouble) - anchor
        np.minimum(low, delta, out=low)
        np.maximum(high, delta, out=high)
    return float(np.max(high - low, initial=0.0))


def _step_doubling_timing(advances):
    """Combine work counters while retaining each advance's diagnostics."""
    totals = {}
    counts = {
        "preconditioner_builds_this_step", "preconditioner_exact_cache_hits",
        "preconditioner_stale_reuses",
    }
    for advance in advances:
        for key, value in advance["solver"].items():
            if key.endswith(("_iterations", "_fallbacks")) or key in counts or (
                key.endswith("_s") and key != "preconditioner_factor_dt_s"
            ):
                totals[key] = totals.get(key, 0) + value
            elif isinstance(value, bool):
                totals[key] = totals.get(key, False) or value
            elif key.endswith(("_residual", "_backward_error_inf")) or key in {
                "split_free_residual_inf_A", "split_max_normalized_current_error",
            }:
                totals[key] = max(totals.get(key, 0.0), value)
            else:
                totals[key] = value
    return {**totals, "implicit_advances": advances}


@dataclass(frozen=True)
class AdaptiveTimeControl:
    dt_min_s: float
    dt_initial_s: float
    dt_max_s: float
    growth_factor: float
    shrink_factor: float
    max_gap_field_change_fraction: float
    grow_below_fraction: float
    potential_atol_V: float
    potential_rtol: float
    gap_field_atol_V_m: float | None = None
    gap_field_rtol: float = 0.0
    enforce_max_gap_field_change: bool = False

    @classmethod
    def from_mapping(cls, block: Mapping[str, object]) -> "AdaptiveTimeControl":
        hard_limit = block.get("enforce_max_gap_field_change", False)
        if not isinstance(hard_limit, bool):
            raise ValueError("enforce_max_gap_field_change must be a boolean")
        out = cls(
            dt_min_s=float(block.get("dt_min_s", 0.002)),
            dt_initial_s=float(block.get("dt_initial_s", 0.002)),
            dt_max_s=float(block.get("dt_max_s", 500.0)),
            growth_factor=float(block.get("growth_factor", 2.0)),
            shrink_factor=float(block.get("shrink_factor", 0.5)),
            max_gap_field_change_fraction=float(
                block.get("max_gap_field_change_fraction", 0.01)
            ),
            grow_below_fraction=float(block.get("grow_below_fraction", 0.001)),
            potential_atol_V=float(block.get("potential_atol_V", 1.0)),
            potential_rtol=float(block.get("potential_rtol", 1e-3)),
            gap_field_atol_V_m=(None if block.get("gap_field_atol_V_m") is None else float(block["gap_field_atol_V_m"])),
            gap_field_rtol=float(block.get("gap_field_rtol", 0.0)),
            enforce_max_gap_field_change=hard_limit,
        )
        if not all(np.isfinite(value) for value in (
            out.dt_min_s, out.dt_initial_s, out.dt_max_s, out.growth_factor,
            out.shrink_factor, out.max_gap_field_change_fraction,
            out.grow_below_fraction,
        )):
            raise ValueError("adaptive time controls must be finite")
        if out.dt_min_s <= 0.0 or out.dt_initial_s <= 0.0 or out.dt_max_s <= 0.0:
            raise ValueError("adaptive timesteps must be positive")
        if out.dt_min_s > out.dt_max_s:
            raise ValueError("dt_min_s must not exceed dt_max_s")
        if out.growth_factor <= 1.0:
            raise ValueError("growth_factor must exceed one")
        if not 0.0 < out.shrink_factor < 1.0:
            raise ValueError("shrink_factor must lie in (0,1)")
        if out.max_gap_field_change_fraction <= 0.0:
            raise ValueError("max_gap_field_change_fraction must be positive")
        if out.grow_below_fraction < 0.0:
            raise ValueError("grow_below_fraction must be non-negative")
        if not np.isfinite(out.potential_atol_V) or out.potential_atol_V <= 0.0:
            raise ValueError("potential_atol_V must be finite and positive")
        if not np.isfinite(out.potential_rtol) or out.potential_rtol < 0.0:
            raise ValueError("potential_rtol must be finite and non-negative")
        if out.gap_field_atol_V_m is not None and (
            not np.isfinite(out.gap_field_atol_V_m) or out.gap_field_atol_V_m <= 0.0
        ):
            raise ValueError("gap_field_atol_V_m must be finite and positive")
        if not np.isfinite(out.gap_field_rtol) or out.gap_field_rtol < 0.0:
            raise ValueError("gap_field_rtol must be finite and non-negative")
        if out.gap_field_atol_V_m is None and out.gap_field_rtol != 0.0:
            raise ValueError("gap_field_rtol requires gap_field_atol_V_m")
        return out


def _nominal_voltage_scale_V(model: EQSSpatialModel) -> float:
    """Voltage scale for relative potential-stability criteria, floored at 1 V.

    Nominal prescribed voltages are independent of the current HV scale.
    A field in V/m is not a valid substitute for this voltage scale.
    """
    nominal = np.asarray(model.nominal_fixed_V, dtype=float)
    if nominal.shape != (len(model.fixed_idx),) or not np.all(np.isfinite(nominal)):
        raise ValueError("nominal_fixed_V must contain finite voltages ordered by fixed_idx")
    return max(float(np.max(np.abs(nominal), initial=0.0)), 1.0)


def _active_gap_mask(model, shape):
    geometry = model.deposition_geometry
    return ~np.asarray(geometry.blocked_columns, dtype=bool).reshape(shape)


def _signed_gap_field_change(model, old, new):
    """Maximum signed active-gap excursion, normalized by nominal field."""
    before = np.asarray(model.gap_effective_fields(old))
    after = np.asarray(model.gap_effective_fields(new))
    active = _active_gap_mask(model, after.shape)
    return float(np.max(np.abs(after[active] - before[active]), initial=0.0) / model.E0)


def _split_gap_field_excursions(model, geometry, old, new, *, allow_reference_change=False):
    """Signed active and magnitude all-gap excursions for a split transition.

    For scalar fields a and b, ||b|-|a|| = min(|b-a|, |b+a|).
    Evaluate the difference from temporal nodal increments, and the sum
    from separate reference/correction drops. This avoids subtracting
    rounded absolute fields and preserves the magnitude metric at reversals.
    """
    same_reference = np.array_equal(old.reference_V, new.reference_V)
    if not same_reference and not allow_reference_change:
        raise ValueError("split step field excursions require an unchanged reference")
    upper, lower = geometry.upper_nodes, geometry.lower_nodes
    ref = old.reference_V.astype(np.longdouble)
    before = old.correction_V.astype(np.longdouble)
    after = new.correction_V.astype(np.longdouble)
    increment = after - before
    delta = increment[upper] - increment[lower]
    if same_reference:
        reference_sum = 2 * (ref[upper] - ref[lower])
    else:
        new_ref = new.reference_V.astype(np.longdouble)
        ref_increment = new_ref - ref
        delta += ref_increment[upper] - ref_increment[lower]
        reference_sum = (ref[upper] - ref[lower]) + (new_ref[upper] - new_ref[lower])
    summed = (reference_sum
              + (before[upper] - before[lower])
              + (after[upper] - after[lower]))
    magnitude = np.minimum(np.abs(delta), np.abs(summed))
    active = _active_gap_mask(model, delta.shape)
    scale = np.longdouble(model.gap) * model.E0
    return (float(np.max(np.abs(delta[active]), initial=0.0) / scale),
            float(np.max(magnitude, initial=0.0) / scale))


def _normalized_gap_field_error(model, old, full, candidate, control):
    """Step-doubling error in signed effective gap fields on active patches."""
    if control.gap_field_atol_V_m is None:
        return 0.0
    before = np.asarray(model.gap_effective_fields(old))
    coarse = np.asarray(model.gap_effective_fields(full))
    fine = np.asarray(model.gap_effective_fields(candidate))
    active = _active_gap_mask(model, fine.shape)
    scale = control.gap_field_atol_V_m + control.gap_field_rtol * np.maximum(
        np.abs(before[active]), np.abs(fine[active])
    )
    return float(np.max(np.abs(fine[active] - coarse[active]) / scale, initial=0.0))


@dataclass(frozen=True)
class StationarySimulationResult:
    """Primitive output of a direct canonical stationary Step-2 solve."""

    spec: SimulationPointSpec
    model: EQSSpatialModel
    potential_V: np.ndarray
    iterations: int
    residual_inf_A: float
    continuation: StationaryContinuationResult | None = None

    @property
    def V(self) -> np.ndarray:
        return self.potential_V




def build_model(spec: SimulationPointSpec) -> EQSSpatialModel:
    """Construct a model through the point's dimension-specific backend."""

    clear_charge_closure_caches()
    return backend_for_dimension(spec.dimension).build_model(spec)


class SlowRPCSimulation:
    """Canonical orchestration facade for one fixed slow-RPC phase-space point."""

    def __init__(self, spec: SimulationPointSpec):
        self.spec = spec
        self.backend = backend_for_dimension(spec.dimension)
        self._simulation_input_digest = simulation_code_digest()
        self.model = build_model(spec)
        self._construction_signature = resolved_execution_signature(
            self.spec, self.model, allow_adaptive_time_changes=True,
        )

    @classmethod
    def from_world_setup(
        cls,
        spec: WorldRPCSpec,
        setup,
        *,
        mesh_nodes=None,
    ) -> "SlowRPCSimulation":
        """Build a canonical simulation from a deliberately prepared WORLD.

        Geometry studies may alter WORLD while retaining the production model
        and execution mechanics. Keeping that construction behind this facade
        prevents study drivers from importing or instantiating solver internals.
        """

        backend = backend_for_dimension(spec.dimension)

        instance = cls.__new__(cls)
        instance.spec = spec
        instance.backend = backend
        instance._simulation_input_digest = simulation_code_digest()
        clear_charge_closure_caches()
        instance.model = backend.build_from_world_setup(spec, setup, mesh_nodes)
        instance._construction_signature = resolved_execution_signature(
            instance.spec, instance.model, allow_adaptive_time_changes=True,
        )
        return instance

    def _begin_execution(self) -> str:
        """Reject stale assembled configurations; capture the actual run inputs."""
        if resolved_execution_signature(
            self.spec, self.model, allow_adaptive_time_changes=True,
        ) != self._construction_signature:
            raise RuntimeError("resolved configuration changed after model construction; rebuild the model")
        return resolved_execution_signature(self.spec, self.model)

    def _check_execution_configuration(self, signature: str) -> None:
        if resolved_execution_signature(self.spec, self.model) != signature:
            raise RuntimeError("resolved configuration changed during execution; result cannot be certified")

    def run_transient(
        self,
        *,
        end_time_s: float | None = None,
        stop_policy: StopPolicy | None = None,
        recording_policy: RecordingPolicy | None = None,
        operation_schedule: OperationSchedule | None = None,
        initial_potential_V=None,
        initial_state_source: str = "provided",
        initial_seed_provenance: Mapping[str, object] | None = None,
        resume_state: Mapping[str, object] | None = None,
        wall_time_before_transient_s: float = 0.0,
        checkpoints=None,
        progress=None,
        timing_callback=None,
    ) -> SimulationResult:
        """Advance repeated physical supersteps until the stop policy completes.

        One accepted superstep is Step 1 deposition -> Step 2 EQS -> optional
        Step 3. Step 3 is currently idle/diagnostic-only and never feeds back.
        ``end_time_s`` remains as a compatibility shorthand for FixedTimeStop.

        ``initial_potential_V`` is an explicit preparation/initial-condition hook.
        When omitted, the model's uncharged electrostatic state is solved in
        the requested potential representation.
        """

        transient_started = perf_counter()
        environment = execution_environment()
        if simulation_code_digest() != self._simulation_input_digest:
            raise RuntimeError("simulation inputs changed after model construction; rebuild the model")
        execution_signature = self._begin_execution()
        if stop_policy is None:
            if end_time_s is None:
                raise ValueError("either end_time_s or stop_policy is required")
            stop_policy = FixedTimeStop(float(end_time_s))
        elif end_time_s is not None:
            raise ValueError("pass either end_time_s or stop_policy, not both")

        if recording_policy is None:
            recording_policy = RecordingPolicy.final_only()

        physical_stop_policy = (
            stop_policy.target_policy
            if isinstance(stop_policy, WallClockStop) and stop_policy.target_policy is not None
            else stop_policy
        )
        stability_window_s = (
            physical_stop_policy.stability_window_s
            if isinstance(physical_stop_policy, EquilibriumStop) else None
        )
        if stability_window_s is not None and not recording_policy.record_potential_history:
            raise ValueError("equilibrium voltage stability requires potential_history recording")
        horizon_s = (
            physical_stop_policy.end_time_s
            if isinstance(physical_stop_policy, FixedTimeStop)
            else physical_stop_policy.max_time_s
            if isinstance(physical_stop_policy, (EquilibriumStop, StepCountStop))
            else stop_policy.max_time_s
        )
        if isinstance(stop_policy, WallClockStop):
            horizon_s = min(horizon_s, stop_policy.max_time_s)
        if operation_schedule is not None:
            operation_schedule.validate_horizon(horizon_s)
            operation_hv_scale = operation_schedule.initial_hv_scale
            operation_flux_scale = operation_schedule.initial_flux_scale
            if (
                (
                    operation_schedule.equilibrium_hv_off is not None
                    or operation_schedule.equilibrium_stop_after_hv_off is not None
                )
                and not recording_policy.record_potential_history
            ):
                raise ValueError(
                    "equilibrium operation policies require full potential-history recording"
                )
        else:
            operation_hv_scale = operation_flux_scale = 1.0

        backend_policy = self.backend.numerical_policy(self.spec.cfg)
        representation, newton_controls = resolve_transient_newton_policy(
            self.spec.cfg, f"temporal{self.spec.dimension.lower()}",
            ordinary_cfg=self.model.cfg,
        )
        ordinary_linear = (resolve_ordinary_linear_policy(self.model.cfg, self.spec.dimension)
                           if representation == "absolute" else None)
        capacitance_policy = resolve_capacitance_policy(self.model.cfg, self.spec.dimension)
        split_solver = split_state = None
        split_controls = newton_controls if representation == "split" else {}
        supplied_split = initial_potential_V if isinstance(initial_potential_V, SplitVoltageState) else None
        if supplied_split is not None and representation != "split":
            raise ValueError("split initial state requires split potential representation")
        if supplied_split is not None and resume_state is not None:
            raise ValueError("cannot combine a split initial state and checkpoint")

        def gap_fields(voltage):
            if split_state is not None:
                return split_solver.fields(split_state)
            return self.model.gap_effective_fields(voltage)

        terminal_recorder = None
        pending_event_charge = None
        pending_split_event_change = None

        def apply_model_operations(hv_scale, flux_scale, potential_V, *, trigger, time_s):
            nonlocal dt, equilibrium_hits, pending_event_charge, split_state, split_solver
            nonlocal pending_split_event_change
            pending_split_event_change = None
            operation_started = perf_counter()
            old_split = split_state
            previous_fixed = self.model.fixed_V.copy() if trigger != "initial" else None
            operation_report = self.model.apply_operations_report(
                hv_scale=hv_scale,
                flux_scale=flux_scale,
                potential_V=(old_split if old_split is not None else potential_V),
            )
            updated = operation_report.state
            if old_split is not None:
                if not isinstance(updated, SplitVoltageState):
                    raise TypeError("split operation backend must return a split voltage state")
                split_state = updated
                split_solver = SplitEQSSolver(self.model)
                updated = split_state.rounded_potential_V()
                if trigger != "initial":
                    _, pending_split_event_change = _split_gap_field_excursions(
                        self.model, split_solver.geometry, old_split, split_state,
                        allow_reference_change=True,
                    )
            operation_details = dict(operation_report.diagnostics)
            if trigger != "initial" and not np.array_equal(previous_fixed, self.model.fixed_V):
                # Certify the realized transition independently of the solved
                # increment. Ordinary addition can round a valid jump away.
                if old_split is None:
                    increment = (np.asarray(updated, dtype=np.longdouble)
                                 - np.asarray(potential_V, dtype=np.longdouble))
                    voltage_scale = (
                        np.abs(np.asarray(updated, dtype=np.longdouble))
                        + np.abs(np.asarray(potential_V, dtype=np.longdouble))
                    )
                    certificate = certify_ordinary_capacitive_jump(
                        self.model, increment, voltage_scale_V=voltage_scale,
                    )
                else:
                    ref_increment = split_state.reference_V.astype(np.longdouble) - old_split.reference_V
                    corr_increment = split_state.correction_V.astype(np.longdouble) - old_split.correction_V
                    certificate = certify_capacitive_jump(self.model, ref_increment, corr_increment)
                operation_details.update({f"realized_{k}": v for k, v in certificate.items()})
            if timing_callback is not None:
                timing_callback({
                    "event": "operation_update",
                    "simulated_time_s": float(time_s),
                    "elapsed_s": perf_counter() - operation_started,
                    "status": trigger,
                    "details": operation_details,
                })
            # A source change is a boundary-condition discontinuity. Restart
            # adaptive stepping at its configured initial size instead of
            # carrying forward a grown pre-event step.
            if trigger != "initial":
                if terminal_recorder is not None:
                    pending_event_charge = terminal_recorder.impulse(
                        potential_V if old_split is None else old_split,
                        updated if old_split is None else split_state,
                    )
                dt = ctl.dt_initial_s
                equilibrium_hits = 0
            return updated

        if operation_schedule is not None and not hasattr(self.model, "apply_operations"):
            raise TypeError("time-dependent operations are unsupported by this solver backend")
        # A run without an explicit schedule means nominal operating conditions,
        # even if this facade was previously used for an HV/flux-off run.
        if hasattr(self.model, "apply_operations"):
            apply_model_operations(
                operation_hv_scale,
                operation_flux_scale,
                None,
                trigger="initial",
                time_s=0.0,
            )

        requested_snapshots = list(recording_policy.snapshot_times_s)
        if checkpoints is not None:
            requested_snapshots.extend(float(t) for t in checkpoints)
        requested_snapshots = sorted(set(requested_snapshots))
        if requested_snapshots and (
            not all(np.isfinite(value) for value in requested_snapshots)
            or requested_snapshots[0] < 0.0 or requested_snapshots[-1] > horizon_s + 1e-12
        ):
            raise ValueError("snapshot/checkpoint times must lie inside the simulated interval")

        ctl = AdaptiveTimeControl.from_mapping(backend_policy["time_integration"])
        dt = ctl.dt_initial_s
        initialization_started = perf_counter()
        initialization_details = {}
        initialization_mode = (
            "checkpoint_restore" if resume_state is not None else
            "model_default" if initial_potential_V is None else "supplied_state"
        )
        default_split = None
        if resume_state is not None:
            # The checkpoint already contains the physical initial condition.
            V = None
        elif initial_potential_V is None:
            if representation == "split":
                threshold = backend_policy["solver"].get("split_reference_min_conductance_S")
                initialization_report = self.model.initial_split_state_report(
                    min_conductance_S=None if threshold is None else float(threshold),
                )
                default_split = initialization_report.state
                V = default_split.rounded_potential_V()
            else:
                initialization_report = self.model.initial_state_report()
                V = initialization_report.state
            initialization_details = dict(initialization_report.diagnostics)
            initial_state_source = "model_default"
        else:
            V = supplied_split.rounded_potential_V() if supplied_split is not None else np.asarray(initial_potential_V, dtype=float).copy()
            if V.shape != (self.model.N,):
                raise ValueError("initial_potential_V has incompatible shape")
            if np.any(~np.isfinite(V)):
                raise ValueError("initial_potential_V must be finite")
            if initial_state_source == "final_state_seed" and not np.allclose(
                V[self.model.fixed_idx], self.model.fixed_V, rtol=0.0, atol=1e-8
            ):
                raise ValueError("final-state seed does not match prescribed voltages")
            # An explicitly provided arbitrary starting guess may have its
            # Dirichlet values reapplied; persisted seeds must already match.
            V[self.model.fixed_idx] = self.model.fixed_V
            initial_state_source = str(initial_state_source)
        if resume_state is not None:
            controller = resume_state["controller"]
            initial_state_source = str(controller.get("initial_state_source", "model_default"))
            initial_seed_provenance = controller.get("initial_seed_provenance")
            V = np.asarray(resume_state["potential_V"], dtype=float).copy()
            if V.shape != (self.model.N,) or np.any(~np.isfinite(V)):
                raise ValueError("resume checkpoint potential has incompatible shape or values")
            if operation_schedule is not None:
                operation_hv_scale = float(controller["operation_hv_scale"])
                operation_flux_scale = float(controller["operation_flux_scale"])
                # The saved state already incorporates every applied HV jump.
                # Restore setpoints without introducing a second capacitive jump.
                self.model.apply_operations(
                    hv_scale=operation_hv_scale,
                    flux_scale=operation_flux_scale,
                    potential_V=None,
                )
            if not np.allclose(V[self.model.fixed_idx], self.model.fixed_V,
                               rtol=0.0, atol=1e-8):
                raise ValueError("resume checkpoint does not match prescribed voltages")
            V[self.model.fixed_idx] = self.model.fixed_V
        if representation == "split":
            split_solver = SplitEQSSolver(self.model)
            if resume_state is None:
                threshold = backend_policy["solver"].get("split_reference_min_conductance_S")
                split_state = default_split if default_split is not None else supplied_split
                if split_state is None:
                    split_state = (
                        SplitVoltageState.from_reference(V) if threshold is None
                        else equipotential_reference_state(self.model, V, float(threshold))
                    )
            else:
                split_state = SplitVoltageState(
                    resume_state["potential_reference_V"], resume_state["potential_correction_V"],
                )
            split_solver._validate(split_state)
            if not np.array_equal(split_state.rounded_potential_V(), V):
                raise ValueError("split state disagrees with prescribed or checkpoint potential")
        elif resume_state is not None and "potential_reference_V" in resume_state:
            raise ValueError("split checkpoint requires split potential representation")
        if timing_callback is not None:
            timing_callback({
                "event": "initialize_state",
                "elapsed_s": perf_counter() - initialization_started,
                "simulated_time_s": 0.0,
                "status": initial_state_source,
                "details": {
                    "unknowns": int(self.model.N),
                    "initialization_mode": initialization_mode,
                    **initialization_details,
                },
            })

        history_buffer = self.spec.cfg.get("storage", {}).get("potential_history_buffer", "memory")
        if history_buffer not in {"memory", "disk"}:
            raise ValueError("storage.potential_history_buffer must be memory or disk")
        potentials = DiskPotentialHistory(self.model.N) if history_buffer == "disk" else []
        split_stability = split_state is not None and (
            stability_window_s is not None or (
                operation_schedule is not None and (
                    operation_schedule.equilibrium_hv_off is not None
                    or operation_schedule.equilibrium_stop_after_hv_off is not None
                )
            )
        )

        def new_stability_buffer():
            return DiskPotentialHistory(self.model.N) if history_buffer == "disk" else []

        corrections = new_stability_buffer() if split_stability else None
        epoch_start = 0
        epoch_reference = None
        previous_E = np.abs(gap_fields(V))
        if resume_state is None:
            snapshots: dict[float, np.ndarray] = {}
            times: list[float] = []
            dts: list[float] = []
            changes: list[float] = []
            t = 0.0
            next_operation = 0
            last_operation_time_s = 0.0
            hv_off_time_s: float | None = None
            equilibrium_hv_off_triggered = False
            applied_operation_events: list[dict[str, object]] = []
            next_snapshot = 0
            equilibrium_hits = 0
            accepted_steps = 0
            stopped_at_hv_equilibrium = False
        else:
            controller = resume_state["controller"]
            snapshots = {
                float(key): np.asarray(value, dtype=float).copy()
                for key, value in resume_state.get("snapshots", {}).items()
            }
            times = np.asarray(resume_state["times_s"], dtype=float).tolist()
            dts = np.asarray(resume_state["accepted_dt_s"], dtype=float).tolist()
            changes = np.asarray(
                resume_state["max_gap_field_change_fraction"], dtype=float
            ).tolist()
            history = resume_state.get("potential_history_V")
            if history is not None:
                for row in history:
                    potentials.append(row if history_buffer == "disk" else row.copy())
            t = float(controller["time_s"])
            dt = float(controller["next_dt_s"])
            next_operation = int(controller["next_operation_index"])
            last_operation_time_s = float(controller["last_operation_time_s"])
            hv_off_time_s = controller.get("hv_off_time_s")
            hv_off_time_s = None if hv_off_time_s is None else float(hv_off_time_s)
            equilibrium_hv_off_triggered = bool(
                controller["equilibrium_hv_off_triggered"]
            )
            applied_operation_events = list(controller["applied_operation_events"])
            next_snapshot = bisect_right(requested_snapshots, t + 1e-12)
            equilibrium_hits = int(controller["equilibrium_hits"])
            accepted_steps = int(controller["accepted_steps"])
            stopped_at_hv_equilibrium = bool(
                controller.get("stopped_at_hv_equilibrium", False)
            )
        if split_stability and resume_state is not None:
            stored_corrections = resume_state.get("stability_correction_history_V")
            start = controller.get("stability_epoch_start_index")
            # A post-operation epoch begins at the last zero-duration record,
            # including initialization. Never reconstruct corrections from V.
            zero_rows = np.flatnonzero(np.asarray(dts) == 0.)
            if (controller.get("version") != 3 or stored_corrections is None
                    or not isinstance(start, int) or isinstance(start, bool)
                    or not zero_rows.size or start != zero_rows[-1]
                    or len(times) != len(dts) or len(potentials) != len(times)
                    or stored_corrections.shape != (len(times) - start, self.model.N)
                    or stored_corrections.dtype != np.dtype(float)
                    or not np.array_equal(stored_corrections[-1], split_state.correction_V)):
                raise ValueError("split stability checkpoint lacks a compatible correction epoch")
            epoch_start = start
            epoch_reference = split_state.reference_V
            for index, row in enumerate(stored_corrections):
                if (not np.all(np.isfinite(row)) or np.any(row[self.model.fixed_idx] != 0.)
                        or not np.array_equal(epoch_reference + row, potentials[start + index])):
                    raise ValueError("split stability checkpoint correction epoch is inconsistent")
                corrections.append(row if history_buffer == "disk" else row.copy())

        def window_span(start_s):
            if corrections is None:
                return _potential_window_span_V(times, potentials, start_s)
            # All policies require a window after the most recent operation.
            # Do not certify a window lacking complete fixed-reference data.
            return _correction_window_span_V(times[epoch_start:], corrections, start_s)

        if recording_policy.record_terminal_reaction_history:
            terminal_recorder = TerminalReactionRecorder(self.model)
            if resume_state is not None:
                terminal_recorder.restore(resume_state.get("terminal_reaction_history", {}), dts)
        stop_reason = (
            "fixed_time_reached" if isinstance(physical_stop_policy, FixedTimeStop)
            else "step_count_not_reached" if isinstance(physical_stop_policy, StepCountStop)
            else "max_time_reached"
        )
        # A fixed-time policy describes the target horizon; it is not already
        # complete at initialization.  Only a zero-duration horizon is done.
        completed = isinstance(physical_stop_policy, FixedTimeStop) and horizon_s <= 0.0

        def record(time_s: float, accepted_dt_s: float, change: float, terminal_charge=None) -> None:
            nonlocal pending_event_charge, corrections, epoch_start, epoch_reference
            record_started = perf_counter()
            if terminal_recorder is not None:
                if accepted_dt_s == 0.0:
                    terminal_charge = pending_event_charge
                    pending_event_charge = None
                terminal_recorder.append(accepted_dt_s, terminal_charge)
            times.append(float(time_s))
            dts.append(float(accepted_dt_s))
            changes.append(float(change))
            if corrections is not None:
                if accepted_dt_s == 0.0:
                    corrections = new_stability_buffer()
                    epoch_start = len(times) - 1
                    epoch_reference = split_state.reference_V
                elif not np.array_equal(epoch_reference, split_state.reference_V):
                    raise RuntimeError("split stability reference changed outside an operation")
                corrections.append(split_state.correction_V)
            if any((
                recording_policy.record_potential_history,
                recording_policy.record_gap_field_history,
                recording_policy.record_current_density_history,
                recording_policy.record_stationary_residual_history,
            )):
                potentials.append(V if history_buffer == "disk" else V.copy())
            if timing_callback is not None:
                timing_callback({
                    "event": "record_state",
                    "step_index": accepted_steps,
                    "simulated_time_s": float(time_s),
                    "dt_s": float(accepted_dt_s),
                    "elapsed_s": perf_counter() - record_started,
                    "details": {
                        "potential_history": recording_policy.record_potential_history,
                        "field_history": recording_policy.record_gap_field_history,
                        "current_history": recording_policy.record_current_density_history,
                    },
                })

        def save_due_snapshots() -> None:
            nonlocal next_snapshot
            while next_snapshot < len(requested_snapshots) and t >= requested_snapshots[next_snapshot] - 1e-12:
                snapshots[float(requested_snapshots[next_snapshot])] = V.copy()
                next_snapshot += 1

        def check_equilibrium_hv_off() -> None:
            nonlocal V, operation_hv_scale, previous_E
            nonlocal equilibrium_hv_off_triggered, hv_off_time_s
            cutoff = (
                operation_schedule.equilibrium_hv_off
                if operation_schedule is not None else None
            )
            if (
                cutoff is None
                or equilibrium_hv_off_triggered
                or operation_hv_scale <= 0.0
                or t < cutoff.min_time_s
                or t - last_operation_time_s < cutoff.window_s
            ):
                return
            max_delta_V = window_span(t - cutoff.window_s)
            voltage_scale_V = _nominal_voltage_scale_V(self.model)
            relative_delta = max_delta_V / voltage_scale_V
            if relative_delta > cutoff.relative_tolerance:
                return
            V = apply_model_operations(
                hv_scale=0.0,
                flux_scale=operation_flux_scale,
                potential_V=V,
                trigger="equilibrium_hv_off",
                time_s=t,
            )
            operation_hv_scale = 0.0
            hv_off_time_s = float(t)
            equilibrium_hv_off_triggered = True
            event_E = np.abs(gap_fields(V))
            event_change = (pending_split_event_change if pending_split_event_change is not None
                else float(np.max(np.abs(event_E - previous_E)) / self.model.E0))
            previous_E = event_E
            applied_operation_events.append({
                "time_s": float(t),
                "hv_scale": 0.0,
                "flux_scale": float(operation_flux_scale),
                "trigger": "equilibrium",
                "observation_window_s": float(cutoff.window_s),
                "max_window_change_V": max_delta_V,
                "relative_window_change": relative_delta,
                "relative_tolerance": float(cutoff.relative_tolerance),
            })
            record(t, 0.0, event_change)

        def check_equilibrium_stop_after_hv_off() -> bool:
            cutoff = (
                operation_schedule.equilibrium_stop_after_hv_off
                if operation_schedule is not None else None
            )
            if (
                cutoff is None
                or hv_off_time_s is None
                or operation_hv_scale > 0.0
                or operation_flux_scale > 0.0
                or t - hv_off_time_s < max(cutoff.window_s, cutoff.min_time_s)
                or t - last_operation_time_s < cutoff.window_s
            ):
                return False
            max_delta_V = window_span(t - cutoff.window_s)
            voltage_scale_V = _nominal_voltage_scale_V(self.model)
            return max_delta_V <= cutoff.relative_tolerance * voltage_scale_V

        if resume_state is None:
            record(0.0, 0.0, 0.0)
            save_due_snapshots()
        if isinstance(physical_stop_policy, StepCountStop) and physical_stop_policy.max_steps == 0:
            completed = True
            stop_reason = "step_count_reached"
        if (
            isinstance(stop_policy, WallClockStop)
            and not completed
            and wall_time_before_transient_s + perf_counter() - transient_started
            >= stop_policy.max_wall_time_s
        ):
            stop_reason = "wall_clock_limit_reached"
            completed = False
        if progress is not None:
            progress(0.0)

        while not completed and stop_reason != "wall_clock_limit_reached" and (t < horizon_s - 1e-12 or (
            operation_schedule is not None
            and next_operation < len(operation_schedule.events)
            and operation_schedule.events[next_operation].time_s <= horizon_s + 1e-12
            and operation_schedule.events[next_operation].time_s <= t + 1e-12
        )):
            targets = [horizon_s]
            if next_snapshot < len(requested_snapshots):
                targets.append(requested_snapshots[next_snapshot])
            if (
                operation_schedule is not None
                and next_operation < len(operation_schedule.events)
            ):
                targets.append(operation_schedule.events[next_operation].time_s)
            target = min(value for value in targets if value >= t - 1e-12)
            dt_try = min(max(dt, ctl.dt_min_s), ctl.dt_max_s, target - t)
            if dt_try <= 0.0:
                if (
                    operation_schedule is not None
                    and next_operation < len(operation_schedule.events)
                    and abs(operation_schedule.events[next_operation].time_s - t) <= 1e-12
                ):
                    event = operation_schedule.events[next_operation]
                    if (
                        equilibrium_hv_off_triggered
                        and event.hv_scale == 0.0
                        and event.flux_scale is None
                    ):
                        next_operation += 1
                        save_due_snapshots()
                        continue
                    if event.hv_scale is not None:
                        previous_hv_scale = operation_hv_scale
                        operation_hv_scale = event.hv_scale
                        if previous_hv_scale > 0.0 and operation_hv_scale == 0.0:
                            hv_off_time_s = float(t)
                    if event.flux_scale is not None:
                        operation_flux_scale = event.flux_scale
                    V = apply_model_operations(
                        hv_scale=operation_hv_scale,
                        flux_scale=operation_flux_scale,
                        potential_V=V,
                        trigger="scheduled",
                        time_s=t,
                    )
                    event_E = np.abs(gap_fields(V))
                    event_change = (pending_split_event_change if pending_split_event_change is not None
                        else float(np.max(np.abs(event_E - previous_E)) / self.model.E0))
                    previous_E = event_E
                    record(t, 0.0, event_change)
                    if event.hv_scale is not None or event.flux_scale is not None:
                        last_operation_time_s = t
                    applied_operation_events.append({
                        "time_s": float(t),
                        "hv_scale": float(operation_hv_scale),
                        "flux_scale": float(operation_flux_scale),
                        "trigger": "scheduled",
                    })
                    next_operation += 1
                    check_equilibrium_hv_off()
                    save_due_snapshots()
                    continue
                save_due_snapshots()
                continue

            attempt_index = 0
            while True:
                if (
                    isinstance(stop_policy, WallClockStop)
                    and wall_time_before_transient_s + perf_counter() - transient_started
                    >= stop_policy.max_wall_time_s
                ):
                    stop_reason = "wall_clock_limit_reached"
                    completed = False
                    dt = dt_try
                    break
                attempt_index += 1
                attempt_started = perf_counter()
                solve_elapsed = 0.0
                field_elapsed = 0.0
                advances = []

                def advance(state, step_dt, stage):
                    if split_solver is not None:
                        if timing_callback is None:
                            return split_solver.step(state, step_dt, **split_controls).state
                        entry = {"stage": stage, "dt_s": step_dt}
                        try:
                            report = split_solver.step(state, step_dt, **split_controls)
                        except RuntimeError:
                            # No completed report exists; never invent work or
                            # current certificates for a failed advance.
                            advances.append({**entry, "status": "failed", "solver": {}})
                            raise
                        advances.append({**entry, "status": "completed",
                                         "solver": report.timing_details()})
                        return report.state
                    if timing_callback is None:
                        return self.model.implicit_step(state, step_dt)
                    entry = {"stage": stage, "dt_s": step_dt}
                    try:
                        report = self.model.implicit_step_report(state, step_dt)
                    except ImplicitStepFailure as error:
                        advances.append({**entry, "status": "failed",
                                         "solver": dict(error.diagnostics)})
                        raise
                    advances.append({**entry, "status": "completed",
                                     "solver": dict(report.diagnostics)})
                    return report.potential_V

                try:
                    solve_started = perf_counter()
                    old_state = V if split_state is None else split_state
                    full_step = advance(old_state, dt_try, "full")
                    half_dt = 0.5 * dt_try
                    midpoint = advance(old_state, half_dt, "first_half")
                    candidate = advance(midpoint, half_dt, "second_half")
                    solve_elapsed = perf_counter() - solve_started
                except RuntimeError as error:
                    solve_elapsed = perf_counter() - solve_started
                    if timing_callback is not None:
                        timing_callback({
                            "event": "solver_attempt",
                            "step_index": accepted_steps + 1,
                            "attempt_index": attempt_index,
                            "simulated_time_s": float(t),
                            "dt_s": float(dt_try),
                            "elapsed_s": solve_elapsed,
                            "status": "solver_error",
                            "details": {
                                "error": str(error), "implicit_solve_s": solve_elapsed,
                                **_step_doubling_timing(advances),
                            },
                        })
                    if dt_try <= ctl.dt_min_s * (1.0 + 1e-12):
                        raise
                    dt_try = max(ctl.dt_min_s, dt_try * ctl.shrink_factor)
                    continue

                field_started = perf_counter()
                if split_state is None:
                    new_E = np.abs(self.model.gap_effective_fields(candidate))
                    error_scale = ctl.potential_atol_V + ctl.potential_rtol * np.maximum(
                        np.abs(V), np.abs(candidate)
                    )
                    potential_error = float(np.max(np.abs(candidate - full_step) / error_scale))
                    field_error = _normalized_gap_field_error(self.model, V, full_step, candidate, ctl)
                    signed_change = (_signed_gap_field_change(self.model, V, candidate)
                                     if ctl.enforce_max_gap_field_change else None)
                else:
                    before = split_solver.fields(split_state)
                    after = split_solver.fields(candidate)
                    new_E = np.abs(after)
                    active = _active_gap_mask(self.model, after.shape)
                    g = split_solver.geometry
                    difference = candidate.correction_V.astype(np.longdouble) - full_step.correction_V
                    error_scale = ctl.potential_atol_V + ctl.potential_rtol * np.maximum(
                        np.abs(split_state.reference_V.astype(np.longdouble) + split_state.correction_V),
                        np.abs(candidate.reference_V.astype(np.longdouble) + candidate.correction_V),
                    )
                    potential_error = float(np.max(np.abs(difference) / error_scale))
                    field_difference = (difference[g.upper_nodes] - difference[g.lower_nodes]) / self.model.gap
                    field_error = 0.0
                    if ctl.gap_field_atol_V_m is not None:
                        field_scale = ctl.gap_field_atol_V_m + ctl.gap_field_rtol * np.maximum(
                            np.abs(before), np.abs(after),
                        )
                        field_error = float(np.max(
                            np.abs(field_difference[active]) / field_scale[active], initial=0,
                        ))
                    signed_excursion, change = _split_gap_field_excursions(
                        self.model, g, split_state, candidate,
                    )
                    signed_change = signed_excursion if ctl.enforce_max_gap_field_change else None
                field_elapsed = perf_counter() - field_started
                if split_state is None:
                    change = float(np.max(np.abs(new_E - previous_E)) / self.model.E0)
                step_error = max(potential_error, field_error)
                temporal_ok = (
                    np.isfinite(potential_error) and np.isfinite(field_error)
                    and step_error <= 1.0
                )
                field_change_ok = (
                    signed_change is None or (
                        np.isfinite(signed_change)
                        and signed_change <= ctl.max_gap_field_change_fraction
                    )
                )
                accepted_attempt = temporal_ok and field_change_ok
                attempt_status = (
                    "accepted" if accepted_attempt else
                    "rejected_temporal_error" if not temporal_ok else
                    "rejected_field_change"
                )
                if timing_callback is not None:
                    timing_callback({
                        "event": "solver_attempt",
                        "step_index": accepted_steps + 1,
                        "attempt_index": attempt_index,
                        "simulated_time_s": float(t),
                        "dt_s": float(dt_try),
                        "elapsed_s": perf_counter() - attempt_started,
                        "status": attempt_status,
                        "details": {
                            "implicit_solve_s": solve_elapsed,
                            "field_update_s": field_elapsed,
                            "relative_field_change": change,
                            "field_change_limit": ctl.max_gap_field_change_fraction,
                            "signed_active_field_change": signed_change,
                            "enforce_max_gap_field_change": ctl.enforce_max_gap_field_change,
                            "normalized_temporal_error": step_error,
                            "normalized_potential_error": potential_error,
                            "normalized_gap_field_error": field_error,
                            "gap_field_atol_V_m": ctl.gap_field_atol_V_m,
                            "gap_field_rtol": ctl.gap_field_rtol,
                            "potential_atol_V": ctl.potential_atol_V,
                            "potential_rtol": ctl.potential_rtol,
                            **_step_doubling_timing(advances),
                        },
                    })
                if accepted_attempt:
                    break
                if dt_try <= ctl.dt_min_s * (1.0 + 1e-12):
                    if temporal_ok and not field_change_ok:
                        raise RuntimeError(
                            f"hard gap-field change limit exceeded at the minimum or event-limited "
                            f"timestep: t={t:.9g} s, dt={dt_try:.9g} s, "
                            f"change={signed_change:.6g}, limit={ctl.max_gap_field_change_fraction:.6g}"
                        )
                    raise RuntimeError(
                        f"temporal error tolerance exceeded at the minimum or event-limited "
                        f"timestep: t={t:.9g} s, dt={dt_try:.9g} s, normalized error={step_error:.6g}"
                    )
                dt_try = max(ctl.dt_min_s, dt_try * ctl.shrink_factor)

            if stop_reason == "wall_clock_limit_reached":
                break
            terminal_charge = (
                terminal_recorder.accepted_charge(old_state, midpoint, candidate, dt_try)
                if terminal_recorder is not None else None
            )
            if split_state is None:
                V = candidate
            else:
                split_state = candidate
                V = split_state.rounded_potential_V()
            previous_E = new_E
            t = target if dt_try == target - t else t + dt_try
            accepted_steps += 1
            record(t, dt_try, change, terminal_charge)
            if (
                operation_schedule is not None
                and next_operation < len(operation_schedule.events)
                and abs(operation_schedule.events[next_operation].time_s - t) <= 1e-12
            ):
                event = operation_schedule.events[next_operation]
                if (
                    equilibrium_hv_off_triggered
                    and event.hv_scale == 0.0
                    and event.flux_scale is None
                ):
                    next_operation += 1
                    event = None
                if event is None:
                    pass
                else:
                    if event.hv_scale is not None:
                        previous_hv_scale = operation_hv_scale
                        operation_hv_scale = event.hv_scale
                        if previous_hv_scale > 0.0 and operation_hv_scale == 0.0:
                            hv_off_time_s = float(t)
                    if event.flux_scale is not None:
                        operation_flux_scale = event.flux_scale
                    V = apply_model_operations(
                        hv_scale=operation_hv_scale,
                        flux_scale=operation_flux_scale,
                        potential_V=V,
                        trigger="scheduled",
                        time_s=t,
                    )
                    event_E = np.abs(gap_fields(V))
                    event_change = (pending_split_event_change if pending_split_event_change is not None
                        else float(np.max(np.abs(event_E - previous_E)) / self.model.E0))
                    previous_E = event_E
                    record(t, 0.0, event_change)
                    if event.hv_scale is not None or event.flux_scale is not None:
                        last_operation_time_s = t
                    applied_operation_events.append({
                        "time_s": float(t),
                        "hv_scale": float(operation_hv_scale),
                        "flux_scale": float(operation_flux_scale),
                        "trigger": "scheduled",
                    })
                    next_operation += 1
            if isinstance(physical_stop_policy, StepCountStop) and accepted_steps >= physical_stop_policy.max_steps:
                save_due_snapshots()
                stop_reason = "step_count_reached"
                completed = True
                break
            check_equilibrium_hv_off()
            save_due_snapshots()

            if check_equilibrium_stop_after_hv_off():
                stop_reason = "equilibrium_after_hv_off"
                completed = True
                stopped_at_hv_equilibrium = True
                break

            if last_operation_time_s == t or hv_off_time_s == t:
                dt = ctl.dt_initial_s
            else:
                grow = (
                    step_error <= 0.25
                    and change <= min(ctl.grow_below_fraction, ctl.max_gap_field_change_fraction)
                )
                dt = min(ctl.dt_max_s, dt_try * ctl.growth_factor) if grow else dt_try
            if progress is not None:
                progress(t / horizon_s if horizon_s else 1.0)

            if (
                isinstance(physical_stop_policy, EquilibriumStop)
                and t >= physical_stop_policy.min_time_s
                and t != last_operation_time_s and t != hv_off_time_s
            ):
                density_atol = physical_stop_policy.current_density_atol_A_m3
                surface_atol = physical_stop_policy.surface_current_atol_A_m2
                rtol = physical_stop_policy.local_current_rtol
                if density_atol is not None or surface_atol is not None or rtol:
                    balanced = scaled_stationary_current_balance(
                        self.model, V,
                        density_atol=0.0 if density_atol is None else density_atol,
                        surface_atol=0.0 if surface_atol is None else surface_atol,
                        rtol=rtol,
                        split_state=split_state,
                    )
                else:
                    balanced = (
                        (stationary_residual_inf_A(self.model, V) if split_state is None
                         else split_solver.stationary_residual_inf_A(split_state))
                        <= physical_stop_policy.residual_inf_A
                    )
                equilibrium_hits = equilibrium_hits + 1 if balanced else 0
                pending_operation = (
                    operation_schedule is not None
                    and next_operation < len(operation_schedule.events)
                )
                if equilibrium_hits >= physical_stop_policy.consecutive_steps and not pending_operation:
                    stable = stability_window_s is None
                    if stability_window_s is not None:
                        start_s = t - stability_window_s
                        if start_s >= max(last_operation_time_s, hv_off_time_s or 0.0):
                            span = window_span(start_s)
                            stable = span <= physical_stop_policy.stability_atol_V
                    if stable:
                        stop_reason = "equilibrium_reached"
                        completed = True
                        break

            if (
                isinstance(stop_policy, WallClockStop)
                and wall_time_before_transient_s + perf_counter() - transient_started
                >= stop_policy.max_wall_time_s
            ):
                stop_reason = "wall_clock_limit_reached"
                completed = False
                break

        final_time_s = float(t)
        if (
            isinstance(physical_stop_policy, FixedTimeStop)
            and stop_reason != "wall_clock_limit_reached"
        ):
            if not stopped_at_hv_equilibrium:
                completed = abs(final_time_s - physical_stop_policy.end_time_s) <= 1e-9 * max(1.0, physical_stop_policy.end_time_s)
                stop_reason = "fixed_time_reached" if completed else "fixed_time_not_reached"
        elif (
            isinstance(physical_stop_policy, StepCountStop)
            and not completed
            and stop_reason != "wall_clock_limit_reached"
        ):
            stop_reason = "step_count_limit_horizon_reached"
        elif isinstance(stop_policy, WallClockStop) and not completed and stop_reason != "wall_clock_limit_reached":
            stop_reason = "simulated_time_horizon_reached"

        if progress is not None and completed:
            progress(1.0)

        resume_checkpoint = None
        if isinstance(stop_policy, WallClockStop) and stop_reason == "wall_clock_limit_reached":
            resume_checkpoint = {
                "version": 3 if split_stability else (2 if split_state is not None else 1),
                **({"stability_epoch_start_index": epoch_start} if split_stability else {}),
                "time_s": float(t),
                "next_dt_s": float(dt),
                "accepted_steps": int(accepted_steps),
                "operation_hv_scale": float(operation_hv_scale),
                "operation_flux_scale": float(operation_flux_scale),
                "next_operation_index": int(next_operation),
                "last_operation_time_s": float(last_operation_time_s),
                "hv_off_time_s": hv_off_time_s,
                "equilibrium_hv_off_triggered": bool(equilibrium_hv_off_triggered),
                "equilibrium_hits": int(equilibrium_hits),
                "applied_operation_events": list(applied_operation_events),
                "stopped_at_hv_equilibrium": bool(stopped_at_hv_equilibrium),
                "initial_state_source": initial_state_source,
                "initial_seed_provenance": initial_seed_provenance,
            }
        if simulation_code_digest() != self._simulation_input_digest:
            raise RuntimeError("simulation inputs changed during execution; result cannot be certified")
        result = SimulationResult(
            spec=self.spec,
            model=self.model,
            final_potential_V=V.copy(),
            potential_reference_V=None if split_state is None else split_state.reference_V,
            potential_correction_V=None if split_state is None else split_state.correction_V,
            snapshots=MappingProxyType({float(k): np.asarray(v, dtype=float).copy() for k, v in snapshots.items()}),
            times_s=np.asarray(times, dtype=float),
            accepted_dt_s=np.asarray(dts, dtype=float),
            max_gap_field_change_fraction=np.asarray(changes, dtype=float),
            potential_history_V=(
                potentials.array() if history_buffer == "disk"
                else (np.stack(potentials, axis=0) if potentials else None)
            ),
            end_time_s=final_time_s,
            stop_reason=stop_reason,
            completed=bool(completed),
            supersteps=int(np.count_nonzero(np.asarray(dts) > 0.0)),
            recording_policy=recording_policy,
            operation_schedule=operation_schedule,
            applied_operation_events=tuple(applied_operation_events),
            initial_state_source=initial_state_source,
            initial_seed_provenance=initial_seed_provenance,
            step3_status="idle",
            resume_checkpoint=resume_checkpoint,
            stability_correction_history_V=(
                None if resume_checkpoint is None or corrections is None else
                (corrections.array() if history_buffer == "disk" else np.stack(corrections))
            ),
            simulation_input_digest=self._simulation_input_digest,
            resolved_execution_signature=execution_signature,
            execution_environment=environment,
            effective_solver_settings={
                "integration": asdict(ctl),
                "backend": backend_policy,
                "potential_representation": representation,
                ("split_newton" if representation == "split" else "ordinary_newton"): newton_controls,
                **({"ordinary_linear": ordinary_linear} if ordinary_linear is not None else {}),
                "capacitance": capacitance_policy,
            },
            terminal_reaction_history=(terminal_recorder.arrays() if terminal_recorder is not None else None),
        )
        if timing_callback is not None:
            timing_callback({
                "event": "transient_complete",
                "step_index": accepted_steps,
                "simulated_time_s": final_time_s,
                "elapsed_s": perf_counter() - transient_started,
                "status": stop_reason,
                "details": {"completed": bool(completed)},
            })
        self._check_execution_configuration(execution_signature)
        return result

    def solve_stationary(
        self, initial_potential_V=None, *,
        tol_V: float | None = None, max_iter: int | None = None,
        continuation_dt_s: float | None = None, continuation_max_steps: int | None = None,
    ) -> StationarySimulationResult:
        """Evaluate the stationary root with optional bounded split continuation."""

        if simulation_code_digest() != self._simulation_input_digest:
            raise RuntimeError("simulation inputs changed after model construction; rebuild the model")
        execution_signature = self._begin_execution()
        continuation = None
        if continuation_dt_s is None and continuation_max_steps is None:
            solved: StationaryEQSResult = solve_stationary_eqs(
                self.model, initial_potential_V, tol_V=tol_V, max_iter=max_iter
            )
            voltage, iterations, residual = solved.potential_V, solved.iterations, solved.residual_inf_A
        else:
            if continuation_dt_s is None or continuation_max_steps is None:
                raise ValueError("specify both continuation_dt_s and continuation_max_steps")
            seed = initial_potential_V
            settings = self.backend.numerical_policy(self.spec.cfg)["solver"]
            if seed is None:
                threshold = settings.get("split_reference_min_conductance_S")
                seed = self.model.initial_split_state(
                    min_conductance_S=None if threshold is None else float(threshold),
                )
            if not isinstance(seed, SplitVoltageState):
                ref = np.asarray(seed, dtype=float).copy()
                if ref.shape != (self.model.N,):
                    raise ValueError("stationary continuation seed has incompatible shape")
                ref[self.model.fixed_idx] = self.model.fixed_V
                threshold = settings.get("split_reference_min_conductance_S")
                seed = (SplitVoltageState.from_reference(ref) if threshold is None
                        else equipotential_reference_state(self.model, ref, float(threshold)))
            controls = split_newton_controls(settings)
            if tol_V is not None:
                controls["voltage_atol_V"] = tol_V
            if max_iter is not None:
                controls["max_iter"] = max_iter
            continuation = SplitEQSSolver(self.model).continue_stationary(
                seed, dt_s=continuation_dt_s, max_steps=continuation_max_steps, **controls,
            )
            stationary = continuation.stationary
            voltage = stationary.state.rounded_potential_V()
            iterations, residual = stationary.iterations, stationary.free_residual_inf_A
        if simulation_code_digest() != self._simulation_input_digest:
            raise RuntimeError("simulation inputs changed during execution; result cannot be certified")
        self._check_execution_configuration(execution_signature)
        return StationarySimulationResult(
            spec=self.spec, model=self.model, potential_V=voltage.copy(),
            iterations=iterations, residual_inf_A=residual, continuation=continuation,
        )


def execute_point(
    point: SimulationPointSpec,
    stop_policy: StopPolicy,
    *,
    recording_policy: RecordingPolicy | None = None,
    operation_schedule: OperationSchedule | None = None,
    initial_potential_V=None,
    initial_mesh_nodes: Mapping[str, object] | None = None,
    initial_state_source: str = "provided",
    initial_seed_provenance: Mapping[str, object] | None = None,
    resume_state: Mapping[str, object] | None = None,
    progress=None,
    timing_callback=None,
) -> SimulationResult:
    """Execute one fixed phase-space point to completion."""
    build_started = perf_counter()
    simulation = SlowRPCSimulation(point)
    if initial_mesh_nodes is not None:
        current_mesh = (
            ("x_nodes_m", simulation.model.x),
            ("z_nodes_m", simulation.model.z),
        )
        for key, current in current_mesh:
            seeded = np.asarray(initial_mesh_nodes.get(key), dtype=float)
            current = np.asarray(current, dtype=float)
            if seeded.shape != current.shape or not np.allclose(
                seeded, current, rtol=0.0, atol=1e-12
            ):
                raise ValueError(
                    f"final-state seed mesh {key} does not match point {point.point_id!r}"
                )
    if timing_callback is not None:
        model = simulation.model
        conductance = getattr(model, "G", None)
        capacitance = getattr(model, "C", None)
        timing_callback({
            "event": "model_build",
            "elapsed_s": perf_counter() - build_started,
            "details": {
                "unknowns": int(model.N),
                "free_unknowns": int(len(model.free_idx)),
                "fixed_unknowns": int(len(model.fixed_idx)),
                "conductance_matrix_nnz": int(conductance.nnz) if conductance is not None else None,
                "capacitance_matrix_nnz": int(capacitance.nnz) if capacitance is not None else None,
                "mesh_nodes": {
                    axis: int(len(getattr(model, axis)))
                    for axis in ("x", "y", "z") if hasattr(model, axis)
                },
                "model_constructor_phases_s": model.construction_diagnostics(),
            },
        })
    return simulation.run_transient(
        stop_policy=stop_policy,
        recording_policy=recording_policy or RecordingPolicy.final_only(),
        operation_schedule=operation_schedule,
        initial_potential_V=initial_potential_V,
        initial_state_source=initial_state_source,
        initial_seed_provenance=initial_seed_provenance,
        resume_state=resume_state,
        wall_time_before_transient_s=perf_counter() - build_started,
        progress=progress,
        timing_callback=timing_callback,
    )




