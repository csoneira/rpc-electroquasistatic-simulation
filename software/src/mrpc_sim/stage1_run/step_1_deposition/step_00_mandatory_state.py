"""input interface numerical input contract, independent of microscopic closures.

A snapshot records one actual accepted or trial state. DOMAIN and mesh
identities are supplied by the future authoritative geometry/state adapter;
these declarations do not themselves certify detector membership. Native
2D section coordinates (z,u) and 3D coordinates (z,y,x) use SI. No physics
is advanced and no state history is constructed here.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np

from .deposition_contracts import DepositionError


def _identifier(value, label):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise DepositionError(f"{label} must be a nonempty stripped string")
    return value


def _real(value, label):
    a = np.asarray(value)
    if a.dtype.kind not in "iuf":
        raise DepositionError(f"{label} must be real numeric data")
    a = np.asarray(a, dtype=float)
    if not np.all(np.isfinite(a)):
        raise DepositionError(f"{label} must be finite")
    return a


def _scalar(value, label):
    a = _real(value, label)
    if a.ndim != 0:
        raise DepositionError(f"{label} must be scalar")
    return float(a)


def validate_state_identity(time_s, state_id, state_kind):
    """Validate F's scalar state declaration without allocating a snapshot."""
    time = _scalar(time_s, "time")
    if time < 0:
        raise DepositionError("time must be nonnegative")
    _identifier(state_id, "state ID")
    if not isinstance(state_kind, str) or state_kind not in ("accepted", "trial"):
        raise DepositionError("state kind must be accepted or trial")
    return time


def _immutable(value, label):
    """Owned immutable numeric buffer, not a mutable array with a flag."""
    a = _real(value, label)
    return np.frombuffer(a.tobytes(order="C"), dtype=float).reshape(a.shape)


def _axis(value, label):
    a = _immutable(value, label)
    if a.ndim != 1 or a.size < 2 or not np.all(a[1:] > a[:-1]):
        raise DepositionError(f"{label} must be a strictly increasing coordinate vector")
    return a


@dataclass(frozen=True, eq=False)
class ElectricalCoordinateGrid:
    """Native nodal grid; axis order is explicit, never inferred from shape.

    For a 2D section u is the native lateral coordinate, not necessarily
    global x. The section_id and depth describe the declared reduction;
    the actual section-to-WORLD mapping belongs to the DOMAIN adapter.
    3D uses global x,y,z and no represented depth.
    """
    geometry_id: str
    mesh_id: str
    z_m: np.ndarray
    x_m: np.ndarray | None = None
    y_m: np.ndarray | None = None
    u_m: np.ndarray | None = None
    represented_depth_m: float | None = None
    section_id: str | None = None

    def __post_init__(self):
        _identifier(self.geometry_id, "DOMAIN geometry ID")
        _identifier(self.mesh_id, "mesh ID")
        object.__setattr__(self, "z_m", _axis(self.z_m, "z axis"))
        if self.u_m is not None:
            if self.x_m is not None or self.y_m is not None:
                raise DepositionError("2D section must use u, not global x/y axes")
            _identifier(self.section_id, "section ID")
            d = _scalar(self.represented_depth_m, "represented depth")
            if d <= 0:
                raise DepositionError("represented depth must be positive")
            object.__setattr__(self, "represented_depth_m", d)
            object.__setattr__(self, "u_m", _axis(self.u_m, "u axis"))
        else:
            if (self.x_m is None or self.y_m is None
                    or self.represented_depth_m is not None or self.section_id is not None):
                raise DepositionError("3D grid requires x/y axes and no section/depth")
            object.__setattr__(self, "x_m", _axis(self.x_m, "x axis"))
            object.__setattr__(self, "y_m", _axis(self.y_m, "y axis"))

    @property
    def dimension(self):
        return "2D" if self.u_m is not None else "3D"

    @property
    def axis_order(self):
        return ("z", "u") if self.dimension == "2D" else ("z", "y", "x")

    @property
    def shape(self):
        if self.dimension == "2D":
            return (self.z_m.size, self.u_m.size)
        return (self.z_m.size, self.y_m.size, self.x_m.size)

    @property
    def lateral_shape(self):
        return self.shape[1:]


