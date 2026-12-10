"""Resolved ordinary transient linear policies, shared by solver and metadata."""
from __future__ import annotations

import numpy as np

from .linear_solver import (
    DEFAULT_LINEAR_RTOL, DEFAULT_LINEAR_ATOL, DEFAULT_GMRES_RESTART,
    LINEAR_RESIDUAL_ACCEPTANCE_FACTOR, DIRECT_PERMC_SPEC,
    NAMED_ILU_DROP_TOL, NAMED_ILU_FILL_FACTOR,
)


def ordinary_2d_active_controls(cfg):
    """Arguments supplied to the common sparse solver by ordinary 2D Newton."""
    block = cfg.get("temporal2d", {}).get("newton", {}) if isinstance(cfg, dict) else {}
    maxiter = block.get("linear_maxiter")
    return dict(
        method=str(block.get("linear_solver", "direct")).lower(),
        preconditioner=str(block.get("linear_preconditioner", "jacobi")).lower(),
        rtol=float(block.get("linear_rtol", DEFAULT_LINEAR_RTOL)),
        atol=DEFAULT_LINEAR_ATOL,
        maxiter=None if maxiter is None else int(maxiter),
        restart=int(block.get("linear_restart", DEFAULT_GMRES_RESTART)),
        assume_spd=False,
        fallback_to_direct=True,
    )


def ordinary_3d_cache_size(cfg):
    size = int(cfg.get("temporal3d", {}).get("newton", {}).get("factorization_cache_size", 1))
    if size < 1 or size > 4:
        raise ValueError("temporal3d.newton.factorization_cache_size must be between 1 and 4")
    return size


def ordinary_3d_active_controls(cfg):
    """Preserve existing validation and resolve the selected 3D Newton strategy."""
    block = cfg.get("temporal3d", {}).get("newton", {})
    strategy = str(block.get("linear_solver", "direct")).lower()
    if strategy not in {"direct", "base_preconditioned_gmres", "base_ilu_gmres"}:
        raise ValueError(
            "temporal3d.newton.linear_solver must be 'direct', "
            "'base_preconditioned_gmres', or 'base_ilu_gmres'"
        )
    ilu = strategy == "base_ilu_gmres"
    gmres_rtol = float(block.get("ilu_gmres_rtol", 1e-7) if ilu
                       else block.get("gmres_rtol", 1e-8))
    gmres_maxiter = int(block.get("ilu_gmres_maxiter", 100) if ilu
                       else block.get("gmres_maxiter", 100))
    size = ordinary_3d_cache_size(cfg)
    ratio = float(block.get("preconditioner_max_dt_ratio", 1.0))
    if not np.isfinite(gmres_rtol) or gmres_rtol <= 0.0:
        raise ValueError("temporal3d.newton.gmres_rtol must be finite and positive")
    if gmres_maxiter <= 0:
        raise ValueError("temporal3d.newton.gmres_maxiter must be positive")
    if not np.isfinite(ratio) or ratio < 1.0:
        raise ValueError("temporal3d.newton.preconditioner_max_dt_ratio must be finite and at least 1")
    direct = strategy == "direct"
    return {
        "strategy": strategy,
        "linear_solver": dict(
            method="direct" if direct else "gmres",
            preconditioner="none",
            rtol=DEFAULT_LINEAR_RTOL if direct else gmres_rtol,
            atol=DEFAULT_LINEAR_ATOL,
            maxiter=None if direct else gmres_maxiter,
            restart=DEFAULT_GMRES_RESTART,
            assume_spd=False,
            fallback_to_direct=not ilu,
        ),
        "factorization_cache_size": size,
        "preconditioner_max_dt_ratio": ratio,
    }


def ordinary_3d_ilu_controls(cfg):
    block = cfg.get("temporal3d", {}).get("newton", {})
    drop = float(block.get("ilu_drop_tol", 1e-6))
    fill = float(block.get("ilu_fill_factor", 30.0))
    if not np.isfinite(drop) or drop <= 0.0 or not np.isfinite(fill) or fill < 1.0:
        raise ValueError("ILU drop tolerance and fill factor are invalid")
    return dict(drop_tol=drop, fill_factor=fill)


def resolve_ordinary_linear_policy(cfg, dimension):
    """Describe ordinary available paths, not measured iteration/fallback counts."""
    dimension = str(dimension).upper()
    if dimension == "2D":
        controls = ordinary_2d_active_controls(cfg)
        kind = controls["preconditioner"]
        if controls["method"] == "direct":
            preconditioner = {"kind": "none"}
        elif kind == "ilu":
            preconditioner = {"kind": kind, "drop_tol": NAMED_ILU_DROP_TOL,
                              "fill_factor": NAMED_ILU_FILL_FACTOR}
        else:
            preconditioner = {"kind": kind}
        active = {"strategy": controls["method"], "linear_solver": controls,
                  "preconditioner_policy": preconditioner}
        passive = {"factorization": "direct_lu", "cache_size": 1,
                   "exact_dt_only": True, "diagonal_scaling": False,
                   "zero_rhs_shortcut": False}
    elif dimension == "3D":
        settings = ordinary_3d_active_controls(cfg)
        strategy = settings["strategy"]
        size = settings["factorization_cache_size"]
        if strategy == "direct":
            preconditioner = {"kind": "none"}
        elif strategy == "base_ilu_gmres":
            preconditioner = {"kind": "base_ilu", "cache_size": size,
                              "exact_dt_only": True, **ordinary_3d_ilu_controls(cfg)}
        else:
            preconditioner = {"kind": "base_lu", "cache_size": size,
                              "diagonal_scaling": True,
                              "max_dt_ratio": settings["preconditioner_max_dt_ratio"]}
        active = {"strategy": strategy, "linear_solver": settings["linear_solver"],
                  "preconditioner_policy": preconditioner}
        passive = {"factorization": "direct_lu", "cache_size": size,
                   "exact_dt_only": True, "diagonal_scaling": True,
                   "zero_rhs_shortcut": True}
    else:
        raise ValueError("ordinary linear policy requires dimension 2D or 3D")
    passive.update(rtol=DEFAULT_LINEAR_RTOL, atol=DEFAULT_LINEAR_ATOL)
    return {"active": active, "passive": passive,
            "direct_permc_spec": DIRECT_PERMC_SPEC,
            "residual_acceptance_factor": LINEAR_RESIDUAL_ACCEPTANCE_FACTOR}
