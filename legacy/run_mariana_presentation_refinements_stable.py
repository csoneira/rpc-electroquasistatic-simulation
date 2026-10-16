#!/usr/bin/env python3
from __future__ import annotations

"""Numerically stable entry point for the Mariana presentation refinements.

The passive stationary problem is linear because deposited avalanche current is
explicitly disabled.  Solve that state directly from G V = 0 on the free nodes
instead of approximating stationarity with a dt -> infinity nonlinear step.
"""

from copy import deepcopy

import numpy as np
from scipy.sparse.linalg import spsolve

import run_mariana_presentation_refinements as refinements
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model


def stationary_passive_solution(cfg: dict):
    passive = deepcopy(cfg)
    passive["rate_loading"]["deposited_charge_model"] = "zero"
    rho = float(passive["electrical"]["rho_low_ohm_cm"])
    model = build_operating_point_model(passive, rho, 0.0, "staggered", "disk")

    # With I_dep = 0, stationarity is exactly
    #     Gff Vf + Gfb Vfixed = 0.
    vf = np.asarray(spsolve(model.Gff, -model.Gfb @ model.fixed_V), dtype=float)
    if not np.all(np.isfinite(vf)):
        raise RuntimeError("non-finite passive stationary solution")
    Vinf = model.full_from_free(vf)
    return passive, model, Vinf


def main() -> None:
    refinements.stationary_passive_solution = stationary_passive_solution
    refinements.main()


if __name__ == "__main__":
    main()