@dataclass(frozen=True, eq=False)
class PotentialSnapshot:
    """Owned read-only nodal voltage, optionally retaining a split pair.

    Native arrays have the grid's explicit shape, not implicit axis
    inference. Flat indices use C order. A rounded sum is for inspection;
    differences subtract reference and correction separately in extended
    precision. Only selected values are promoted for difference sampling.
    """
    grid: ElectricalCoordinateGrid
    reference_V: np.ndarray
    correction_V: np.ndarray | None = None

    def __post_init__(self):
        if not isinstance(self.grid, ElectricalCoordinateGrid):
            raise DepositionError("potential requires a coordinate grid")
        ref = _immutable(self.reference_V, "potential reference")
        if ref.shape != self.grid.shape:
            raise DepositionError("potential shape does not match native grid")
        object.__setattr__(self, "reference_V", ref)
        if self.correction_V is not None:
            corr = _immutable(self.correction_V, "potential correction")
            if corr.shape != ref.shape:
                raise DepositionError("split potential shapes differ")
            object.__setattr__(self, "correction_V", corr)

    @property
    def is_split(self):
        return self.correction_V is not None

    def rounded_potential_V(self):
        """Inspection only; for differences use difference_V."""
        if not self.is_split:
            return self.reference_V
        with np.errstate(over="ignore", invalid="ignore"):
            result = self.reference_V + self.correction_V
        return _immutable(result, "rounded potential")

    def _indices(self, values):
        a = np.asarray(values)
        if (a.dtype.kind not in "iu" or np.any(a < 0)
                or np.any(a >= self.reference_V.size)):
            raise DepositionError("potential indices must be valid integer C-order indices")
        return a.astype(np.intp, copy=False)

    def difference_V(self, upper, lower):
        """V[upper] - V[lower] with split precision; scalar or matched arrays."""
        u, l = self._indices(upper), self._indices(lower)
        if u.shape != l.shape:
            raise DepositionError("potential index arrays must have matching shapes")
        ref = self.reference_V.ravel()
        result = ref[u].astype(np.longdouble) - ref[l].astype(np.longdouble)
        if self.is_split:
            corr = self.correction_V.ravel()
            result = result + (corr[u].astype(np.longdouble) - corr[l].astype(np.longdouble))
        if not np.all(np.isfinite(result)):
            raise DepositionError("potential difference is not finite")
        return result


@dataclass(frozen=True, eq=False)
class MicrophysicsState:
    """input interface public numerical snapshot for one actual electrical state.

    HV_V holds named applied terminal commands, not realized gas voltage.
    flux_Hz_m2 is the prescribed incident density on the native lateral
    grid, before multiplication by a physical source area. No efficiency
    factor or charge closure is applied here. The geometry ID is a declared
    binding only until the resolved DOMAIN adapter supplies its authority.
    """
    time_s: float
    state_id: str
    state_kind: str
    potential: PotentialSnapshot
    HV_V: Mapping[str, float]
    flux_Hz_m2: np.ndarray

    def __post_init__(self):
        time = validate_state_identity(self.time_s, self.state_id, self.state_kind)
        if not isinstance(self.potential, PotentialSnapshot):
            raise DepositionError("state requires a potential snapshot")
        if not isinstance(self.HV_V, Mapping):
            raise DepositionError("HV commands must map terminal IDs to voltages")
        hv = {_identifier(k, "terminal ID"): _scalar(v, "terminal voltage")
              for k, v in self.HV_V.items()}
        flux = _immutable(self.flux_Hz_m2, "incident flux")
        if flux.shape != self.grid.lateral_shape or np.any(flux < 0):
            raise DepositionError("flux must be nonnegative and match the lateral grid")
        object.__setattr__(self, "time_s", time)
        object.__setattr__(self, "HV_V", MappingProxyType(hv))
        object.__setattr__(self, "flux_Hz_m2", flux)

    @property
    def grid(self):
        return self.potential.grid

    @property
    def geometry_id(self):
        return self.grid.geometry_id

    @property
    def mesh_id(self):
        return self.grid.mesh_id
