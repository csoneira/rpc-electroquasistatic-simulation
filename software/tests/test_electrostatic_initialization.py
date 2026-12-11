"""Zero free-charge initialization and preservation of charged user seeds."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    certify_electrostatic_initial_state,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from test_planar_eqs_verification import planar_model, planar_spec, INITIAL_GAS_V


def _extreme_graph(model):
    f = model.free_idx
    hi = model.fixed_idx[np.argmax(model.fixed_V)]
    lo = model.fixed_idx[np.argmin(model.fixed_V)]
    model.C = laplacian(model.N, np.r_[np.full(f.size,hi),f],
                        np.r_[f,np.full(f.size,lo)],
                        np.r_[np.full(f.size,1e6),np.full(f.size,1e-12)])
    model.Cff = model.C[f,:][:,f]
    model.Cfb = model.C[f,:][:,model.fixed_idx]
    if model.dimension == "2D":
        model._factorize_capacitance()
    else:
        model._factorized_capacitance = None


@pytest.mark.parametrize("dimension", ["2D","3D"])
@pytest.mark.parametrize("method", ["direct","jacobi_cg"])
def test_planar_initial_state_is_certified(dimension, method):
    model = planar_model(dimension,2)
    model.cfg[f"temporal{dimension.lower()}"]["newton"] = {"capacitance_solver":method}
    if dimension == "2D":
        model._factorize_capacitance()
    ordinary = model.initial_state()
    report = model.initial_split_state_report()
    state = report.state
    np.testing.assert_allclose(model.gap_effective_fields(ordinary)*model.gap,
                               INITIAL_GAS_V, rtol=2e-10)
    np.testing.assert_allclose(state.rounded_potential_V(), ordinary, rtol=2e-10)
    assert report.diagnostics["initial_free_charge_relative_error"] < 1e-6
    np.testing.assert_array_equal(state.reference_V[model.fixed_idx], model.fixed_V)
    assert not np.any(state.correction_V[model.fixed_idx])


@pytest.mark.parametrize("dimension", ["2D","3D"])
def test_driver_default_initialization_preserves_weak_charge(dimension):
    point = planar_spec(dimension,1)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {"potential_representation":"split"}
    sim = SlowRPCSimulation(point)
    model = sim.model
    _extreme_graph(model)
    report = model.initial_state_report()
    ordinary = report.state
    assert report.diagnostics["initial_free_charge_certified"] is False
    with pytest.raises(RuntimeError, match="electrostatic initialization failed free-node charge"):
        certify_electrostatic_initial_state(model, ordinary)
    events = []
    result = sim.run_transient(end_time_s=0., timing_callback=events.append)
    span = model.fixed_V.max()-model.fixed_V.min()
    np.testing.assert_allclose(result.potential_correction_V[model.free_idx],
                               -span*1e-18,rtol=1e-14,atol=0.)
    event = next(e for e in events if e["event"] == "initialize_state")
    assert event["details"]["initial_refinements"] == 1
    assert event["details"]["capacitance_solve_count"] == 2
    solves = event["details"]["capacitance_solves"]
    assert len(solves) == 2
    assert all(row["capacitance_used_solver"] == "direct" for row in solves)
    assert event["details"]["capacitance_solve_s"] == sum(row["capacitance_solve_s"] for row in solves)
    assert event["details"]["capacitance_max_backward_error_inf"] == max(
        row["capacitance_backward_error_inf"] for row in solves)
    assert event["details"]["initial_free_charge_certified"] is True
    assert event["details"]["initial_free_charge_relative_error"] < 1e-6


@pytest.mark.parametrize("dimension", ["2D","3D"])
def test_charged_provided_split_state_is_not_reinitialized(dimension):
    point = planar_spec(dimension,1)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {"potential_representation":"split"}
    sim = SlowRPCSimulation(point)
    model = sim.model
    ref = model.initial_state()
    correction = np.zeros(model.N)
    correction[model.free_idx] = 1.
    seed = SplitVoltageState(ref, correction)
    with pytest.raises(RuntimeError,match="electrostatic initialization"):
        certify_electrostatic_initial_state(model, ref, correction)
    result = sim.run_transient(end_time_s=0., initial_potential_V=seed)
    np.testing.assert_array_equal(result.potential_reference_V,ref)
    np.testing.assert_array_equal(result.potential_correction_V,correction)


def test_reference_selection_precedes_charge_refinement():
    model = planar_model("2D",1)
    _extreme_graph(model)
    # Large finite threshold leaves every node its own reference component.
    state = model.initial_split_state(min_conductance_S=1e100)
    span = model.fixed_V.max()-model.fixed_V.min()
    np.testing.assert_allclose(state.correction_V[model.free_idx],-span*1e-18,
                               rtol=1e-14,atol=0.)


@pytest.mark.parametrize("dimension", ["2D","3D"])
def test_zero_hv_split_initial_state_does_not_solve(dimension, monkeypatch):
    model = planar_model(dimension,1)
    model.apply_operations(hv_scale=0.,flux_scale=0.)
    def forbidden(*args):
        raise AssertionError("zero voltage initialization must not solve")
    monkeypatch.setattr(model, "_solve_capacitance" if dimension == "2D" else "_capacitance_solve", forbidden)
    report = model.initial_split_state_report()
    state = report.state
    assert not np.any(state.reference_V)
    assert not np.any(state.correction_V)
    assert report.diagnostics["initial_free_charge_residual_inf_C"] == 0.
    assert "capacitance_solves" not in report.diagnostics
    assert "capacitance_used_solver" not in report.diagnostics


@pytest.mark.parametrize("dimension", ["2D","3D"])
def test_stationary_continuation_receives_certified_split_default(dimension, monkeypatch):
    from types import SimpleNamespace
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver
    sim = SlowRPCSimulation(planar_spec(dimension, 1))
    model = sim.model
    _extreme_graph(model)
    captured = []
    def capture(self, seed, **kwargs):
        captured.append(seed)
        # Isolate the initialization contract, not the stationary root solve.
        return SimpleNamespace(stationary=SimpleNamespace(
            state=seed, iterations=0, free_residual_inf_A=0.))
    monkeypatch.setattr(SplitEQSSolver, "continue_stationary", capture)
    sim.solve_stationary(continuation_dt_s=1e-3, continuation_max_steps=1)
    span = model.fixed_V.max()-model.fixed_V.min()
    np.testing.assert_allclose(captured[0].correction_V[model.free_idx],
                               -span*1e-18,rtol=1e-14,atol=0.)
    ref = captured[0].reference_V.copy()
    corr = np.zeros(model.N)
    corr[model.free_idx] = 2.
    supplied = SplitVoltageState(ref, corr)
    sim.solve_stationary(supplied, continuation_dt_s=1e-3, continuation_max_steps=1)
    assert captured[1] is supplied


@pytest.mark.parametrize("method", ["direct", "jacobi_cg"])
def test_split_initialization_on_proposal_planar_mesh(method):
    # Exercise a production proposal geometry where the ordinary strict
    # local charge certificate can fail in nearly equipotential regions.
    from copy import deepcopy
    from dataclasses import replace
    from pathlib import Path
    from mrpc_sim.proposal.plan import build_proposal_plan
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
    root = Path(__file__).resolve().parents[2]
    plan = build_proposal_plan(root / "configs" / "specific" / "proposals", "lippmann_riegler")
    point = next(p for p in plan.region.points if p.point_id.startswith("planar__")
                 and p.dimension == "2D" and p.rate_hz_cm2 == 500.
                 and p.cfg["rate_loading"]["deposited_charge_model"] == "lippmann_riegler_qEg_lut")
    cfg = deepcopy(point.cfg)
    cfg["temporal2d"]["newton"].update(capacitance_solver=method, capacitance_cg_rtol=1e-11)
    model = build_model(replace(point, cfg=cfg))
    ordinary_report = model.initial_state_report()
    ordinary = ordinary_report.state
    assert isinstance(ordinary_report.diagnostics["initial_free_charge_certified"], bool)
    split_report = model.initial_split_state_report()
    split = split_report.state
    assert split_report.diagnostics["initial_free_charge_certified"] is True
    certify_electrostatic_initial_state(model, split.reference_V, split.correction_V)
    np.testing.assert_allclose(split.rounded_potential_V(), ordinary, rtol=1e-8, atol=1e-7)
