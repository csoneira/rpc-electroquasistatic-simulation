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
"""

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Mapping

import numpy as np

from .eqs_solver import (
    StationaryEQSResult,
    solve_stationary_eqs,
    stationary_residual_inf_A,
)
from .model2d_nodal import RPC2DNodalTemporal
from .operating_points import case_definitions, case_end_time, default_snapshot_times
from .rpc_environment import build_rpc_world_environment
from .rpc_world import RPCWorldSetup, build_rpc_world_mesh, build_rpc_world_setup


@dataclass(frozen=True)
class WorldRPCSpec:
    """One ordinary RPC phase-space point using the canonical WORLD builder."""

    cfg: dict
    point_id: str
    label: str
    rho_ohm_cm: float
    rate_hz_cm2: float
    layout: str
    spacer_shape: str


@dataclass(frozen=True)
class DirectRPC2DSpec:
    """Explicit-grid phase-space point for controlled planar validations."""

    cfg: dict
    point_id: str
    label: str
    x_nodes_m: np.ndarray
    z_nodes_m: np.ndarray
    rho_ohm_m: float
    rate_hz_cm2: float
    layout: str = "aligned"
    spacer_shape: str = "disk"


@dataclass(frozen=True)
class LayeredGlassRPC2DSpec:
    """Explicit-grid point with plate-specific thicknesses/resistivities."""

    cfg: dict
    point_id: str
    label: str
    x_nodes_m: np.ndarray
    z_nodes_m: np.ndarray
    plate_thicknesses_mm: tuple[float, ...]
    plate_rho_ohm_cm: tuple[float, ...]
    rate_hz_cm2: float
    layout: str = "aligned"
    spacer_shape: str = "disk"


SimulationPoint = WorldRPCSpec | DirectRPC2DSpec | LayeredGlassRPC2DSpec
SimulationSpec = SimulationPoint


@dataclass(frozen=True)
class PhaseSpaceRegion:
    """Finite set of independent simulation points to be executed and analysed."""

    region_id: str
    points: tuple[SimulationPoint, ...]
    metadata: Mapping[str, object] | None = None

    def __post_init__(self):
        if not self.region_id:
            raise ValueError("region_id must be non-empty")
        if not self.points:
            raise ValueError("phase-space region must contain at least one point")
        ids = [point.point_id for point in self.points]
        if len(set(ids)) != len(ids):
            raise ValueError("point_id values must be unique inside a phase-space region")


@dataclass(frozen=True)
class FixedTimeStop:
    """Advance physical supersteps until a requested physical time is reached."""

    end_time_s: float

    def __post_init__(self):
        if not np.isfinite(self.end_time_s) or self.end_time_s < 0.0:
            raise ValueError("end_time_s must be finite and non-negative")


@dataclass(frozen=True)
class EquilibriumStop:
    """Advance physical supersteps until stationary EQS residual convergence."""

    residual_inf_A: float = 1e-10
    min_time_s: float = 0.0
    max_time_s: float = 1e6
    consecutive_steps: int = 2

    def __post_init__(self):
        if not np.isfinite(self.residual_inf_A) or self.residual_inf_A <= 0.0:
            raise ValueError("residual_inf_A must be finite and positive")
        if not np.isfinite(self.min_time_s) or self.min_time_s < 0.0:
            raise ValueError("min_time_s must be finite and non-negative")
        if not np.isfinite(self.max_time_s) or self.max_time_s <= 0.0:
            raise ValueError("max_time_s must be finite and positive")
        if self.min_time_s > self.max_time_s:
            raise ValueError("min_time_s must not exceed max_time_s")
        if self.consecutive_steps <= 0:
            raise ValueError("consecutive_steps must be positive")


StopPolicy = FixedTimeStop | EquilibriumStop


@dataclass(frozen=True)
class RecordingPolicy:
    """Primitive outputs retained while one point is advanced.

    Final potential and cheap timestep/convergence diagnostics are always kept.
    Large histories are opt-in so broad phase-space scans do not pay the memory
    cost of outputs their analysis will never use.
    """

    record_potential_history: bool = False
    record_gap_field_history: bool = False
    record_current_density_history: bool = False
    record_stationary_residual_history: bool = False
    snapshot_times_s: tuple[float, ...] = ()

    def __post_init__(self):
        if any((not np.isfinite(t) or t < 0.0) for t in self.snapshot_times_s):
            raise ValueError("snapshot_times_s must be finite and non-negative")
        if tuple(sorted(set(self.snapshot_times_s))) != self.snapshot_times_s:
            raise ValueError("snapshot_times_s must be unique and sorted")

    @classmethod
    def final_only(cls, *, snapshot_times_s=()) -> "RecordingPolicy":
        return cls(snapshot_times_s=tuple(float(t) for t in snapshot_times_s))

    @classmethod
    def temporal_analysis(cls, *, snapshot_times_s=()) -> "RecordingPolicy":
        return cls(
            record_gap_field_history=True,
            record_current_density_history=True,
            snapshot_times_s=tuple(float(t) for t in snapshot_times_s),
        )

    @classmethod
    def full_state_history(cls, *, snapshot_times_s=()) -> "RecordingPolicy":
        return cls(
            record_potential_history=True,
            record_gap_field_history=True,
            record_current_density_history=True,
            record_stationary_residual_history=True,
            snapshot_times_s=tuple(float(t) for t in snapshot_times_s),
        )


@dataclass(frozen=True)
class AdaptiveTimeControl:
    dt_min_s: float
    dt_initial_s: float
    dt_max_s: float
    growth_factor: float
    shrink_factor: float
    max_gap_field_change_fraction: float
    grow_below_fraction: float

    @classmethod
    def from_cfg(cls, cfg: dict) -> "AdaptiveTimeControl":
        block = cfg["temporal2d"].get("adaptive_time", {})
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
        )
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
        return out


@dataclass(frozen=True)
class SimulationResult:
    """Finished primitive result for one phase-space point."""

    spec: SimulationPoint
    model: RPC2DNodalTemporal
    final_potential_V: np.ndarray
    snapshots: Mapping[float, np.ndarray]
    times_s: np.ndarray
    accepted_dt_s: np.ndarray
    max_gap_field_change_fraction: np.ndarray
    gap_effective_fields_V_m: np.ndarray | None
    gap_current_density_A_cm2: np.ndarray | None
    potential_history_V: np.ndarray | None
    stationary_residual_inf_A: np.ndarray | None
    end_time_s: float
    stop_reason: str
    completed: bool
    supersteps: int
    recording_policy: RecordingPolicy
    initial_state_source: str = "model_default"
    step3_status: str = "idle"

    @property
    def V(self) -> np.ndarray:
        return self.final_potential_V

    @property
    def case(self) -> str:
        return self.spec.point_id

    @property
    def label(self) -> str:
        return self.spec.label

    @property
    def layout(self) -> str:
        return self.spec.layout

    @property
    def spacer_shape(self) -> str:
        return self.spec.spacer_shape


PointResult = SimulationResult


@dataclass(frozen=True)
class RegionResult:
    region: PhaseSpaceRegion
    point_results: tuple[PointResult, ...]

    def by_id(self) -> Mapping[str, PointResult]:
        return MappingProxyType({result.spec.point_id: result for result in self.point_results})


@dataclass(frozen=True)
class StationarySimulationResult:
    """Primitive output of a direct canonical stationary Step-2 solve."""

    spec: SimulationPoint
    model: RPC2DNodalTemporal
    potential_V: np.ndarray
    gap_effective_fields_V_m: np.ndarray
    gap_current_density_A_cm2: np.ndarray
    iterations: int
    residual_inf_A: float

    @property
    def V(self) -> np.ndarray:
        return self.potential_V


def spec_from_case(cfg: dict, case: str, layout: str, spacer_shape: str) -> WorldRPCSpec:
    label, rho_ohm_cm, rate_hz_cm2 = case_definitions(cfg)[case]
    return WorldRPCSpec(
        cfg=cfg,
        point_id=case,
        label=label,
        rho_ohm_cm=float(rho_ohm_cm),
        rate_hz_cm2=float(rate_hz_cm2),
        layout=str(layout),
        spacer_shape=str(spacer_shape),
    )


def build_model(spec: SimulationPoint) -> RPC2DNodalTemporal:
    """Construct the production model for one fixed simulation point."""

    if isinstance(spec, LayeredGlassRPC2DSpec):
        from .validation_layered_stack import LayeredGlassRPC2DNodalTemporal

        return LayeredGlassRPC2DNodalTemporal(
            np.asarray(spec.x_nodes_m, dtype=float),
            np.asarray(spec.z_nodes_m, dtype=float),
            layout=spec.layout,
            spacer_shape=spec.spacer_shape,
            plate_thicknesses_mm=np.asarray(spec.plate_thicknesses_mm, dtype=float),
            plate_rho_ohm_cm=np.asarray(spec.plate_rho_ohm_cm, dtype=float),
            flux_Hz_cm2=float(spec.rate_hz_cm2),
            cfg=spec.cfg,
        )

    if isinstance(spec, DirectRPC2DSpec):
        return RPC2DNodalTemporal(
            np.asarray(spec.x_nodes_m, dtype=float),
            np.asarray(spec.z_nodes_m, dtype=float),
            spec.layout,
            spec.spacer_shape,
            float(spec.rho_ohm_m),
            float(spec.rate_hz_cm2),
            spec.cfg,
        )

    if not isinstance(spec, WorldRPCSpec):
        raise TypeError(f"unsupported simulation point {type(spec)!r}")

    rho_ohm_m = float(spec.rho_ohm_cm) / 100.0
    setup = build_rpc_world_setup(spec.cfg, spec.layout, spec.spacer_shape, rho_ohm_m)
    environment = build_rpc_world_environment(setup.world, setup.materials, spec.cfg)
    world = replace(setup.world, environment=environment)
    x_nodes, z_nodes = build_rpc_world_mesh(spec.cfg, setup, spec.layout, spec.spacer_shape)
    return RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        spec.layout,
        spec.spacer_shape,
        rho_ohm_m,
        float(spec.rate_hz_cm2),
        spec.cfg,
        world=world,
        materials=setup.materials,
    )


class SlowRPCSimulation:
    """Canonical orchestration facade for one fixed slow-RPC phase-space point."""

    def __init__(self, spec: SimulationPoint):
        self.spec = spec
        self.model = build_model(spec)

    @classmethod
    def from_world_setup(
        cls,
        spec: WorldRPCSpec,
        setup: RPCWorldSetup,
        *,
        mesh_nodes: tuple[np.ndarray, np.ndarray] | None = None,
    ) -> "SlowRPCSimulation":
        """Build a canonical simulation from a deliberately prepared WORLD.

        Geometry studies may alter WORLD while retaining the production model
        and execution mechanics. Keeping that construction behind this facade
        prevents study drivers from importing or instantiating solver internals.
        """

        if not isinstance(spec, WorldRPCSpec):
            raise TypeError("prepared WORLD studies require WorldRPCSpec")
        if not isinstance(setup, RPCWorldSetup):
            raise TypeError("setup must be RPCWorldSetup")

        materials = dict(setup.materials)
        environment = build_rpc_world_environment(setup.world, materials, spec.cfg)
        world = replace(setup.world, environment=environment)
        prepared = replace(setup, world=world, materials=materials)
        if mesh_nodes is None:
            x_nodes, z_nodes = build_rpc_world_mesh(
                spec.cfg,
                prepared,
                spec.layout,
                spec.spacer_shape,
            )
        else:
            x_nodes = np.asarray(mesh_nodes[0], dtype=float)
            z_nodes = np.asarray(mesh_nodes[1], dtype=float)

        instance = cls.__new__(cls)
        instance.spec = spec
        instance.model = RPC2DNodalTemporal(
            x_nodes,
            z_nodes,
            spec.layout,
            spec.spacer_shape,
            float(spec.rho_ohm_cm) / 100.0,
            float(spec.rate_hz_cm2),
            spec.cfg,
            world=world,
            materials=materials,
        )
        return instance

    def _primitive_observables(self, V: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        effective = np.asarray(self.model.gap_effective_fields(V), dtype=float)
        deposition = self.model.deposition_result(V)
        current_density = np.asarray(deposition.gap_current_density_A_cm2, dtype=float)
        return effective, current_density

    def run_transient(
        self,
        *,
        end_time_s: float | None = None,
        stop_policy: StopPolicy | None = None,
        recording_policy: RecordingPolicy | None = None,
        initial_potential_V=None,
        checkpoints=None,
        progress=None,
    ) -> SimulationResult:
        """Advance repeated physical supersteps until the stop policy completes.

        One accepted superstep is Step 1 deposition -> Step 2 EQS -> optional
        Step 3. Step 3 is currently idle/diagnostic-only and never feeds back.
        ``end_time_s`` remains as a compatibility shorthand for FixedTimeStop.

        ``initial_potential_V`` is an explicit preparation/initial-condition hook.
        When omitted, the production model's ordinary initial state is used.
        """

        if stop_policy is None:
            if end_time_s is None:
                raise ValueError("either end_time_s or stop_policy is required")
            stop_policy = FixedTimeStop(float(end_time_s))
        elif end_time_s is not None:
            raise ValueError("pass either end_time_s or stop_policy, not both")

        if recording_policy is None:
            recording_policy = RecordingPolicy.temporal_analysis()

        horizon_s = stop_policy.end_time_s if isinstance(stop_policy, FixedTimeStop) else stop_policy.max_time_s

        if checkpoints is None and recording_policy == RecordingPolicy.temporal_analysis():
            requested_snapshots = list(default_snapshot_times(horizon_s))
        else:
            requested_snapshots = list(recording_policy.snapshot_times_s)
            if checkpoints is not None:
                requested_snapshots.extend(float(t) for t in checkpoints)
        requested_snapshots = sorted(set(requested_snapshots))
        if requested_snapshots and (
            requested_snapshots[0] < 0.0 or requested_snapshots[-1] > horizon_s + 1e-12
        ):
            raise ValueError("snapshot/checkpoint times must lie inside the simulated interval")

        ctl = AdaptiveTimeControl.from_cfg(self.spec.cfg)
        dt = ctl.dt_initial_s
        if initial_potential_V is None:
            V = self.model.initial_state()
            initial_state_source = "model_default"
        else:
            V = np.asarray(initial_potential_V, dtype=float).copy()
            if V.shape != (self.model.N,):
                raise ValueError("initial_potential_V has incompatible shape")
            if np.any(~np.isfinite(V)):
                raise ValueError("initial_potential_V must be finite")
            V[self.model.fixed_idx] = self.model.fixed_V
            initial_state_source = "provided"

        previous_E = np.abs(self.model.gap_effective_fields(V))
        snapshots: dict[float, np.ndarray] = {}
        times: list[float] = []
        dts: list[float] = []
        changes: list[float] = []
        fields: list[np.ndarray] = []
        currents: list[np.ndarray] = []
        potentials: list[np.ndarray] = []
        residuals: list[float] = []
        t = 0.0
        next_snapshot = 0
        equilibrium_hits = 0
        stop_reason = "fixed_time_reached" if isinstance(stop_policy, FixedTimeStop) else "max_time_reached"
        completed = isinstance(stop_policy, FixedTimeStop)

        def record(time_s: float, accepted_dt_s: float, change: float) -> None:
            times.append(float(time_s))
            dts.append(float(accepted_dt_s))
            changes.append(float(change))
            if recording_policy.record_potential_history:
                potentials.append(V.copy())
            if recording_policy.record_gap_field_history or recording_policy.record_current_density_history:
                E, j = self._primitive_observables(V)
                if recording_policy.record_gap_field_history:
                    fields.append(E.copy())
                if recording_policy.record_current_density_history:
                    currents.append(j.copy())
            if recording_policy.record_stationary_residual_history:
                residuals.append(stationary_residual_inf_A(self.model, V))

        def save_due_snapshots() -> None:
            nonlocal next_snapshot
            while next_snapshot < len(requested_snapshots) and t >= requested_snapshots[next_snapshot] - 1e-12:
                snapshots[float(requested_snapshots[next_snapshot])] = V.copy()
                next_snapshot += 1

        record(0.0, 0.0, 0.0)
        save_due_snapshots()
        if progress is not None:
            progress(0.0)

        while t < horizon_s - 1e-12:
            target = requested_snapshots[next_snapshot] if next_snapshot < len(requested_snapshots) else horizon_s
            dt_try = min(dt, target - t, horizon_s - t)
            if dt_try <= 0.0:
                save_due_snapshots()
                continue

            while True:
                try:
                    candidate = self.model.implicit_step(V, dt_try)
                except RuntimeError:
                    if dt_try <= ctl.dt_min_s * (1.0 + 1e-12):
                        raise
                    dt_try = max(ctl.dt_min_s, dt_try * ctl.shrink_factor)
                    continue

                new_E = np.abs(self.model.gap_effective_fields(candidate))
                change = float(np.max(np.abs(new_E - previous_E)) / self.model.E0)
                if change <= ctl.max_gap_field_change_fraction or dt_try <= ctl.dt_min_s * (1.0 + 1e-12):
                    break
                dt_try = max(ctl.dt_min_s, dt_try * ctl.shrink_factor)

            V = candidate
            previous_E = new_E
            t += dt_try
            record(t, dt_try, change)
            save_due_snapshots()

            dt = min(ctl.dt_max_s, dt_try * ctl.growth_factor) if change < ctl.grow_below_fraction else dt_try
            if progress is not None:
                progress(t / horizon_s if horizon_s else 1.0)

            if isinstance(stop_policy, EquilibriumStop) and t >= stop_policy.min_time_s:
                residual = stationary_residual_inf_A(self.model, V)
                equilibrium_hits = equilibrium_hits + 1 if residual <= stop_policy.residual_inf_A else 0
                if equilibrium_hits >= stop_policy.consecutive_steps:
                    stop_reason = "equilibrium_reached"
                    completed = True
                    break

        final_time_s = float(t)
        if isinstance(stop_policy, FixedTimeStop):
            completed = abs(final_time_s - stop_policy.end_time_s) <= 1e-9 * max(1.0, stop_policy.end_time_s)
            stop_reason = "fixed_time_reached" if completed else "fixed_time_not_reached"

        return SimulationResult(
            spec=self.spec,
            model=self.model,
            final_potential_V=V.copy(),
            snapshots=MappingProxyType({float(k): np.asarray(v, dtype=float).copy() for k, v in snapshots.items()}),
            times_s=np.asarray(times, dtype=float),
            accepted_dt_s=np.asarray(dts, dtype=float),
            max_gap_field_change_fraction=np.asarray(changes, dtype=float),
            gap_effective_fields_V_m=np.stack(fields, axis=0) if fields else None,
            gap_current_density_A_cm2=np.stack(currents, axis=0) if currents else None,
            potential_history_V=np.stack(potentials, axis=0) if potentials else None,
            stationary_residual_inf_A=np.asarray(residuals, dtype=float) if residuals else None,
            end_time_s=final_time_s,
            stop_reason=stop_reason,
            completed=bool(completed),
            supersteps=max(0, len(times) - 1),
            recording_policy=recording_policy,
            initial_state_source=initial_state_source,
            step3_status="idle",
        )

    def solve_stationary(self, initial_potential_V=None, *, tol_V: float = 1e-8, max_iter: int = 60) -> StationarySimulationResult:
        """Solve the canonical stationary nonlinear EQS problem directly."""

        solved: StationaryEQSResult = solve_stationary_eqs(
            self.model, initial_potential_V, tol_V=tol_V, max_iter=max_iter
        )
        E, j = self._primitive_observables(solved.potential_V)
        return StationarySimulationResult(
            spec=self.spec,
            model=self.model,
            potential_V=solved.potential_V.copy(),
            gap_effective_fields_V_m=E.copy(),
            gap_current_density_A_cm2=j.copy(),
            iterations=solved.iterations,
            residual_inf_A=solved.residual_inf_A,
        )


def execute_point(
    point: SimulationPoint,
    stop_policy: StopPolicy,
    *,
    recording_policy: RecordingPolicy | None = None,
    initial_potential_V=None,
    progress=None,
) -> PointResult:
    """Execute one fixed phase-space point to completion."""

    return SlowRPCSimulation(point).run_transient(
        stop_policy=stop_policy,
        recording_policy=recording_policy or RecordingPolicy.final_only(),
        initial_potential_V=initial_potential_V,
        progress=progress,
    )


def execute_region(
    region: PhaseSpaceRegion,
    stop_policy: StopPolicy | Mapping[str, StopPolicy],
    *,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None = None,
    initial_potential_V: Mapping[str, np.ndarray] | None = None,
    progress=None,
) -> RegionResult:
    """Execute every independent point in a finite phase-space region."""

    results: list[PointResult] = []
    total = len(region.points)
    for index, point in enumerate(region.points):
        point_stop = stop_policy[point.point_id] if isinstance(stop_policy, Mapping) else stop_policy
        if isinstance(recording_policy, Mapping):
            point_recording = recording_policy.get(point.point_id, RecordingPolicy.final_only())
        else:
            point_recording = recording_policy or RecordingPolicy.final_only()
        point_initial = (
            initial_potential_V.get(point.point_id)
            if initial_potential_V is not None
            else None
        )

        def point_progress(fraction, *, base=index, pid=point.point_id):
            if progress is not None:
                progress((base + fraction) / total, pid)

        results.append(
            execute_point(
                point,
                point_stop,
                recording_policy=point_recording,
                initial_potential_V=point_initial,
                progress=point_progress,
            )
        )
    return RegionResult(region=region, point_results=tuple(results))


def run_case(
    cfg: dict,
    case: str,
    layout: str,
    spacer_shape: str,
    *,
    end_time_s: float | None = None,
    checkpoints=None,
    progress=None,
) -> SimulationResult:
    """Backward-compatible convenience entry point for one named point."""

    spec = spec_from_case(cfg, case, layout, spacer_shape)
    if end_time_s is None:
        end_time_s = case_end_time(cfg, case)
    return SlowRPCSimulation(spec).run_transient(
        end_time_s=float(end_time_s), checkpoints=checkpoints, progress=progress
    )
