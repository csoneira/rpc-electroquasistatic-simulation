"""Bind the common microphysics input to an actual resolved EQS model.

Shared production-model adapter: native 2D and supported 3D. Construct once per fixed model
geometry and mesh, capture explicitly selected states after operations have
been applied. This is a safe owned snapshot/export path, not yet a mandatory
Newton callback. The caller supplies the actual time and state identity;
this adapter cannot infer time or whether a nonlinear trial was accepted.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup
from .deposition_contracts import DepositionError
from .step_00_mandatory_domain_geometry import (export_domain_geometry, export_domain_geometry_3d)
from .step_00_mandatory_fields import MicrophysicsFields
from .step_00_mandatory_state import (
    ElectricalCoordinateGrid, PotentialSnapshot, MicrophysicsState, _immutable,
)


def _readonly(array):
    a = np.ascontiguousarray(array)
    return np.frombuffer(a.tobytes(), dtype=a.dtype).reshape(a.shape)


@dataclass(frozen=True, eq=False)
class GapSamplingGeometry:
    """Numerical descriptors, not a detector geometry object.

    All gap-indexed arrays use (gap, *native_lateral_shape). Lateral
    positions use (...,2) global x,y. Nominal gap length is the existing
    solver's effective-field denominator, not inferred from rounded mesh
    coordinates. Patch area and blocked mask retain the actual discretized
    source convention, including fractional patches.
    """
    lateral_xy_m: np.ndarray
    lower_z_m: np.ndarray
    upper_z_m: np.ndarray
    gap_length_m: np.ndarray
    patch_area_m2: np.ndarray
    blocked: np.ndarray


@dataclass(frozen=True, eq=False)
class BoundMicrophysicsInput:
    """Common public input object; no optional charge/transport calculation."""
    fields: MicrophysicsFields
    gap_geometry: GapSamplingGeometry
    gap_voltage_drop_V: np.ndarray

    @property
    def state(self):
        return self.fields.state

    @property
    def domain_geometry(self):
        return self.fields.domain_geometry

    @property
    def time_s(self):
        return self.fields.time_s

    def HV(self, t=None):
        return self.fields.HV(t)

    def Phi(self, x, y, t=None):
        return self.fields.Phi(x, y, t)

    def V(self, x, y, z, t=None):
        return self.fields.V(x, y, z, t)

    def delta_V(self, upper_xyz, lower_xyz, t=None):
        return self.fields.delta_V(upper_xyz, lower_xyz, t)


def _commands(model):
    """Actual prescribed values, not nominal values or realized gas HV.

    Prefer explicit circuit terminal IDs. Legacy physical electrodes and
    finite-feed source contacts have stable surface/point IDs instead.
    Unnamed non-supply fixed boundaries are not reported as HV supplies.
    """
    fixed = dict(zip(model.fixed_idx, model.fixed_V))
    commands = {}
    is_3d = model.dimension == "3D"
    if is_3d:
        from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
        half = .5*detector_domain_y_mm(model.cfg)*1e-3
        lateral_rows = np.flatnonzero(np.abs(model.y) <= half+1e-12)

    def add(label, nodes):
        if not nodes or any(n not in fixed for n in nodes):
            raise DepositionError("terminal has no matching prescribed nodes")
        values = [float(fixed[n]) for n in nodes]
        if (not np.all(np.isfinite(values)) or any(v != values[0] for v in values)
                or (label in commands and commands[label] != values[0])):
            raise DepositionError("inconsistent applied terminal commands")
        commands[label] = values[0]

    for node, label in zip(model.fixed_idx, model.fixed_terminal_ids):
        if label is not None:
            add(label, [node])
    for s in model.world.surfaces:
        bc = s.boundary_condition
        if bc.get("type") != "dirichlet" or bc.get("terminal_id") is not None:
            continue
        if s.role not in ("electrode", "hv_source_terminal"):
            continue
        if s.orientation == "horizontal":
            row = int(np.argmin(np.abs(model.z-s.coordinate_m)))
            columns = np.flatnonzero((model.x >= s.span_min_m-1e-12)
                                     & (model.x <= s.span_max_m+1e-12))
            nodes = ([model.node(row, int(j), int(i)) for j in lateral_rows for i in columns]
                     if is_3d else [model.node(row, int(i)) for i in columns])
        else:
            col = int(np.argmin(np.abs(model.x-s.coordinate_m)))
            rows = np.flatnonzero((model.z >= s.span_min_m-1e-12)
                                  & (model.z <= s.span_max_m+1e-12))
            nodes = ([model.node(int(k), int(j), col) for j in lateral_rows for k in rows]
                     if is_3d else [model.node(int(j), col) for j in rows])
        add(s.surface_id, nodes)
    for q in model.world.points:
        bc = q.boundary_condition
        if (bc.get("type") == "dirichlet" and bc.get("terminal_id") is None
                and q.role == "hv_source_terminal"):
            i = int(np.argmin(np.abs(model.x-q.x_m)))
            j = int(np.argmin(np.abs(model.z-q.z_m)))
            if is_3d:
                point_y = float(model.cfg.get("hv_feed", {}).get("detector_tap_y_mm", 0.))*1e-3
                iy = int(np.argmin(np.abs(model.y-point_y)))
                add(q.point_id, [model.node(j, iy, i)])
            else:
                add(q.point_id, [model.node(j, i)])
    return commands


class MicrophysicsInputAdapter:
    """Cache fixed geometry and numerical descriptors of an existing model.

    No parallel WORLD construction. The exact model.world is the resolved
    geometry passed to EQS, including any section/DOMAIN clipping. The
    same capture signature and result apply to RPC2DSpatialModel and
    supported RPC3DSpatialModel geometries. Rebuild if model geometry,
    mesh or deposition support changes.
    """
    def __init__(self, model):
        # Lazy import at the boundary, avoiding a Step 1/Step 2 import cycle.
        from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d import RPC2DSpatialModel
        from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel
        if not isinstance(model, (RPC2DSpatialModel, RPC3DSpatialModel)):
            raise DepositionError("actual input adapter requires a native RPC model")
        self._model = model
        self._world = model.world
        self._deposition_geometry = model.deposition_geometry
        if model.dimension == "2D":
            clipped = "simulation_domain_m" in model.world.metadata
            setup = RPCWorldSetup(model.world, model.materials,
                                  simulation_domain=model.world if clipped else None)
            geometry = export_domain_geometry(setup, dimension="2D",
                                              represented_depth_m=model.depth)
            axes = (model.z, model.x)
            grid_kwargs = dict(u_m=model.x, represented_depth_m=model.depth,
                               section_id=geometry.geometry_id)
            lateral = geometry.frame.position_xyz_m(model.x, 0.)[..., :2]
        elif model.dimension == "3D":
            geometry = export_domain_geometry_3d(model)
            axes = (model.z, model.y, model.x)
            grid_kwargs = dict(x_m=model.x, y_m=model.y)
            lateral = np.stack(np.meshgrid(model.x, model.y, indexing="xy"), axis=-1)
        else:
            raise DepositionError("unsupported RPC model dimension")
        prefix = f"native-{model.dimension.lower()}-grid-v1"
        h = sha256(prefix.encode("ascii"))
        for a in axes:
            value = np.asarray(a, dtype="<f8")
            h.update(np.asarray([value.size], dtype="<i8").tobytes())
            h.update(value.tobytes())
        self.grid = ElectricalCoordinateGrid(
            geometry.geometry_id, prefix+":"+h.hexdigest(), model.z, **grid_kwargs)
        self.domain_geometry = geometry
        g = model.deposition_geometry
        shape = (model.n_gaps, *self.grid.lateral_shape)
        self._lower = _readonly(g.lower_nodes.reshape(shape))
        self._upper = _readonly(g.upper_nodes.reshape(shape))
        z = self.grid.z_m
        plane_size = int(np.prod(self.grid.lateral_shape))
        lower_z = z[self._lower//plane_size]
        upper_z = z[self._upper//plane_size]
        self.gap_geometry = GapSamplingGeometry(
            _immutable(lateral, "lateral coordinates"),
            _immutable(lower_z, "lower sample coordinates"),
            _immutable(upper_z, "upper sample coordinates"),
            _immutable(np.full(shape, model.gap), "gap length"),
            _immutable(g.patch_area_m2.reshape(shape), "source patch area"),
            _readonly(g.blocked_columns.reshape(shape)),
        )

    def _checked_voltage_arrays(self, voltage):
        """Validate geometry and prescribed operation before borrowing voltage."""
        from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
        m = self._model
        lateral_changed = (
            not np.array_equal(m.x, self.grid.u_m)
            or m.depth != self.grid.represented_depth_m
        ) if self.grid.dimension == "2D" else (
            not np.array_equal(m.x, self.grid.x_m)
            or not np.array_equal(m.y, self.grid.y_m)
        )
        if (m.world is not self._world or m.deposition_geometry is not self._deposition_geometry
                or m.dimension != self.grid.dimension or lateral_changed
                or not np.array_equal(m.z, self.grid.z_m)):
            raise DepositionError("model geometry or mesh changed; rebuild input adapter")
        if isinstance(voltage, SplitVoltageState):
            ref, corr = voltage.reference_V, voltage.correction_V
        else:
            ref, corr = np.asarray(voltage), None
        if ref.shape != (m.N,):
            raise DepositionError("voltage must match native EQS vector")
        if (not np.array_equal(ref[m.fixed_idx], m.fixed_V)
                or (corr is not None and np.any(corr[m.fixed_idx] != 0))):
            raise DepositionError("voltage disagrees with current prescribed operation")
        return ref, corr

    def _operation_flux_Hz_m2(self):
        m = self._model
        flux = (np.asarray(m.local_flux_Hz_cm2) if self.grid.dimension == "2D"
                else np.broadcast_to(m.flux_Hz_cm2, self.grid.lateral_shape))
        flux = flux*1e4
        if (flux.shape != self.grid.lateral_shape or flux.dtype.kind not in "iuf"
                or not np.all(np.isfinite(flux)) or np.any(flux<0.)):
            raise DepositionError("invalid native incident flux")
        return flux

    def sample_local_inputs(self, voltage):
        """Synchronously sample native float64 trial arrays, without a snapshot.

        Caller must not mutate the voltage, model or operation during this
        call. No borrowed voltage is retained; returned drops and flux own
        their numerical values. Full finite-value checks remain, but only
        selected gap-node values are promoted to extended precision. Do not
        use this interface as an archived or accepted-state identity record.
        """
        ref, corr = self._checked_voltage_arrays(voltage)
        for a in (ref,) if corr is None else (ref,corr):
            if (a.dtype != np.dtype(float) or a.shape != (self._model.N,)
                    or not np.all(np.isfinite(a))):
                raise DepositionError("local sampling requires finite native float64 voltage")
        with np.errstate(over="ignore",invalid="ignore"):
            drops = (ref[self._upper].astype(np.longdouble)
                     -ref[self._lower].astype(np.longdouble))
            if corr is not None:
                drops += (corr[self._upper].astype(np.longdouble)
                          -corr[self._lower].astype(np.longdouble))
        if not np.all(np.isfinite(drops)):
            raise DepositionError("potential difference is not finite")
        return drops,self._operation_flux_Hz_m2()

    def capture(self, voltage, *, time_s, state_id, state_kind):
        """Capture an owned ordinary/split voltage and actual operation.

        The model must already be at the supplied state's operation.
        This does not certify convergence or infer the time of the state.
        """
        ref,corr = self._checked_voltage_arrays(voltage)
        p = PotentialSnapshot(self.grid, ref.reshape(self.grid.shape),
                              None if corr is None else corr.reshape(self.grid.shape))
        state = MicrophysicsState(
            time_s, state_id, state_kind, p, _commands(self._model),
            self._operation_flux_Hz_m2(),
        )
        fields = MicrophysicsFields(state, self.domain_geometry)
        drops = _readonly(p.difference_V(self._upper, self._lower))
        return BoundMicrophysicsInput(fields, self.gap_geometry, drops)
