from __future__ import annotations

"""Canonical full-stack simulation facade.

Scientific studies, validation jobs and scans should enter the production
physics through this module rather than constructing ``RPC2DNodalTemporal`` or
implementing their own time/Newton loops.

The core returns primitive simulation state/observables and solver diagnostics.
Study-level reductions, comparisons, validation metrics and plotting belong in
``mrpc_analysis``.
"""

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Mapping

import numpy as np

from .eqs_solver import StationaryEQSResult, solve_stationary_eqs
from .model2d_nodal import RPC2DNodalTemporal
from .rpc_environment import build_rpc_world_environment
from .rpc_world import build_rpc_world_mesh, build_rpc_world_setup
from .runner import case_definitions, case_end_time, default_snapshot_times


@dataclass(frozen=True)
class WorldRPCSpec:
    """Canonical physical/numerical specification for the ordinary RPC WORLD."""

    cfg: dict
    point_id: str
    label: str
    rho_ohm_cm: float
    rate_hz_cm2: float
    layout: str
    spacer_shape: str


@dataclass(frozen=True)
class DirectRPC2DSpec:
    """Explicit-grid RPC specification for controlled planar validations.

    This is intentionally still routed through the same production model and
    Step-2 solvers. It exists for validation cases whose published geometry is
    represented by a tiny exact-interface mesh rather than the standard WORLD
    mesh policy.
    """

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
    """Explicit-grid RPC with plate-specific thicknesses/resistivities.

    Some published rate-capability comparisons vary individual plate thickness
    or bulk resistivity within one stack. This spec keeps that geometry/material
    variation inside the canonical simulation facade while reusing the same
    deposition physics and Step-2 numerical solvers as all other production
    simulations.
    """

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


SimulationSpec = WorldRPCSpec | DirectRPC2DSpec | LayeredGlassRPC2DSpec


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
    """Primitive transient output of the canonical simulator.

    No study-specific averages, comparisons, fit metrics or plots are stored
    here. ``gap_effective_fields_V_m`` and ``gap_current_density_A_cm2`` are
    primitive per-step observables retained so analysis can reproduce historical
    summaries without rerunning the solver.
    """

    spec: SimulationSpec
    model: RPC2DNodalTemporal
    final_potential_V: np.ndarray
    snapshots: Mapping[float, np.ndarray]
    times_s: np.ndarray
    accepted_dt_s: np.ndarray
    max_gap_field_change_fraction: np.ndarray
    gap_effective_fields_V_m: np.ndarray
    gap_current_density_A_cm2: np.ndarray
    end_time_s: float

    @property
    def V(self) -> np.ndarray:
        """Compatibility alias for the final potential vector."""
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


@dataclass(frozen=True)
class StationarySimulationResult:
    """Primitive output of a canonical stationary Step-2 solve."""

    spec: SimulationSpec
    model: RPC2DNodalTemporal
    potential_V: np.ndarray
    gap_effective_fields_V_m: np.ndarray
    gap_current_density_A_cm2: np.ndarray
    iterations: int
    residual_inf_A: float

    @property
    def V(self) -> np.ndarray:
        return self.potential_V



def spec_from_case(
    cfg: dict,
    case: str,
    layout: str,
    spacer_shape: str,
) -> WorldRPCSpec:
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



