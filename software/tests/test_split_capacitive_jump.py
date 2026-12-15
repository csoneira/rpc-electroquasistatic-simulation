"""Analytical high-contrast split capacitive jump regressions."""
from types import SimpleNamespace
import numpy as np
import pytest
from scipy.sparse.linalg import splu

from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    solve_split_capacitive_jump, apply_split_capacitive_jump, certify_capacitive_jump,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from test_planar_eqs_verification import planar_model, INITIAL_GAS_V


def _chain(strong=1e6, weak=1e-12):
    c = laplacian(3, np.array([0,1]), np.array([1,2]), np.array([strong,weak]))
    free, fixed = np.array([1]), np.array([0,2])
    model = SimpleNamespace(N=3, C=c, free_idx=free, fixed_idx=fixed,
                            fixed_V=np.zeros(2), Cff=c[free,:][:,free],
                            Cfb=c[free,:][:,fixed])
    return model, splu(model.Cff).solve


@pytest.mark.parametrize("polarity", [-1.,1.])
def test_split_jump_recovers_unrepresentable_capacitor_division(polarity):
    model, solve = _chain()
    jump, metrics = solve_split_capacitive_jump(model, np.array([polarity,0.]), solve)
    assert metrics["hv_jump_refinements"] == 1
    assert jump.reference_V[1] == polarity
    assert jump.correction_V[1] == pytest.approx(-polarity*1e-18, rel=1e-14, abs=0.)
    assert jump.rounded_potential_V()[1] == polarity
    assert metrics["hv_jump_free_charge_residual_inf_C"] < 1e-26
    # Equal opposite terminal impulse, independently calculated.
    q1 = 1e6 * jump.difference(np.array([0]), np.array([1]))[0]
    q2 = 1e-12 * jump.difference(np.array([2]), np.array([1]))[0]
    assert q1 == pytest.approx(polarity*1e-12, rel=1e-14, abs=0.)
    assert q1+q2 == pytest.approx(0., abs=1e-26)


def test_refinement_budget_rejects_nonconverging_correction():
    model, solve = _chain()
    calls = []
    def bad(rhs):
        calls.append(rhs.copy())
        return solve(rhs) if len(calls) == 1 else np.zeros_like(rhs)
    with pytest.raises(RuntimeError, match="free-node charge conservation"):
        solve_split_capacitive_jump(model, np.array([1.,0.]), bad, max_refinements=2)
    assert len(calls) == 3


def test_split_jump_retains_existing_small_charge_state():
    model, solve = _chain()
    old = SplitVoltageState([0.,9000.,0.], [0.,2e-18,0.])
    updated, metrics = apply_split_capacitive_jump(model, old, np.array([1.,0.]), solve)
    assert updated.reference_V[1] == 9001.
    assert updated.correction_V[1] == pytest.approx(1e-18, rel=1e-14, abs=0.)
    assert metrics["realized_hv_jump_free_charge_residual_inf_C"] < 1e-26


@pytest.mark.parametrize("dimension", ["2D","3D"])
@pytest.mark.parametrize("method", ["direct","jacobi_cg"])
def test_split_planar_backend_preserves_charge_and_noop(dimension, method):
    model = planar_model(dimension, 2)
    model.cfg[f"temporal{dimension.lower()}"]["newton"] = {"capacitance_solver":method}
    if dimension == "2D":
        model._factorize_capacitance()
    model.apply_operations(hv_scale=0., flux_scale=0.)
    old = SplitVoltageState.from_reference(model.initial_state())
    report = model.apply_operations_report(hv_scale=1., flux_scale=0., potential_V=old)
    state = report.state
    assert isinstance(state, SplitVoltageState)
    np.testing.assert_allclose(model.gap_effective_fields(state.rounded_potential_V())*model.gap,
                               INITIAL_GAS_V, rtol=2e-10)
    assert report.diagnostics["realized_hv_jump_free_charge_relative_error"] < 1e-6
    noop = model.apply_operations(hv_scale=1., flux_scale=0., potential_V=state)
    assert noop is state


