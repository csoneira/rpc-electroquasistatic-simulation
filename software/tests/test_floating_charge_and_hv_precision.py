"""Charge constraints and split reference-changing field excursions."""
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    _floating_charge_constraints, solve_stationary_eqs,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import _split_gap_field_excursions
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState


@pytest.mark.parametrize("internal_C", [1., 1e6])
def test_floating_component_charge_ignores_internal_capacitance(internal_C):
    # Floating conductor nodes 1,2 connect capacitively to fixed 10,0 V
    # terminals with 2e-12 and 3e-12 F. The internal capacitance is irrelevant
    # to the conserved sum, but can swallow both weak diagonal contributions.
    c = laplacian(4, np.array([0, 1, 2]), np.array([1, 2, 3]),
                  np.array([2e-12, internal_C, 3e-12]))
    g = laplacian(4, np.array([1]), np.array([2]), np.array([4.]))
    free, fixed = np.array([1, 2]), np.array([0, 3])
    model = SimpleNamespace(
        cfg={}, _flux_Hz_cm2=0., N=4, C=c, G=g, free_idx=free, fixed_idx=fixed,
        fixed_V=np.array([10., 0.]), Cff=c[free,:][:,free],
        Gff=g[free,:][:,free], Gfb=g[free,:][:,fixed],
        full_from_free=lambda vf: np.r_[10., vf, 0.],
    )
    _, charge = _floating_charge_constraints(model)
    np.testing.assert_allclose(charge.toarray(), [[0.4, 0.6]], rtol=1e-14)
    seed = np.array([10., 9., 4., 0.])
    result = solve_stationary_eqs(model, seed)
    np.testing.assert_allclose(result.potential_V, [10., 6., 6., 0.], rtol=1e-14)
    def total(v):
        return 2e-12*(v[1]-v[0]) + 3e-12*(v[2]-v[3])
    assert total(result.potential_V) == pytest.approx(total(seed), rel=1e-14, abs=0.)


def test_two_floating_components_have_reciprocal_external_charge_constraints():
    # Component A=(1,2), B=(3), fixed=(0,4). Internal capacitor cancels.
    c = laplacian(5, np.array([0,1,2,3]), np.array([1,2,3,4]),
                  np.array([2e-12,1e6,5e-12,3e-12]))
    g = laplacian(5, np.array([1]), np.array([2]), np.array([4.]))
    free, fixed = np.array([1,2,3]), np.array([0,4])
    model = SimpleNamespace(N=5,C=c,free_idx=free,fixed_idx=fixed,
                            Cff=c[free,:][:,free],Gff=g[free,:][:,free],
                            Gfb=g[free,:][:,fixed])
    membership, charge = _floating_charge_constraints(model)
    np.testing.assert_array_equal(membership.toarray(), [[1,0],[1,0],[0,1]])
    expected = np.array([[2.,5.,-5.],[0.,-5.,8.]])
    expected /= np.abs(expected).sum(axis=1)[:,None]
    np.testing.assert_allclose(charge.toarray(), expected, rtol=1e-14, atol=0.)


@pytest.mark.parametrize("sign", [-1.,1.])
def test_reference_changing_event_preserves_sub_resolution_field_change(sign):
    geom = SimpleNamespace(upper_nodes=np.array([[1]]), lower_nodes=np.array([[0]]),
                           blocked_columns=np.array([[False]]))
    model = SimpleNamespace(gap=1e-3,E0=9e6,deposition_geometry=geom)
    # A common-mode reference jump leaves the gap field unchanged; only the
    # tiny correction changes it. Rounded fields cannot resolve this.
    old = SplitVoltageState([0.,sign*9000.], [0.,0.])
    new = SplitVoltageState([1000.,1000.+sign*9000.], [0.,1e-18])
    assert np.diff(old.rounded_potential_V())[0] == np.diff(new.rounded_potential_V())[0]
    with pytest.raises(ValueError,match="unchanged reference"):
        _split_gap_field_excursions(model,geom,old,new)
    signed, magnitude = _split_gap_field_excursions(
        model,geom,old,new,allow_reference_change=True)
    assert signed == pytest.approx(1e-18/9000.,rel=1e-14,abs=0.)
    assert magnitude == pytest.approx(signed,rel=1e-14,abs=0.)


def test_reference_changing_polarity_reversal_distinguishes_signed_and_magnitude():
    geom = SimpleNamespace(upper_nodes=np.array([[1]]), lower_nodes=np.array([[0]]),
                           blocked_columns=np.array([[False]]))
    model = SimpleNamespace(gap=1.,E0=10.,deposition_geometry=geom)
    old = SplitVoltageState.from_reference([0.,2.])
    new = SplitVoltageState.from_reference([0.,-2.])
    assert _split_gap_field_excursions(model,geom,old,new,
                                       allow_reference_change=True) == (0.4,0.)
