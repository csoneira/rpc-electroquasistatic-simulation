"""Resolved capacitance linear policy, independent of potential representation."""
from __future__ import annotations

import numpy as np

from .linear_solver import (
    DEFAULT_LINEAR_RTOL, DEFAULT_LINEAR_ATOL,
    DIRECT_PERMC_SPEC, LINEAR_RESIDUAL_ACCEPTANCE_FACTOR,
)


def _settings(cfg, dimension):
    dimension = str(dimension).upper()
    if dimension not in {"2D", "3D"}:
        raise ValueError("capacitance policy requires dimension 2D or 3D")
    return cfg.get(f"temporal{dimension.lower()}", {}).get("newton", {})


def capacitance_method(cfg, dimension):
    method = str(_settings(cfg, dimension).get("capacitance_solver", "direct")).lower()
    if method not in {"direct", "jacobi_cg"}:
        raise ValueError(
            f"temporal{str(dimension).lower()}.newton.capacitance_solver must be 'direct' or 'jacobi_cg'"
        )
    return method


def capacitance_cg_rtol(cfg, dimension):
    return float(_settings(cfg, dimension).get("capacitance_cg_rtol", 1e-10))


def capacitance_cg_controls(cfg, dimension):
    """Existing CG call arguments, including direct fallback certification."""
    rtol = capacitance_cg_rtol(cfg, dimension)
    maxiter = int(_settings(cfg, dimension).get("capacitance_cg_maxiter", 2000))
    if str(dimension).upper() == "3D":
        if not np.isfinite(rtol) or rtol <= 0.0:
            raise ValueError("temporal3d.newton.capacitance_cg_rtol must be finite and positive")
        if maxiter <= 0:
            raise ValueError("temporal3d.newton.capacitance_cg_maxiter must be positive")
    return dict(method="cg", preconditioner="jacobi", rtol=rtol,
                atol=DEFAULT_LINEAR_ATOL, maxiter=maxiter, assume_spd=True,
                fallback_to_direct=True)


def resolve_capacitance_policy(cfg, dimension):
    """Describe the configured solve policy, not actual solves or charge certification."""
    dimension = str(dimension).upper()
    method = capacitance_method(cfg, dimension)
    direct = method == "direct"
    result = {
        "requested_method": method,
        "direct_permc_spec": DIRECT_PERMC_SPEC,
        "residual_acceptance_factor": LINEAR_RESIDUAL_ACCEPTANCE_FACTOR,
        "cache_scope": "fixed_capacitance_matrix",
        "factorization": {
            "build": ("model_construction" if dimension == "2D" else "first_required_solve")
                     if direct else "on_direct_fallback",
            "diagonal_scaling": direct and dimension == "3D",
            "reuse": True,
        },
    }
    if direct:
        result["direct_verification"] = dict(rtol=DEFAULT_LINEAR_RTOL, atol=DEFAULT_LINEAR_ATOL)
    else:
        controls = capacitance_cg_controls(cfg, dimension)
        result["cg_solver"] = controls
        result["cached_fallback_verification"] = dict(rtol=controls["rtol"], atol=controls["atol"])
    return result
