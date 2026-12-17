"""Mesh-independent finite-resolution K and first planar support adapter.

Coordinates are metres in a named orthonormal physical surface chart. The
geometry authority (future input interface adapter) must issue the DOMAIN identity
and charts. This module checks mutual consistency and full geometric overlap;
it does not certify caller-supplied charts against the actual detector.
Rectangles are the first supported tessellation, not a required interchange
format or a restriction on future surface adapters.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Mapping

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix

from .deposition_contracts import DepositionError
from .step_05_mandatory_kernel_projection import (
    ConservativeSurfaceOverlap, _matrix, _real_array, _finite,
    project_kernel_density,
)


def _identifier(value, label):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise DepositionError(f"{label} must be a nonempty stripped string")
    return value


def _coordinates(values, size, label):
    v = _real_array(values, label)
    if v.shape != (size,):
        raise DepositionError(f"{label} must contain {size} coordinates")
    return tuple(float(x) for x in v)


@dataclass(frozen=True)
class PlanarSurfaceChart:
    """Canonical physical frame, shared independently of any tessellation.

    r(u,v) = origin + u*axis_u + v*axis_v. Axes are orthonormal and
    dimensionless. Surface IDs distinguish coincident physical roles.
    A 2D represented strip uses its explicitly declared effective depth
    in the second chart coordinate, not an inferred three-dimensional shape.
    """

    geometry_id: str
    surface_id: str
    origin_m: tuple[float, float, float]
    axis_u: tuple[float, float, float]
    axis_v: tuple[float, float, float]

    def __post_init__(self):
        _identifier(self.geometry_id, "DOMAIN geometry ID")
        _identifier(self.surface_id, "surface ID")
        origin = _coordinates(self.origin_m, 3, "chart origin")
        u = _coordinates(self.axis_u, 3, "chart u axis")
        v = _coordinates(self.axis_v, 3, "chart v axis")
        if (not np.isclose(np.dot(u, u), 1., rtol=0., atol=1e-12)
                or not np.isclose(np.dot(v, v), 1., rtol=0., atol=1e-12)
                or not np.isclose(np.dot(u, v), 0., rtol=0., atol=1e-12)):
            raise DepositionError("chart axes must be orthonormal")
        object.__setattr__(self, "origin_m", origin)
        object.__setattr__(self, "axis_u", u)
        object.__setattr__(self, "axis_v", v)


@dataclass(frozen=True)
class RectangularPatch:
    """Positive-area rectangle on the canonical physical surface chart."""

    patch_id: str
    chart: PlanarSurfaceChart
    bounds_uv_m: tuple[float, float, float, float]

    def __post_init__(self):
        _identifier(self.patch_id, "patch ID")
        if not isinstance(self.chart, PlanarSurfaceChart):
            raise DepositionError("patch needs a planar surface chart")
        b = _coordinates(self.bounds_uv_m, 4, "patch bounds")
        u0, u1, v0, v1 = b
        area = (u1 - u0) * (v1 - v0)
        if not (u1 > u0 and v1 > v0 and isfinite(area) and area > 0):
            raise DepositionError("patch must have finite positive area")
        object.__setattr__(self, "bounds_uv_m", b)

    @property
    def area_m2(self):
        u0, u1, v0, v1 = self.bounds_uv_m
        return (u1 - u0) * (v1 - v0)


@dataclass(frozen=True)
class DiskExcludedPatch:
    """Rectangle minus the union of disk footprints, in chart coordinates.

    Bounds describe the nominal dual patch, not an equivalent-area rectangle.
    The existing native projected-area quadrature supplies the active measure.
    Only positive-area patches enter a physical layout. This descriptor does
    not by itself authenticate the disks against a resolved DOMAIN.
    """

    patch_id: str
    chart: PlanarSurfaceChart
    bounds_uv_m: tuple[float, float, float, float]
    disks_uvr_m: tuple[tuple[float, float, float], ...]
    _area_m2: float = field(init=False, repr=False)

    def __post_init__(self):
        nominal = RectangularPatch(self.patch_id, self.chart, self.bounds_uv_m)
        disks = tuple(sorted(set(_coordinates(d, 3, "excluded disk")
                                 for d in self.disks_uvr_m)))
        if not disks or any(r <= 0. for _, _, r in disks):
            raise DepositionError("excluded disks require positive radii")
        area = _disk_active_area(nominal.bounds_uv_m,disks)
        if not isfinite(area) or not 0. < area <= nominal.area_m2:
            raise DepositionError("disk-excluded patch must have finite positive active area")
        object.__setattr__(self, "bounds_uv_m", nominal.bounds_uv_m)
        object.__setattr__(self, "disks_uvr_m", disks)
        object.__setattr__(self, "_area_m2", area)

    @property
    def area_m2(self):
        return self._area_m2


def _disk_active_area(bounds, disks):
    # Reuse the native pure geometrical measure, not a solver operation.
    # A fully excluded intersection has zero area, unlike a physical patch.
    from mrpc_sim.stage1_run.step_2_eqs_evolution.projected_area import active_patch_areas
    u0,u1,v0,v1 = bounds
    return float(active_patch_areas((u0,u1),(v0,v1),disks=disks)[0,0])


def _disk_intersection_area(a,b):
    # Caller certifies a common chart and identical disk exclusion measure.
    au0,au1,av0,av1 = a.bounds_uv_m
    bu0,bu1,bv0,bv1 = b.bounds_uv_m
    u0,u1,v0,v1 = max(au0,bu0),min(au1,bu1),max(av0,bv0),min(av1,bv1)
    if u1<=u0 or v1<=v0:
        return 0.
    return _disk_active_area((u0,u1,v0,v1),a.disks_uvr_m)


def _intersection_area(a, b):
    au0, au1, av0, av1 = a.bounds_uv_m
    bu0, bu1, bv0, bv1 = b.bounds_uv_m
    du = min(au1, bu1) - max(au0, bu0)
    dv = min(av1, bv1) - max(av0, bv0)
    return du * dv if du > 0 and dv > 0 else 0.


def _groups(patches):
    out = {}
    for i, patch in enumerate(patches):
        out.setdefault(patch.chart.surface_id, []).append((i, patch))
    return out


@dataclass(frozen=True)
class PlanarPatchLayout:
    """Ordered, non-overlapping physical patches; no EQS nodes or mesh IDs.

    Distinct surfaces may have identical lateral coordinates. Within one
    surface all patches must use the exact same canonical chart. An omitted
    region is not silently filled. Coverage is checked against the other
    tessellation at transfer, and against DOMAIN by the future adapter.
    """

    geometry_id: str
    role: str
    patches: tuple[RectangularPatch | DiskExcludedPatch, ...]

    def __post_init__(self):
        _identifier(self.geometry_id, "DOMAIN geometry ID")
        if self.role not in ("source", "receiver"):
            raise DepositionError("layout role must be source or receiver")
        patches = tuple(self.patches)
        if not patches or any(not isinstance(p, (RectangularPatch, DiskExcludedPatch))
                              for p in patches):
            raise DepositionError("layout needs supported planar patches")
        if len({p.patch_id for p in patches}) != len(patches):
            raise DepositionError("patch IDs must be unique within a layout")
        if any(p.chart.geometry_id != self.geometry_id for p in patches):
            raise DepositionError("patch DOMAIN geometry differs from layout")
        for group in _groups(patches).values():
            chart = group[0][1].chart
            first = group[0][1]
            # One exclusion measure per surface. Nominal interiors must
            # remain disjoint, even if an overlap would lie inside a disk.
            if isinstance(first, DiskExcludedPatch):
                if any(not isinstance(p, DiskExcludedPatch)
                       or p.disks_uvr_m != first.disks_uvr_m for _, p in group):
                    raise DepositionError("inconsistent disk exclusion measure on one surface")
            elif any(isinstance(p, DiskExcludedPatch) for _, p in group):
                raise DepositionError("inconsistent disk exclusion measure on one surface")
            active = []
            for _, p in sorted(group, key=lambda item: item[1].bounds_uv_m[0]):
                if p.chart != chart:
                    raise DepositionError("inconsistent canonical chart on one surface")
                u0 = p.bounds_uv_m[0]
                active = [a for a in active if a.bounds_uv_m[1] > u0]
                if any(_intersection_area(a, p) > 0 for a in active):
                    raise DepositionError("overlapping patch interiors on one surface")
                active.append(p)
        object.__setattr__(self, "patches", patches)

    @property
    def area_m2(self):
        return np.array([p.area_m2 for p in self.patches])


def planar_surface_overlap(input_layout, target_layout, *, allow_nonmatching_disk=False):
    """Compute physical overlap on common planar charts and measures.

    Disk-excluded partitions default to exact matched transfer. Explicit
    opt-in integrates nonmatching intersections minus the shared disk union.
    The existing strict marginal coverage check applies without rescaling.
    No cross-surface transfer, chart transformation, area renormalization
    or partial-coverage extrapolation. The simple interval sweep is a setup
    algorithm; a more scalable spatial index can be substituted later.
    """
    if not isinstance(allow_nonmatching_disk,bool):
        raise DepositionError("allow_nonmatching_disk must be boolean")
    if not isinstance(input_layout, PlanarPatchLayout) or not isinstance(
            target_layout, PlanarPatchLayout):
        raise DepositionError("planar overlap requires planar patch layouts")
    if (input_layout.geometry_id != target_layout.geometry_id
            or input_layout.role != target_layout.role):
        raise DepositionError("layout DOMAIN geometry or role mismatch")
    old, new = _groups(input_layout.patches), _groups(target_layout.patches)
    if old.keys() != new.keys():
        raise DepositionError("physical surface identities differ")
    rows, cols, areas = [], [], []
    for sid, target in new.items():
        source = old[sid]
        if source[0][1].chart != target[0][1].chart:
            raise DepositionError("canonical surface chart differs")
        a,b = source[0][1],target[0][1]
        disk_support = isinstance(a,DiskExcludedPatch) or isinstance(b,DiskExcludedPatch)
        if disk_support:
            if (not isinstance(a,DiskExcludedPatch) or not isinstance(b,DiskExcludedPatch)
                    or a.disks_uvr_m!=b.disks_uvr_m):
                raise DepositionError("disk exclusion measures differ")
            by_bounds = {p.bounds_uv_m:(i,p) for i,p in source}
            matched = (len(source)==len(target)
                       and set(by_bounds)=={p.bounds_uv_m for _,p in target})
            if matched:
                for j,t in target:
                    i,p = by_bounds[t.bounds_uv_m]
                    if p.area_m2!=t.area_m2:
                        raise DepositionError("matched disk-excluded areas differ")
                    rows.append(j)
                    cols.append(i)
                    areas.append(p.area_m2)
                continue
            if not allow_nonmatching_disk:
                raise DepositionError("disk-excluded overlap requires matched nominal partitions")
        source = sorted(source, key=lambda item: item[1].bounds_uv_m[0])
        cursor, active = 0, []
        for j, t in sorted(target, key=lambda item: item[1].bounds_uv_m[0]):
            lo, hi = t.bounds_uv_m[:2]
            # Target upper bounds need not be monotone. Already admitted
            # source rectangles are retained until their right edge expires;
            # exact intersection handles sources beyond this target's edge.
            while cursor < len(source) and source[cursor][1].bounds_uv_m[0] < hi:
                active.append(source[cursor])
                cursor += 1
            active = [(i, s) for i, s in active if s.bounds_uv_m[1] > lo]
            for i, s in active:
                area = (_disk_intersection_area(s,t) if disk_support
                        else _intersection_area(s,t))
                if not isfinite(area) or area<0.:
                    raise DepositionError("invalid physical overlap area")
                if area > 0:
                    rows.append(j)
                    cols.append(i)
                    areas.append(area)
    matrix = coo_matrix((areas, (rows, cols)),
                        shape=(len(target_layout.patches), len(input_layout.patches)))
    return ConservativeSurfaceOverlap(
        matrix, input_area_m2=input_layout.area_m2,
        target_area_m2=target_layout.area_m2,
    )


class PhysicalPlanarKernel:
    """Signed cell-pair-averaged K [C/(event m²)] before EQS assembly.

    Event basis is unconditional per incident event: per-gap channel or
    one primary event. Labels specify the convention; the future F/A
    binding must verify that channel coverage and flux agree with it.
    Validity and provenance are required declarations, not proof of physics
    validity or authorization to extrapolate. The optional state ID binds
    a state-specific evaluation, to be checked by the future solver adapter.
    Public matrix access returns copies, independent of caller buffers.
    """

    def __init__(self, K_sigma_C_m2_per_event, *, source, receiver,
                 event_basis, provenance, validity, state_id=None,
                 components: Mapping[str, object] | None = None):
        if (not isinstance(source, PlanarPatchLayout)
                or not isinstance(receiver, PlanarPatchLayout)
                or source.role != "source" or receiver.role != "receiver"):
            raise DepositionError("K requires source and receiver layouts")
        if source.geometry_id != receiver.geometry_id:
            raise DepositionError("K layouts must refer to the same DOMAIN geometry")
        if event_basis not in ("incident_per_gap", "incident_primary"):
            raise DepositionError("unsupported incident event basis")
        self._source, self._receiver = source, receiver
        self._event_basis = event_basis
        self._provenance = _identifier(provenance, "provenance")
        self._validity = _identifier(validity, "validity declaration")
        self._state_id = None if state_id is None else _identifier(state_id, "state ID")
        shape = (len(receiver.patches), len(source.patches))
        self._matrix = _matrix(K_sigma_C_m2_per_event, shape, "physical K")
        self._components = {}
        if components is not None:
            if not isinstance(components, Mapping):
                raise DepositionError("components must map names to matrices")
            for name, value in components.items():
                _identifier(name, "component ID")
                self._components[name] = _matrix(value, shape, f"component {name}")
        if self._components:
            total = csc_matrix(shape, dtype=float)
            scale = abs(self._matrix)
            for value in self._components.values():
                total = total + value
                scale = scale + abs(value)
            _finite(total, "component sum")
            _finite(scale, "component scale")
            diff = abs(_finite(total - self._matrix, "component residual"))
            # Relative to per-entry signed contribution magnitudes, not
            # one global scale or an arbitrary absolute density floor.
            if np.any((diff - 1e-12 * scale).data > 0):
                raise DepositionError("signed components do not sum to physical K")

    @property
    def source(self):
        return self._source

    @property
    def receiver(self):
        return self._receiver

    @property
    def event_basis(self):
        return self._event_basis

    @property
    def provenance(self):
        return self._provenance

    @property
    def validity(self):
        return self._validity

    @property
    def state_id(self):
        return self._state_id

    @property
    def K_sigma_C_m2_per_event(self):
        return self._matrix.copy()

    @property
    def component_ids(self):
        return tuple(self._components)

    def component_matrix(self, name):
        return self._components[name].copy()

    def column_charge_C(self, component=None):
        k = self._matrix if component is None else self._components[component]
        return _finite(np.asarray(self.receiver.area_m2 @ k).ravel(),
                       "integrated column charge")


def project_physical_planar_kernel(kernel, *, source, receiver, allow_nonmatching_disk=False):
    """Transfer finite-resolution K between verified matching planar layouts.

    The output retains the original event, state and validity declarations.
    This is still a physical kernel, not an EQS-assembled operator. Do not
    use this cell-pair averaging path to reconstruct an exact local delta.
    """
    if not isinstance(kernel, PhysicalPlanarKernel):
        raise DepositionError("projection requires a physical planar kernel")
    sr = planar_surface_overlap(kernel.source, source,
                                allow_nonmatching_disk=allow_nonmatching_disk)
    rr = planar_surface_overlap(kernel.receiver, receiver,
                                allow_nonmatching_disk=allow_nonmatching_disk)
    def project(k):
        return project_kernel_density(k, source=sr, receiver=rr)
    return PhysicalPlanarKernel(
        project(kernel._matrix), source=source, receiver=receiver,
        event_basis=kernel.event_basis, provenance=kernel.provenance,
        validity=kernel.validity, state_id=kernel.state_id,
        components={name: project(k) for name, k in kernel._components.items()},
    )
