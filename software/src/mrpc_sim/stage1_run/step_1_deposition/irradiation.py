from __future__ import annotations

"""Spatial incident-flux profiles for the canonical x-z EQS model.

The canonical solver is two-dimensional in x-z and translationally invariant in
the omitted y direction. An irradiation profile therefore specifies a density
along x. In physical detector language, localized profiles represent stripes
that are uniform along the omitted direction; they are not full 2D beam spots.

The rate-loading factorization remains

    j(x) = Phi(x) * q_dep(E_eff(x)).

Only Phi is spatially modulated here. The deposited-charge closure and passive
EQS material matrices are unchanged.
"""

from collections.abc import Callable

import numpy as np


IrradiationProfile = Callable[[np.ndarray, dict], np.ndarray]


def _parameters(cfg: dict) -> dict:
    block = cfg.get("irradiation", {})
    params = block.get("parameters", {})
    if params is None:
        return {}
    if not isinstance(params, dict):
        raise ValueError("irradiation.parameters must be a mapping")
    return params


def _default_center_m(x_m: np.ndarray) -> float:
    return 0.5 * float(x_m[0] + x_m[-1])


def _uniform(x_m: np.ndarray, cfg: dict) -> np.ndarray:
    del cfg
    return np.ones_like(x_m, dtype=float)


def _gaussian(x_m: np.ndarray, cfg: dict) -> np.ndarray:
    p = _parameters(cfg)
    center_m = float(p.get("center_mm", _default_center_m(x_m) * 1e3)) * 1e-3
    if "sigma_mm" not in p:
        raise ValueError("gaussian irradiation requires parameters.sigma_mm")
    sigma_m = float(p["sigma_mm"]) * 1e-3
    if not np.isfinite(sigma_m) or sigma_m <= 0.0:
        raise ValueError("gaussian irradiation sigma_mm must be finite and positive")
    return np.exp(-0.5 * ((x_m - center_m) / sigma_m) ** 2)


def _box(x_m: np.ndarray, cfg: dict) -> np.ndarray:
    p = _parameters(cfg)
    if "x_min_mm" not in p or "x_max_mm" not in p:
        raise ValueError("box irradiation requires parameters.x_min_mm and x_max_mm")
    lo_m = float(p["x_min_mm"]) * 1e-3
    hi_m = float(p["x_max_mm"]) * 1e-3
    if not np.isfinite(lo_m) or not np.isfinite(hi_m) or hi_m <= lo_m:
        raise ValueError("box irradiation requires finite x_max_mm > x_min_mm")
    return ((x_m >= lo_m) & (x_m <= hi_m)).astype(float)


def _delta(x_m: np.ndarray, cfg: dict) -> np.ndarray:
    """Return a mesh-resolved delta-like source at the nearest x node.

    This is deliberately not an exact mathematical Dirac delta. Under mean
    normalization its integral is mesh independent, while its local peak
    necessarily depends on the nodal dual-cell width.
    """

    p = _parameters(cfg)
    center_m = float(p.get("center_mm", _default_center_m(x_m) * 1e3)) * 1e-3
    if not np.isfinite(center_m):
        raise ValueError("delta irradiation center_mm must be finite")
    out = np.zeros_like(x_m, dtype=float)
    out[int(np.argmin(np.abs(x_m - center_m)))] = 1.0
    return out


IRRADIATION_PROFILES: dict[str, IrradiationProfile] = {
    "uniform": _uniform,
    "gaussian": _gaussian,
    "box": _box,
    "square": _box,
    "delta": _delta,
}


def register_irradiation_profile(name: str, function: IrradiationProfile) -> None:
    """Register a custom dimensionless density profile ``f(x, cfg)``.

    The returned array must have the same shape as x, be finite, non-negative,
    and contain at least one positive value. Normalization is applied by
    :func:`irradiation_shape` after the custom function is evaluated.
    """

    key = str(name).strip()
    if not key:
        raise ValueError("irradiation profile name must be non-empty")
    if key in IRRADIATION_PROFILES:
        raise ValueError(f"irradiation profile {key!r} is already registered")
    IRRADIATION_PROFILES[key] = function


def irradiation_shape(x_m, dual_width_m, cfg: dict) -> np.ndarray:
    """Return the normalized dimensionless incident-density profile on x nodes.

    ``irradiation.normalization`` supports:

    ``mean`` (default)
        The dual-width-weighted mean profile is one. The scalar operating-point
        flux therefore remains the domain-average incident flux and the total
        incident rate per unit omitted depth is conserved when profiles change.

    ``peak``
        The maximum profile value is one. The scalar operating-point flux is
        then interpreted as the local peak flux.
    """

    x = np.asarray(x_m, dtype=float)
    w = np.asarray(dual_width_m, dtype=float)
    if x.ndim != 1 or w.shape != x.shape or len(x) < 2:
        raise ValueError("x and dual_width_m must be equal-length 1-D arrays")
    if np.any(~np.isfinite(x)) or np.any(np.diff(x) <= 0.0):
        raise ValueError("x nodes must be finite and strictly increasing")
    if np.any(~np.isfinite(w)) or np.any(w <= 0.0):
        raise ValueError("dual widths must be finite and positive")

    block = cfg.get("irradiation", {})
    name = str(block.get("profile", "uniform"))
    try:
        function = IRRADIATION_PROFILES[name]
    except KeyError as exc:
        choices = ", ".join(sorted(IRRADIATION_PROFILES))
        raise ValueError(
            f"unknown irradiation profile {name!r}; choose {choices} or register one"
        ) from exc

    raw = np.asarray(function(x, cfg), dtype=float)
    if raw.shape != x.shape:
        raise ValueError(f"irradiation profile {name!r} must preserve the x-node shape")
    if np.any(~np.isfinite(raw)) or np.any(raw < 0.0):
        raise ValueError(f"irradiation profile {name!r} returned invalid density")
    if not np.any(raw > 0.0):
        raise ValueError(f"irradiation profile {name!r} has zero support on the mesh")

    normalization = str(block.get("normalization", "mean"))
    if normalization == "mean":
        scale = float(np.sum(raw * w) / np.sum(w))
    elif normalization == "peak":
        scale = float(np.max(raw))
    else:
        raise ValueError("irradiation.normalization must be 'mean' or 'peak'")
    if not np.isfinite(scale) or scale <= 0.0:
        raise ValueError("irradiation profile normalization is not positive and finite")
    return raw / scale


def local_flux_density_Hz_cm2(
    x_m,
    dual_width_m,
    reference_flux_Hz_cm2: float,
    cfg: dict,
) -> np.ndarray:
    """Return mesh-resolved ``Phi(x)`` in Hz/cm2."""

    reference = float(reference_flux_Hz_cm2)
    if not np.isfinite(reference) or reference < 0.0:
        raise ValueError("reference incident flux must be finite and non-negative")
    return reference * irradiation_shape(x_m, dual_width_m, cfg)