@pytest.mark.parametrize("dimension", ["2D","3D"])
def test_split_backend_recovers_extreme_weak_edge(dimension):
    # Replace only the capacitor graph on a small production model. Every
    # free node has two terminal edges, so the system is nonsingular.
    model = planar_model(dimension,1)
    model.apply_operations(hv_scale=0.,flux_scale=0.)
    f = model.free_idx
    hi = model.fixed_idx[np.argmax(model.nominal_fixed_V)]
    lo = model.fixed_idx[np.argmin(model.nominal_fixed_V)]
    model.C = laplacian(model.N, np.r_[np.full(f.size,hi),f],
                        np.r_[f,np.full(f.size,lo)],
                        np.r_[np.full(f.size,1e6),np.full(f.size,1e-12)])
    model.Cff = model.C[f,:][:,f]
    model.Cfb = model.C[f,:][:,model.fixed_idx]
    if dimension == "2D":
        model._factorize_capacitance()
    else:
        model._factorized_capacitance = None
    old = SplitVoltageState.from_reference(np.zeros(model.N))
    ordinary_report = model.apply_operations_report(
        hv_scale=1.,flux_scale=0.,potential_V=old.rounded_potential_V())
    ordinary = ordinary_report.state
    # Ordinary precision cannot resolve this extreme correction. Its
    # backward-error check may pass but the strict certificate must not.
    assert ordinary_report.diagnostics["hv_jump_strict_charge_certified"] is False
    with pytest.raises(RuntimeError,match="free-node charge conservation"):
        certify_capacitive_jump(model,ordinary)
    model.apply_operations(hv_scale=0.,flux_scale=0.)
    report = model.apply_operations_report(hv_scale=1., flux_scale=0., potential_V=old)
    state = report.state
    span = model.nominal_fixed_V.max()-model.nominal_fixed_V.min()
    np.testing.assert_allclose(state.correction_V[f],-span*1e-18,rtol=1e-14,atol=0.)
    assert report.diagnostics["hv_jump_refinements"] == 1
    assert report.diagnostics["capacitance_solve_count"] == 2
    rows = report.diagnostics["capacitance_solves"]
    assert len(rows) == 2
    assert all(row["capacitance_used_solver"] == "direct" for row in rows)
    assert report.diagnostics["capacitance_solve_s"] == sum(row["capacitance_solve_s"] for row in rows)
    assert report.diagnostics["capacitance_max_backward_error_inf"] == max(
        row["capacitance_backward_error_inf"] for row in rows)


def test_grouped_split_jump_preserves_finite_lead_and_next_implicit_step():
    """Analytical lead/capacitor/source balance after a finite HV step."""
    from test_split_eqs import _active_lead
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver

    lead = 1e6
    capacitance = 1e-12
    source_conductance = 1e-12
    model = _active_lead(lead)
    model.C = laplacian(3, np.array([0, 1]), np.array([1, 2]),
                        np.array([capacitance, capacitance]))
    f, b = model.free_idx, model.fixed_idx
    model.Cff, model.Cfb = model.C[f, :][:, f], model.C[f, :][:, b]
    solve = splu(model.Cff).solve
    old = SplitVoltageState.from_reference([2000., 2000., 0.])
    next_fixed = np.array([1999.5, 0.])
    original, _ = apply_split_capacitive_jump(model, old, next_fixed, solve)
    transferred, metrics = apply_split_capacitive_jump(
        model, old, next_fixed, solve, min_conductance_S=1.,
    )
    assert original.reference_V[1] == 1999.75
    assert transferred.reference_V[1] == 1999.5
    assert transferred.correction_V[1] == .25
    np.testing.assert_array_equal(transferred.rounded_potential_V(),
                                  original.rounded_potential_V())
    assert metrics["split_reference_rebased_nodes"] == 1
    assert metrics["split_reference_transfer_error_inf_V"] == 0.
    assert model.fixed_V[0] == 2000.  # Caller commits setpoints only on success.
    model.fixed_V = next_fixed
    dt = .002
    result = SplitEQSSolver(model).step(transferred, dt)
    expected = ((2*capacitance/dt)*.25 - source_conductance*next_fixed[0]) / (
        lead + 2*capacitance/dt + source_conductance)
    assert result.state.correction_V[1] == pytest.approx(expected, rel=1e-8, abs=1e-24)
    assert result.max_normalized_current_error <= 1.
    # A finite conductive drop is retained, not an ideal equipotential short.
    assert result.state.difference(np.array([1]), np.array([0]))[0] != 0.


