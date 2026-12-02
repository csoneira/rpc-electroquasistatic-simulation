from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    solve_stationary_eqs, transient_newton_settings,
)


@pytest.mark.parametrize("jacobian_correction, error", [
    (1e15, "did not converge"),
    (-2.0, "line search failed"),
])
def test_stationary_newton_rejects_false_convergence(jacobian_correction, error):
    model = SimpleNamespace(
        cfg={}, N=2, fixed_idx=np.array([0]), free_idx=np.array([1]),
        fixed_V=np.array([0.0]), Gff=csc_matrix([[1.0]]), Gfb=csc_matrix([[0.0]]),
        deposition_result=lambda _: SimpleNamespace(current_A=np.array([0.0, 1.0])),
        _source_jac=lambda *_: csc_matrix([[jacobian_correction]]),
    )
    with pytest.raises(RuntimeError, match=error):
        solve_stationary_eqs(model, np.zeros(2), max_iter=1)


@pytest.mark.parametrize("key", ["temporal2d", "temporal3d"])
def test_newton_settings_precedence(key):
    cfg = {key: {"newton": {"tol_V": 2e-6, "max_iter": 7}}}
    assert transient_newton_settings({}, key, None, None) == (1e-7, 20)
    assert transient_newton_settings(cfg, key, None, None) == (2e-6, 7)
    assert transient_newton_settings(cfg, key, 3e-6, 9) == (3e-6, 9)
