from collections import OrderedDict

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import LinearOperator

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import solve_sparse_system
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d_linear_solver import (
    RPC3DLinearSolverMixin,
)


def _cache_owner():
    owner = RPC3DLinearSolverMixin()
    owner._step_factorizations = OrderedDict()
    owner._step_factorization = None
    owner._step_factorization_dt = None
    return owner


def test_previous_dt_factor_is_only_a_preconditioner_and_gmres_solves_current_matrix():
    owner = _cache_owner()
    previous = diags([1.0, 2.0, 3.0], format="csc")
    current = diags([2.0, 3.0, 4.0], format="csc")
    old_factor, _, rebuilt, old_dt = owner._step_factor_for_dt(
        previous, 1.0, 1, preconditioner_max_dt_ratio=2.0
    )
    assert rebuilt
    assert old_dt == 1.0

    factor, factorization_s, rebuilt, factor_dt = owner._step_factor_for_dt(
        current, 2.0, 1, preconditioner_max_dt_ratio=2.0
    )
    assert not rebuilt
    assert factorization_s == 0.0
    assert factor is old_factor
    assert factor_dt == 1.0

    rhs = np.array([3.0, 4.0, 5.0])
    preconditioner = LinearOperator(current.shape, matvec=factor.solve, dtype=np.float64)
    result = solve_sparse_system(
        current,
        rhs,
        method="gmres",
        preconditioner_operator=preconditioner,
        rtol=1e-12,
        fallback_to_direct=False,
    )
    assert result.converged
    assert not result.fallback_used
    np.testing.assert_allclose(current @ result.solution, rhs, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(result.solution, [1.5, 4.0 / 3.0, 1.25], rtol=1e-12)


def test_previous_dt_factor_is_not_reused_outside_configured_ratio():
    owner = _cache_owner()
    first = diags([1.0, 2.0], format="csc")
    second = diags([2.0, 3.0], format="csc")
    owner._step_factor_for_dt(first, 1.0, 1, preconditioner_max_dt_ratio=1.5)

    factor, factorization_s, rebuilt, factor_dt = owner._step_factor_for_dt(
        second, 2.0, 1, preconditioner_max_dt_ratio=1.5
    )
    assert rebuilt
    assert factorization_s >= 0.0
    assert factor_dt == 2.0
    np.testing.assert_allclose(factor.solve(np.array([2.0, 3.0])), [1.0, 1.0])