def test_grouped_jump_rejects_unequal_prescribed_voltages_without_mutation():
    model, solve = _chain(strong=1., weak=1.)
    model.G = laplacian(3, np.array([0, 1]), np.array([1, 2]),
                        np.array([2., 2.]))
    old = SplitVoltageState.from_reference(np.zeros(3))
    with pytest.raises(ValueError, match="group unequal prescribed voltages"):
        apply_split_capacitive_jump(model, old, np.array([1., 0.]), solve,
                                    min_conductance_S=1.)
    np.testing.assert_array_equal(model.fixed_V, [0., 0.])
    np.testing.assert_array_equal(old.reference_V, np.zeros(3))


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_backend_reuses_grouping_policy_at_hv_events(dimension):
    # Synthetic finite conductive and equal capacitor edges on real backend
    # interfaces, so the exact half-voltage capacitive division is known.
    model = planar_model(dimension, 1)
    model.cfg[f"temporal{dimension.lower()}"]["newton"] = {
        "split_reference_min_conductance_S": 1.}
    model.apply_operations(hv_scale=0., flux_scale=0.)
    f = model.free_idx
    hi = model.fixed_idx[np.argmax(model.nominal_fixed_V)]
    lo = model.fixed_idx[np.argmin(model.nominal_fixed_V)]
    model.G = laplacian(model.N, np.full(f.size, hi), f,
                        np.full(f.size, 1e6))
    model.C = laplacian(model.N, np.r_[np.full(f.size, hi), f],
                        np.r_[f, np.full(f.size, lo)], np.full(2*f.size, 1e-12))
    model.Cff = model.C[f, :][:, f]
    model.Cfb = model.C[f, :][:, model.fixed_idx]
    if dimension == "2D":
        model._factorize_capacitance()
    else:
        model._factorized_capacitance = None
    old = SplitVoltageState.from_reference(np.zeros(model.N))
    report = model.apply_operations_report(hv_scale=1., flux_scale=0., potential_V=old)
    state = report.state
    high = model.nominal_fixed_V.max()
    low = model.nominal_fixed_V.min()
    np.testing.assert_array_equal(state.reference_V[f], np.full(f.size, high))
    np.testing.assert_allclose(state.rounded_potential_V()[f], (high+low)/2.,
                               rtol=0., atol=1e-10)
    assert report.diagnostics["split_reference_rebased_nodes"] == f.size
    assert report.diagnostics["realized_hv_jump_free_charge_relative_error"] < 1e-6
    assert model.apply_operations(hv_scale=1., flux_scale=0., potential_V=state) is state


def test_grouped_storage_recovery_normalizes_ungrouped_nodes():
    # A small jump into a large pre-existing correction loses the weak-edge
    # impulse if the previous reference is retained. No selected G edges
    # here; grouping is enabled, so normalization of singleton nodes is legal.
    from fractions import Fraction
    model, solve = _chain(strong=1., weak=1e-13)
    model.G = laplacian(3, np.array([0, 1]), np.array([1, 2]),
                        np.array([.1, .1]))
    model.fixed_V = np.array([9000., 0.])
    old = SplitVoltageState([9000., 9000., 0.], [0., .04, 0.])
    next_fixed = np.array([9001., 0.])
    calls = []
    def counted(rhs):
        calls.append(rhs.copy())
        return solve(rhs)
    with pytest.raises(RuntimeError, match="realized HV jump"):
        apply_split_capacitive_jump(model, old, next_fixed, counted)
    original_count = len(calls)
    calls.clear()
    result, metrics = apply_split_capacitive_jump(
        model, old, next_fixed, counted, min_conductance_S=1.)
    assert metrics["split_storage_recovered"] is True
    assert len(calls) == original_count
    assert abs(result.correction_V[1]) < 1e-10
    q = lambda x: Fraction.from_float(float(x))
    dv = [q(r1)-q(r0)+q(c1)-q(c0) for r1, r0, c1, c0 in
          zip(result.reference_V, old.reference_V,
              result.correction_V, old.correction_V)]
    edge1 = q(1.) * (dv[1]-dv[0])
    edge2 = q(1e-13) * (dv[1]-dv[2])
    assert abs(edge1+edge2) <= q(1e-30)+q(1e-6)*(abs(edge1)+abs(edge2))
    np.testing.assert_array_equal(result.reference_V[model.fixed_idx], next_fixed)
    np.testing.assert_array_equal(model.fixed_V, [9000., 0.])
    np.testing.assert_array_equal(old.correction_V, [0., .04, 0.])