def build_model(spec: SimulationSpec) -> RPC2DNodalTemporal:
    """Construct the production model for one simulation specification."""

    if isinstance(spec, LayeredGlassRPC2DSpec):
        # Imported lazily so the ordinary production path does not depend on the
        # validation geometry adapter unless that explicit spec is requested.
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
        raise TypeError(f"unsupported simulation spec {type(spec)!r}")

    rho_ohm_m = float(spec.rho_ohm_cm) / 100.0
    setup = build_rpc_world_setup(
        spec.cfg,
        spec.layout,
        spec.spacer_shape,
        rho_ohm_m,
    )
    environment = build_rpc_world_environment(
        setup.world,
        setup.materials,
        spec.cfg,
    )
    world = replace(setup.world, environment=environment)
    x_nodes, z_nodes = build_rpc_world_mesh(
        spec.cfg,
        setup,
        spec.layout,
        spec.spacer_shape,
    )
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
    """Canonical orchestration facade for the slow RPC electrical model."""

    def __init__(self, spec: SimulationSpec):
        self.spec = spec
        self.model = build_model(spec)

    def _primitive_observables(self, V: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        effective = np.asarray(self.model.gap_effective_fields(V), dtype=float)
        deposition = self.model.deposition_result(V)
        current_density = np.asarray(
            deposition.gap_current_density_A_cm2,
            dtype=float,
        )
        return effective, current_density

    def run_transient(
        self,
        *,
        end_time_s: float,
        checkpoints=None,
        progress=None,
    ) -> SimulationResult:
        """Run the canonical adaptive implicit transient simulation."""

        end_time_s = float(end_time_s)
        if not np.isfinite(end_time_s) or end_time_s < 0.0:
            raise ValueError("end_time_s must be finite and non-negative")

        checkpoints = sorted(
            set(
                [0.0, end_time_s]
                + list(
                    default_snapshot_times(end_time_s)
                    if checkpoints is None
                    else checkpoints
                )
            )
        )
        if checkpoints[0] < 0.0 or checkpoints[-1] > end_time_s + 1e-12:
            raise ValueError("checkpoints must lie inside the simulated interval")

        ctl = AdaptiveTimeControl.from_cfg(self.spec.cfg)
        dt = ctl.dt_initial_s
        V = self.model.initial_state()
        previous_E = np.abs(self.model.gap_effective_fields(V))
        snapshots: dict[float, np.ndarray] = {0.0: V.copy()}
        times: list[float] = []
        dts: list[float] = []
        changes: list[float] = []
        fields: list[np.ndarray] = []
        current_density: list[np.ndarray] = []
        t = 0.0
        next_checkpoint = 1

        def record(time_s: float, accepted_dt_s: float, change: float) -> None:
            E, j = self._primitive_observables(V)
            times.append(float(time_s))
            dts.append(float(accepted_dt_s))
            changes.append(float(change))
            fields.append(E.copy())
            current_density.append(j.copy())

        record(0.0, 0.0, 0.0)
        if progress is not None:
            progress(0.0)

        while t < end_time_s - 1e-12:
            target = (
                checkpoints[next_checkpoint]
                if next_checkpoint < len(checkpoints)
                else end_time_s
            )
            dt_try = min(dt, target - t, end_time_s - t)

            if dt_try <= 0.0:
                snapshots[float(target)] = V.copy()
                next_checkpoint += 1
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
                if (
                    change <= ctl.max_gap_field_change_fraction
                    or dt_try <= ctl.dt_min_s * (1.0 + 1e-12)
                ):
                    break
                dt_try = max(ctl.dt_min_s, dt_try * ctl.shrink_factor)

            V = candidate
            previous_E = new_E
            t += dt_try
            record(t, dt_try, change)

            if change < ctl.grow_below_fraction:
                dt = min(ctl.dt_max_s, dt_try * ctl.growth_factor)
            else:
                dt = dt_try

            if progress is not None:
                progress(t / end_time_s if end_time_s else 1.0)

            if (
                next_checkpoint < len(checkpoints)
                and t >= checkpoints[next_checkpoint] - 1e-12
            ):
                snapshots[float(checkpoints[next_checkpoint])] = V.copy()
                next_checkpoint += 1

        return SimulationResult(
            spec=self.spec,
            model=self.model,
            final_potential_V=V.copy(),
            snapshots=MappingProxyType(
                {float(k): np.asarray(v, dtype=float).copy() for k, v in snapshots.items()}
            ),
            times_s=np.asarray(times, dtype=float),
            accepted_dt_s=np.asarray(dts, dtype=float),
            max_gap_field_change_fraction=np.asarray(changes, dtype=float),
            gap_effective_fields_V_m=np.stack(fields, axis=0),
            gap_current_density_A_cm2=np.stack(current_density, axis=0),
            end_time_s=end_time_s,
        )

    def solve_stationary(
        self,
        initial_potential_V=None,
        *,
        tol_V: float = 1e-8,
        max_iter: int = 60,
    ) -> StationarySimulationResult:
        """Solve the canonical stationary nonlinear EQS problem."""

        solved: StationaryEQSResult = solve_stationary_eqs(
            self.model,
            initial_potential_V,
            tol_V=tol_V,
            max_iter=max_iter,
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
    """Convenience entry point for one named canonical operating point."""

    spec = spec_from_case(cfg, case, layout, spacer_shape)
    if end_time_s is None:
        end_time_s = case_end_time(cfg, case)
    return SlowRPCSimulation(spec).run_transient(
        end_time_s=float(end_time_s),
        checkpoints=checkpoints,
        progress=progress,
    )
