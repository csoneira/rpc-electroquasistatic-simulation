"""Optional Stage 03: intrinsic lateral charge profiles per incident event.

No detector geometry, flux, receiver assignment, or EQS discretization.
Offsets are metres, measured from each source in its lateral x,y frame.
Finite table cells use (y,x) array order and half-open rectangles.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import pi, sqrt

import numpy as np
from scipy.special import erf, erfc

from .deposition_contracts import DepositionError
from .step_01_optional_electric_field import _real, _readonly


def _numeric(value, label):
    try:
        with np.errstate(over="ignore", invalid="ignore"):
            a = np.asarray(_real(value, label), dtype=float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise DepositionError(f"{label} must be finite real numeric data") from exc
    if not np.all(np.isfinite(a)):
        raise DepositionError(f"{label} must be representable as finite float64")
    return a


def _identifier(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise DepositionError("profile identifier must be a nonempty stripped string")
    return value


def _xy(value):
    a = _numeric(value, "lateral offsets")
    if a.ndim == 0 or a.shape[-1] != 2:
        raise DepositionError("lateral offsets require a final x,y axis")
    return a


def _bounds(bounds):
    # Infinite rectangle limits are allowed; density evaluation coordinates
    # are finite. The half-open convention also assigns a delta uniquely.
    a = np.asarray(bounds)
    if a.shape != (4,) or a.dtype.kind not in "iuf":
        raise DepositionError("rectangle requires four real bounds (x0,x1,y0,y1)")
    x0, x1, y0, y1 = map(float, a)
    if not (x0 < x1 and y0 < y1):
        raise DepositionError("rectangle must have ordered bounds")
    return x0, x1, y0, y1


@dataclass(frozen=True)
class ZeroSpreadProfile:
    """Unit-mass two-dimensional Dirac distribution at zero offset."""

    def density_per_m2(self, offset_xy_m):
        raise DepositionError("zero spread is a distribution, not a pointwise density")

    def mass_in_rectangle(self, bounds_xy_m):
        x0, x1, y0, y1 = _bounds(bounds_xy_m)
        return float(x0 <= 0. < x1 and y0 <= 0. < y1)


@dataclass(frozen=True, eq=False)
class TabulatedOffsetProfile:
    """Piecewise-constant unit-mass density on an independent offset grid.

    Input entries are relative integrated cell masses, NOT density samples.
    They are normalized once; each mass is divided by its physical cell
    area to obtain a density. Outside the table support the density is zero.
    The input is an intrinsic distribution, not detector-clipped charge.
    """
    x_edges_m: np.ndarray
    y_edges_m: np.ndarray
    relative_cell_mass: np.ndarray

    def __post_init__(self):
        x = _numeric(self.x_edges_m, "x edges")
        y = _numeric(self.y_edges_m, "y edges")
        w = _numeric(self.relative_cell_mass, "relative cell mass")
        if any(a.ndim != 1 or a.size < 2 for a in (x, y)):
            raise DepositionError("offset axes require at least two edges")
        with np.errstate(over="ignore", under="ignore", invalid="ignore"):
            dx, dy = np.diff(x), np.diff(y)
            area = dy[:, None] * dx[None, :]
        if (np.any(dx <= 0) or np.any(dy <= 0)
                or np.any(~np.isfinite(area)) or np.any(area <= 0)):
            raise DepositionError("offset cells require finite positive area")
        if w.shape != area.shape or np.any(w < 0) or not np.any(w > 0):
            raise DepositionError("cell masses must match (y,x), be nonnegative and not all zero")
        with np.errstate(over="ignore", under="ignore", invalid="ignore"):
            scaled = w / np.max(w)
            mass = scaled / np.sum(scaled)
            density = mass / area
        if (np.any(~np.isfinite(density)) or np.any((w > 0) & (density <= 0))
                or np.any((w > 0) & (mass <= 0))):
            raise DepositionError("normalized cell masses and densities must be representable")
        object.__setattr__(self, "x_edges_m", _readonly(x))
        object.__setattr__(self, "y_edges_m", _readonly(y))
        object.__setattr__(self, "relative_cell_mass", _readonly(w))
        object.__setattr__(self, "_mass", _readonly(mass))
        object.__setattr__(self, "_density", _readonly(density))

    @property
    def cell_mass(self):
        return self._mass

    @property
    def cell_density_per_m2(self):
        return self._density

    def density_per_m2(self, offset_xy_m):
        xy = _xy(offset_xy_m)
        ix = np.searchsorted(self.x_edges_m, xy[..., 0], side="right") - 1
        iy = np.searchsorted(self.y_edges_m, xy[..., 1], side="right") - 1
        ny, nx = self._mass.shape
        inside = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
        return np.where(inside, self._density[np.clip(iy, 0, ny-1),
                                              np.clip(ix, 0, nx-1)], 0.)

    def mass_in_rectangle(self, bounds_xy_m):
        x0, x1, y0, y1 = _bounds(bounds_xy_m)

        def fractions(edges, lo, hi):
            return np.maximum(0., np.minimum(edges[1:], hi)
                              - np.maximum(edges[:-1], lo)) / np.diff(edges)

        return float(fractions(self.y_edges_m, y0, y1) @ self._mass
                     @ fractions(self.x_edges_m, x0, x1))


@dataclass(frozen=True)
class SeparableOffsetProfile:
    """Continuous separable Gaussian or product of 1D Lorentzian densities.

    Scale is standard deviation for Gaussian, half-width at half-maximum
    for Lorentzian (Cauchy). The latter is not a radial 2D Lorentzian.
    Optional positive half widths impose intrinsic rectangular truncation,
    normalized analytically, independently of any detector boundary.
    """
    family: str
    scale_xy_m: tuple[float, float]
    half_width_xy_m: tuple[float, float] | None = None

    def __post_init__(self):
        if self.family not in ("gaussian", "lorentzian"):
            raise DepositionError("unsupported intrinsic profile family")
        scale = _numeric(self.scale_xy_m, "profile scales")
        if scale.shape != (2,) or np.any(scale <= 0):
            raise DepositionError("both profile scales must be positive")
        object.__setattr__(self, "scale_xy_m", tuple(map(float, scale)))
        if self.half_width_xy_m is not None:
            half = _numeric(self.half_width_xy_m, "truncation half widths")
            if half.shape != (2,) or np.any(half <= 0):
                raise DepositionError("both half widths must be positive")
            object.__setattr__(self, "half_width_xy_m", tuple(map(float, half)))
        with np.errstate(over="ignore", under="ignore", invalid="ignore", divide="ignore"):
            half = np.full(2, np.inf) if self.half_width_xy_m is None else half
            norm = np.array([self._interval(-h/s, h/s) for h, s in zip(half, scale)])
            peak = (1./sqrt(2*pi) if self.family == "gaussian" else 1./pi) / scale / norm
            peak2 = np.prod(peak)
        if (np.any(norm <= 0) or not np.isfinite(peak2) or peak2 <= 0
                or np.any(~np.isfinite(peak))):
            raise DepositionError("profile normalization must be representable")
        object.__setattr__(self, "_norm", tuple(map(float, norm)))

    def _interval(self, lo, hi):
        if self.family == "gaussian":
            # Use complementary tails on same-sign intervals, and erf
            # across zero to avoid cancellation for narrow central cuts.
            if lo >= 0.:
                return .5 * (erfc(lo/sqrt(2)) - erfc(hi/sqrt(2)))
            if hi <= 0.:
                return .5 * (erfc(-hi/sqrt(2)) - erfc(-lo/sqrt(2)))
            return .5 * (erf(hi/sqrt(2)) - erf(lo/sqrt(2)))
        if lo > 0.:
            return (np.arctan(1./lo) - np.arctan(1./hi)) / pi
        if hi < 0.:
            return (np.arctan(-1./hi) - np.arctan(-1./lo)) / pi
        return (np.arctan(hi) - np.arctan(lo)) / pi

    def density_per_m2(self, offset_xy_m):
        xy = _xy(offset_xy_m)
        scale = np.asarray(self.scale_xy_m)
        with np.errstate(over="ignore", under="ignore", divide="ignore", invalid="ignore"):
            z = xy / scale
            if self.family == "gaussian":
                density = np.exp(-.5 * z*z) / sqrt(2*pi)
            else:
                density = (1./pi) / (1. + z*z)
            result = np.prod(density / scale / self._norm, axis=-1)
        if self.half_width_xy_m is not None:
            h = np.asarray(self.half_width_xy_m)
            result = np.where(np.all((xy >= -h) & (xy < h), axis=-1), result, 0.)
        return result

    def mass_in_rectangle(self, bounds_xy_m):
        x0, x1, y0, y1 = _bounds(bounds_xy_m)
        h = (np.inf, np.inf) if self.half_width_xy_m is None else self.half_width_xy_m
        mass = 1.
        for lo, hi, half, scale, norm in zip((x0, y0), (x1, y1), h,
                                            self.scale_xy_m, self._norm):
            lo, hi = max(lo, -half), min(hi, half)
            if lo >= hi:
                return 0.
            with np.errstate(over="ignore", under="ignore", divide="ignore"):
                mass *= self._interval(np.float64(lo)/scale, np.float64(hi)/scale) / norm
        return float(mass)


_PROFILE_TYPES = (ZeroSpreadProfile, TabulatedOffsetProfile, SeparableOffsetProfile)


@dataclass(frozen=True)
class SignedDepositionProfile:
    """One signed component at one incident source, with unit-mass shape."""
    component_id: str
    charge_C_per_event: float
    shape: ZeroSpreadProfile | TabulatedOffsetProfile | SeparableOffsetProfile

    def __post_init__(self):
        _identifier(self.component_id)
        q = _numeric(self.charge_C_per_event, "signed event charge")
        if q.ndim != 0 or not isinstance(self.shape, _PROFILE_TYPES):
            raise DepositionError("a signed profile requires scalar charge and intrinsic shape")
        object.__setattr__(self, "charge_C_per_event", float(q))

    def density_C_m2_per_event(self, offset_xy_m):
        with np.errstate(over="ignore", under="ignore", invalid="ignore"):
            result = self.charge_C_per_event * self.shape.density_per_m2(offset_xy_m)
        if not np.all(np.isfinite(result)):
            raise DepositionError("signed profile density is not representable")
        return result

    def charge_in_rectangle_C_per_event(self, bounds_xy_m):
        return self.charge_C_per_event * self.shape.mass_in_rectangle(bounds_xy_m)


@dataclass(frozen=True, eq=False)
class SourceProfileComponent:
    """Signed charge array and shared or source-specific intrinsic shapes.

    The charge array has (gap, *lateral_shape) order. A tuple of shapes uses
    flattened C order. A single shared shape incurs no per-source copies.
    """
    component_id: str
    charge_C_per_event: np.ndarray
    shapes: ZeroSpreadProfile | TabulatedOffsetProfile | SeparableOffsetProfile | tuple

    def __post_init__(self):
        _identifier(self.component_id)
        q = _numeric(self.charge_C_per_event, "signed charge array")
        if q.ndim < 2 or not q.size:
            raise DepositionError("charge array requires nonempty gap and lateral axes")
        if not isinstance(self.shapes, _PROFILE_TYPES):
            if (not isinstance(self.shapes, tuple) or len(self.shapes) != q.size
                    or any(not isinstance(s, _PROFILE_TYPES) for s in self.shapes)):
                raise DepositionError("provide one shared shape or one shape per source")
        object.__setattr__(self, "charge_C_per_event", _readonly(q))

    def profile_at(self, source_index):
        try:
            flat = np.ravel_multi_index(source_index, self.charge_C_per_event.shape)
        except (ValueError, TypeError) as exc:
            raise DepositionError("invalid gap/lateral source index") from exc
        if np.ndim(flat) != 0:
            raise DepositionError("select exactly one source index")
        shape = self.shapes[flat] if isinstance(self.shapes, tuple) else self.shapes
        return SignedDepositionProfile(self.component_id,
                                       self.charge_C_per_event.flat[flat], shape)


@dataclass(frozen=True, eq=False)
class SourceDepositionProfiles:
    """Fully evaluated profiles with explicit source coordinates and event basis.

    No activity mask, flux, polarity mapping or implied receiver surfaces.
    Gap IDs label caller-supplied channels; binding and coverage remain
    responsibilities of subsequent stages. Components need not sum to zero.
    """
    lateral_xy_m: np.ndarray
    gap_ids: tuple[str, ...]
    event_basis: str
    components: tuple[SourceProfileComponent, ...]

    def __post_init__(self):
        xy = _xy(self.lateral_xy_m)
        if xy.ndim < 2 or not xy.size:
            raise DepositionError("source coordinates require nonempty lateral axes")
        gaps, components = tuple(self.gap_ids), tuple(self.components)
        if (not gaps or any(not isinstance(g, str) for g in gaps)
                or len(set(gaps)) != len(gaps)):
            raise DepositionError("gap IDs must be unique nonempty strings")
        for g in gaps:
            _identifier(g)
        if self.event_basis not in ("incident_per_gap", "incident_primary"):
            raise DepositionError("unsupported incident event basis")
        if not components or any(not isinstance(c, SourceProfileComponent) for c in components):
            raise DepositionError("source profiles require signed components")
        if len({c.component_id for c in components}) != len(components):
            raise DepositionError("component IDs must be unique")
        shape = (len(gaps),) + xy.shape[:-1]
        if any(c.charge_C_per_event.shape != shape for c in components):
            raise DepositionError("component charge arrays must match gap and coordinate axes")
        object.__setattr__(self, "lateral_xy_m", _readonly(xy))
        object.__setattr__(self, "gap_ids", gaps)
        object.__setattr__(self, "components", components)

    def profile_at(self, component_id, gap_index, *lateral_index):
        for c in self.components:
            if c.component_id == component_id:
                return c.profile_at((gap_index,) + lateral_index)
        raise DepositionError("unknown profile component")


def paired_charge_profiles(*, lateral_xy_m, gap_ids, event_basis,
                           charge_C_per_event, ion_shape, electron_shape):
    """Adapt Stage 02 magnitude to the historical equal-charge species pair.

    This does NOT map species to upper/lower surfaces, suppress zero field,
    apply source activity or infer incident-event coverage. Stage 04 owns
    those decisions and must preserve the existing signed conventions.
    """
    q = _numeric(charge_C_per_event, "event charge magnitude")
    if np.any(q < 0):
        raise DepositionError("paired charge magnitude must be nonnegative")
    return SourceDepositionProfiles(
        lateral_xy_m, gap_ids, event_basis,
        (SourceProfileComponent("positive_ion", q, ion_shape),
         SourceProfileComponent("electron", -q, electron_shape)),
    )
