"""Common coordinate-based field access for native 2D and 3D snapshots.

Coordinates are global SI x,y,z (or the declared native-2D embedding).
The snapshot time is fixed; this is not a history interpolator. Sampling is
piecewise multilinear on the native nodal grid, only within its represented
support. A 2D section is not silently extruded into a physical 3D volume.
This convenience sampler is not a replacement for the solver's discrete
field reconstruction or conservative flux integration.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

from .deposition_contracts import DepositionError
from .step_00_mandatory_state import MicrophysicsState, _real, _scalar
from .step_00_mandatory_domain_geometry import DomainGeometry2D, DomainGeometry3D


def _broadcast(*values):
    try:
        return np.broadcast_arrays(*(_real(v, "sampling coordinate") for v in values))
    except ValueError as exc:
        raise DepositionError("sampling coordinates must be broadcast-compatible") from exc


def _bracket(axis, values):
    # Permit roundoff at coordinate transforms and endpoint comparisons,
    # but never physical extrapolation. No absolute length floor.
    tol = 32 * np.finfo(float).eps * max(abs(axis[0]), abs(axis[-1]),
                                        axis[-1] - axis[0])
    if np.any(values < axis[0] - tol) or np.any(values > axis[-1] + tol):
        raise DepositionError("sampling coordinate outside represented grid")
    values = np.clip(values, axis[0], axis[-1])
    lo = np.clip(np.searchsorted(axis, values, side="right") - 1, 0, len(axis)-2)
    hi = lo + 1
    fraction = ((values.astype(np.longdouble) - axis[lo].astype(np.longdouble))
                / (axis[hi].astype(np.longdouble) - axis[lo].astype(np.longdouble)))
    return lo, hi, fraction


def _interpolated_parts(array, stencil):
    """Return one corner value and a weighted increment relative to it.

    Subtract the corner before weighting so a constant large reference
    cannot generate spurious small gradients from a sum of weights.
    """
    base = array[tuple(s[0] for s in stencil)].astype(np.longdouble)
    offset = np.zeros_like(base)
    for bits in product((0, 1), repeat=len(stencil)):
        if not any(bits):
            continue
        index = tuple(s[bit] for s, bit in zip(stencil, bits))
        weight = np.ones_like(base)
        for (_, _, f), bit in zip(stencil, bits):
            weight *= f if bit else 1-f
        offset += weight * (array[index].astype(np.longdouble) - base)
    return base, offset


@dataclass(frozen=True, eq=False)
class MicrophysicsFields:
    """Shared public coordinate access, without copying snapshot arrays.

    2D requires a matching exported section and only permits sampling on
    that section (including the conventional native-2D embedding). 3D
    supports a numerical snapshot grid with optional resolved volume binding.
    An unbound 3D snapshot is useful for independent numerical tests, not
    authenticated detector geometry. No new 3D solver capability follows.
    """
    state: MicrophysicsState
    domain_geometry: DomainGeometry2D | DomainGeometry3D | None = None

    def __post_init__(self):
        if not isinstance(self.state, MicrophysicsState):
            raise DepositionError("fields require a microphysics state")
        grid = self.state.grid
        if grid.dimension == "2D":
            g = self.domain_geometry
            if (not isinstance(g, DomainGeometry2D)
                    or g.geometry_id != grid.geometry_id
                    or g.represented_depth_m != grid.represented_depth_m):
                raise DepositionError("2D fields require matching DOMAIN geometry and depth")
            native = np.array([grid.u_m[0], grid.u_m[-1], grid.z_m[0], grid.z_m[-1]])
            bounds = np.asarray(g.bounds_uz_m)
            scale = np.maximum(np.abs(bounds), np.repeat(
                [bounds[1]-bounds[0], bounds[3]-bounds[2]], 2))
            if np.any(np.abs(native-bounds) > 32*np.finfo(float).eps*scale):
                raise DepositionError("native grid does not span the resolved DOMAIN section")
        elif self.domain_geometry is not None:
            g = self.domain_geometry
            if not isinstance(g, DomainGeometry3D) or g.geometry_id != grid.geometry_id:
                raise DepositionError("3D DOMAIN geometry identity does not match grid")
            native = np.array([grid.x_m[0], grid.x_m[-1], grid.y_m[0],
                               grid.y_m[-1], grid.z_m[0], grid.z_m[-1]])
            bounds = np.asarray(g.bounds_xyz_m)
            scale = np.maximum(np.abs(bounds), np.repeat(
                [bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]], 2))
            if np.any(np.abs(native-bounds) > 32*np.finfo(float).eps*scale):
                raise DepositionError("native grid does not span the resolved DOMAIN volume")

    @property
    def time_s(self):
        return self.state.time_s

    @property
    def dimension(self):
        return self.state.grid.dimension

    def _time(self, t):
        if t is not None and _scalar(t, "sampling time") != self.time_s:
            raise DepositionError("sampling time must equal snapshot time")

    def HV(self, t=None):
        """Named applied terminal commands [V] at this snapshot."""
        self._time(t)
        return self.state.HV_V

    def _section_u(self, x, y):
        frame = self.domain_geometry.frame
        ox, oy = frame.origin_xy_m
        ux, uy = frame.axis_u_xy
        dx, dy = x-ox, y-oy
        normal = -uy*dx + ux*dy
        scale = np.maximum(np.maximum(np.abs(x), np.abs(y)),
                           max(abs(ox), abs(oy), abs(self.state.grid.u_m[0]),
                               abs(self.state.grid.u_m[-1])))
        if np.any(np.abs(normal) > 32*np.finfo(float).eps*scale):
            raise DepositionError("sampling point is outside the represented 2D section")
        return ux*dx + uy*dy

    def _lateral(self, x, y):
        g = self.state.grid
        if self.dimension == "2D":
            return (_bracket(g.u_m, self._section_u(x, y)),)
        return (_bracket(g.y_m, y), _bracket(g.x_m, x))

    def _spatial(self, x, y, z):
        x, y, z = _broadcast(x, y, z)
        return (_bracket(self.state.grid.z_m, z), *self._lateral(x, y))

    def Phi(self, x, y, t=None):
        """Sample incident flux [Hz/m²], not an area-integrated event rate."""
        self._time(t)
        x, y = _broadcast(x, y)
        a, b = _interpolated_parts(self.state.flux_Hz_m2, self._lateral(x, y))
        return a+b

    def V(self, x, y, z, t=None):
        """Sample potential [V] for inspection; absolute sum may round."""
        self._time(t)
        stencil = self._spatial(x, y, z)
        p = self.state.potential
        a, b = _interpolated_parts(p.reference_V, stencil)
        v = a+b
        if p.is_split:
            c, d = _interpolated_parts(p.correction_V, stencil)
            v = v+(c+d)
        return v

    def delta_V(self, upper_xyz, lower_xyz, t=None):
        """Sample V(upper)-V(lower) without subtracting rounded potentials.

        Coordinates in each tuple can be broadcast arrays. Both resulting
        point arrays must have matching shapes. Reference and correction
        differences are formed separately, including interpolation offsets.
        """
        self._time(t)
        u = self._spatial(*upper_xyz)
        l = self._spatial(*lower_xyz)
        if u[0][0].shape != l[0][0].shape:
            raise DepositionError("voltage difference point arrays must match")
        p = self.state.potential

        def difference(array):
            a, b = _interpolated_parts(array, u)
            c, d = _interpolated_parts(array, l)
            return (a-c)+(b-d)

        value = difference(p.reference_V)
        if p.is_split:
            value = value+difference(p.correction_V)
        if not np.all(np.isfinite(value)):
            raise DepositionError("sampled potential difference is not finite")
        return value
