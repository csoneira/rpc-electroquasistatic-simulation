"""Joint charge invariants for exact pairwise deposition exchange."""
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import LocalGapColumnGeometry
from mrpc_sim.stage1_run.step_1_deposition.deposition_models import evaluate_local_gap_column_deposition
from mrpc_sim.stage1_run.step_1_deposition.deposition_jacobian import deposition_residual_jacobian
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    _floating_charge_constraints, StationarySolveError, solve_stationary_eqs,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState


def _model(flat=False):
    fixed, free = np.array([0, 3]), np.array([1, 2])
    c = laplacian(4, np.array([0, 1, 2]), np.array([1, 2, 3]),
                  np.array([2e-12, 1e-12, 3e-12]))
    g = csc_matrix((4, 4))
    geometry = LocalGapColumnGeometry(np.array([[2]]), np.array([[1]]),
                                     np.array([1.]), 1., np.array([[False]]), 4)
    cfg = {"rate_loading": {"deposited_charge_model": "tabulated_absolute_field",
                            "tabulated_absolute_field": {"E_abs_V_m": [0., 8., 10.] if flat else [0., 10.],
                                          "q_pC": [0., 0., 20.] if flat else [0., 20.]}}}
    def dep(fields, structural_polarity=None):
        return evaluate_local_gap_column_deposition(
            E_V_m=fields, E0_V_m=10., local_flux_Hz_cm2=np.array([1.]),
            geometry=geometry, cfg=cfg, structural_polarity=structural_polarity)
    def result(v, structural_polarity=None):
        return dep(np.array([[v[1]-v[2]]]), structural_polarity)
    def jac(deposition):
        return deposition_residual_jacobian(
            result=deposition, geometry=geometry, E0_V_m=10., gap_m=1.,
            global_to_free=np.array([-1, 0, 1, -1]))
    return SimpleNamespace(
        cfg=cfg, N=4, fixed_idx=fixed, free_idx=free, fixed_V=np.array([10., 0.]),
        C=c, G=g, Cff=c[free,:][:,free], Gff=g[free,:][:,free],
        Gfb=g[free,:][:,fixed], gap=1., flux_Hz_cm2=1.,
        deposition_geometry=geometry, deposition_from_gap_fields=dep,
        deposition_result=result, deposition_residual_jacobian=jac,
        deposition_connectivity_kernels=lambda v: tuple(result(v,p).kernel for p in (-1,1)),
        full_from_free=lambda vf: np.r_[10.,vf,0.],
    )


@pytest.mark.parametrize("representation", ["ordinary", "split"])
def test_active_pair_conserves_total_charge_not_individual_charges(representation):
    model = _model()
    seed = np.array([10.,9.,4.,0.])
    if representation == "ordinary":
        v = solve_stationary_eqs(model,seed).potential_V
    else:
        solved = SplitEQSSolver(model).solve_stationary(SplitVoltageState.from_reference(seed))
        assert solved.max_normalized_current_error <= 1.
        v = solved.state.rounded_potential_V()
    np.testing.assert_allclose(v, [10.,6.,6.,0.], rtol=1e-13)
    # Independent crossing-edge charge of the pair, excluding internal C.
    total = lambda x: 2e-12*(x[1]-x[0])+3e-12*(x[2]-x[3])
    assert total(v) == pytest.approx(total(seed), rel=1e-13)
    assert not np.allclose((model.C@v)[1:3], (model.C@seed)[1:3], atol=0., rtol=1e-12)


@pytest.mark.parametrize("representation", ["ordinary", "split"])
def test_collective_constraint_does_not_certify_flat_source_branch(representation):
    model = _model(flat=True)
    seed = np.array([10.,9.,4.,0.])
    with pytest.raises(StationarySolveError, match="locally unanchored"):
        if representation == "ordinary":
            solve_stationary_eqs(model,seed)
        else:
            SplitEQSSolver(model).solve_stationary(SplitVoltageState.from_reference(seed))


def _kernel(matrix):
    return SimpleNamespace(receiver_nodes=np.arange(4), receiver_area_m2=np.ones(4),
                           K_sigma_C_m2_per_event=csc_matrix(matrix))


@pytest.mark.parametrize("second", [None, "terminal", "unbalanced", "anchored"])
def test_pairwise_invariant_is_removed_if_group_has_external_exchange(second):
    model = _model()
    # Internal pair source is conservative; a second column may connect it
    # to a fixed terminal or be an unresolved nonconservative projection.
    columns = [np.array([0.,1.,-1.,0.])]
    if second == "terminal":
        columns.append(np.array([1.,-1.,0.,0.]))
    elif second == "unbalanced":
        columns.append(np.array([0.,1.,-0.5,0.]))
    elif second == "anchored":
        model.Gfb = csc_matrix([[-1.,0.],[0.,0.]])
    constraints = _floating_charge_constraints(model, [_kernel(np.column_stack(columns))])
    if second is None:
        membership, charge = constraints
        np.testing.assert_array_equal(membership.toarray(), [[1.],[1.]])
        np.testing.assert_allclose(charge.toarray(), [[0.4,0.6]], rtol=1e-14)
    else:
        assert constraints is None