def test_grouped_storage_recovery_rejects_unrepresentable_grouped_pair():
    model, solve = _chain(strong=1., weak=1e-13)
    # Force the free node to retain the high terminal's reference.
    # The correction's binary64 spacing is then insufficient.
    model.G = laplacian(3, np.array([0, 1]), np.array([1, 2]),
                        np.array([2., .1]))
    model.fixed_V = np.array([9000., 0.])
    old = SplitVoltageState([9000., 9000., 0.], [0., .04, 0.])
    with pytest.raises(RuntimeError, match="realized HV jump") as exc:
        apply_split_capacitive_jump(model, old, np.array([9001., 0.]), solve,
                                    min_conductance_S=1.)
    assert exc.value.__cause__ is not None
    np.testing.assert_array_equal(model.fixed_V, [9000., 0.])
    np.testing.assert_array_equal(old.correction_V, [0., .04, 0.])


@pytest.mark.parametrize("polarity", [-1., 1.])
def test_grouped_recovery_allows_certified_adjacent_rounded_companion(polarity):
    from fractions import Fraction
    from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
        _recover_grouped_jump_storage, _certify_recovery_companion,
    )
    model, _ = _chain(strong=1., weak=1.)
    model.G = laplacian(3, np.array([0, 1]), np.array([1, 2]),
                        np.array([2., .1]))
    model.fixed_V = polarity * np.array([1900., 0.])
    c = polarity * 40.67426979958384
    tiny = polarity * 2.**-49
    old = SplitVoltageState(polarity*np.array([1900.,1900.,0.]), [0.,c,0.])
    jump = SplitVoltageState(np.zeros(3), [0.,tiny,0.])
    recovered, metrics = _recover_grouped_jump_storage(
        model, old, jump, model.fixed_V, 1.)
    q = lambda x: Fraction.from_float(float(x))
    terms = tuple(zip(old.reference_V, old.correction_V,
                      jump.reference_V, jump.correction_V))
    rounded = np.array([float(sum(map(q,t))) for t in terms])
    assert recovered.correction_V[1] == c
    assert recovered.reference_V[1] == model.fixed_V[0]
    assert recovered.rounded_potential_V()[1] != rounded[1]
    assert np.nextafter(rounded[1], recovered.rounded_potential_V()[1]) == recovered.rounded_potential_V()[1]
    assert metrics["split_storage_rounded_changed_nodes"] == 1
    assert metrics["split_storage_rounded_change_inf_V"] == abs(np.spacing(rounded[1]))
    # Merely being adjacent is insufficient: a non-nearest correction
    # must be rejected, even when it yields the same rounded companion.
    bad = recovered.correction_V.copy()
    bad[1] = np.nextafter(bad[1], -polarity*np.inf)
    corrupted = SplitVoltageState(recovered.reference_V, bad)
    assert np.array_equal(corrupted.rounded_potential_V(), recovered.rounded_potential_V())
    with pytest.raises(RuntimeError, match="beyond certified nearest residual"):
        _certify_recovery_companion(terms, corrupted, rounded, np.array([0,1]))
    with pytest.raises(RuntimeError, match="ungrouped rounded target"):
        _certify_recovery_companion(terms, recovered, rounded, np.array([0]))
    np.testing.assert_array_equal(old.correction_V, [0.,c,0.])
