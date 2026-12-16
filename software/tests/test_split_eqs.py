"""Split-voltage reference tests with analytical active and transient limits."""
import numpy as np
import pytest
from types import SimpleNamespace
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import LocalGapColumnGeometry
from mrpc_sim.stage1_run.step_1_deposition.deposition_models import evaluate_local_gap_column_deposition
from mrpc_sim.stage1_run.step_1_deposition.deposition_jacobian import deposition_residual_jacobian
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_planar_eqs_verification import planar_model, HV, GAP_M, GLASS_M, RHO_OHM_CM


def _active_lead(lead):
    # HV -> finite metallic lead -> irradiated gap -> return.
    # q(E) is linear over the operating field range; the source behaves as
    # a parallel conductance of 1e-12 S in the gap.
    fixed, free = np.array([0, 2]), np.array([1])
    g = laplacian(3, np.array([0]), np.array([1]), np.array([lead]))
    c = laplacian(3, np.array([1]), np.array([2]), np.array([1e-12]))
    geom = LocalGapColumnGeometry(np.array([[2]]), np.array([[1]]),
                                  np.array([1.0]), 1.0, np.array([[False]]), 3)
    cfg = {"rate_loading": {"deposited_charge_model": "tabulated_absolute_field",
                            "tabulated_absolute_field": {"E_abs_V_m": [0.0, 2000.], "q_pC": [0.0, 0.2]}}}
    # Phi = 1e4 /m2, q_nominal=2e-13 C at 2000 V: slope 1e-12 S.
    def deposition(fields, structural_polarity=None):
        return evaluate_local_gap_column_deposition(
            E_V_m=fields, E0_V_m=2000., local_flux_Hz_cm2=np.array([1.]),
            geometry=geom, cfg=cfg, structural_polarity=structural_polarity)
    def jacobian(dep):
        return deposition_residual_jacobian(
            result=dep, geometry=geom, E0_V_m=2000., gap_m=1.,
            global_to_free=np.array([-1, 0, -1]))
    return SimpleNamespace(
        N=3, fixed_idx=fixed, free_idx=free, fixed_V=np.array([2000., 0.]),
        G=g, C=c, Gff=g[free,:][:,free], Gfb=g[free,:][:,fixed],
        Cff=c[free,:][:,free], cfg=cfg, gap=1., flux_Hz_cm2=1.,
        deposition_geometry=geom, deposition_from_gap_fields=deposition,
        deposition_residual_jacobian=jacobian,
    )


@pytest.mark.parametrize("lead", [1e-6, 1e-2, 1e2, 1e6])
def test_active_stationary_lead_preserves_current_below_voltage_resolution(lead):
    solver = SplitEQSSolver(_active_lead(lead))
    seed = SplitVoltageState.from_reference([2000., 2000., 0.])
    result = solver.solve_stationary(seed, current_atol_A=1e-30, current_rtol=1e-12)
    expected = 2000. / (1. / lead + 1e12)
    np.testing.assert_allclose(result.reaction_A[[0,2]], [expected, -expected], rtol=1e-10)
    assert result.max_normalized_current_error <= 1.0
    assert result.state.correction_V[1] == pytest.approx(-expected/lead, rel=1e-10, abs=1e-30)
    if lead == 1e6:
        assert result.state.rounded_potential_V()[1] == 2000.


@pytest.mark.parametrize("lead", [1e-6, 1e6])
def test_active_backward_euler_lead_keeps_split_state_across_steps(lead):
    solver = SplitEQSSolver(_active_lead(lead))
    state = SplitVoltageState.from_reference([2000., 2000., 0.])
    dt = 1e-6 if lead == 1e-6 else 1e-18
    expected = 0.
    for _ in range(4):
        expected = ((1e-12/dt)*expected - 2e-9) / (lead+1e-12+1e-12/dt)
        result = solver.step(state, dt, current_atol_A=1e-30, current_rtol=1e-10)
        state = result.state
        assert state.correction_V[1] == pytest.approx(expected, rel=1e-10, abs=1e-30)
        assert result.max_normalized_current_error <= 1.0


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_reference_matches_production_planar_limit(dimension):
    model = planar_model(dimension, 1, active=True)
    seed = SplitVoltageState.from_reference(model.initial_state())
    solver = SplitEQSSolver(model)
    stationary = solver.solve_stationary(seed)
    resistance_area = 2 * GLASS_M * RHO_OHM_CM / 100
    expected = HV / (1 + resistance_area * 1e7 * 30e-12 / HV)
    np.testing.assert_allclose(solver.fields(stationary.state)*GAP_M, expected, rtol=1e-10)
    step = solver.step(seed, 0.001)
    ordinary = model.implicit_step(seed.reference_V, 0.001)
    np.testing.assert_allclose(step.state.rounded_potential_V(), ordinary, rtol=1e-10, atol=1e-8)
    model.apply_operations(hv_scale=0.5, flux_scale=1.)
    with pytest.raises(ValueError, match="unchanged prescribed voltages"):
        solver.step(step.state, 0.001)


def test_split_state_is_immutable_and_does_not_alias_seed():
    ref = np.array([1., 2.])
    state = SplitVoltageState.from_reference(ref)
    ref[0] = 5.
    assert state.reference_V[0] == 1.
    with pytest.raises(ValueError):
        state.correction_V[0] = 1.


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_continuous_zero_spread_jacobian_at_zero_signed_field(dimension):
    model = planar_model(dimension, 1, active=True)
    model.apply_operations(hv_scale=0.0, flux_scale=1.0)
    state = model.initial_state()
    assert not np.any(state)
    dep = model.deposition_result(state)
    assert not np.any(dep.current_A)
    assert not np.any(dep.field_sign)
    jacobian = model.deposition_residual_jacobian(dep)
    assert jacobian.nnz > 0
    direction = np.linspace(-1., 1., model.free_idx.size)
    perturbation = np.zeros(model.N)
    perturbation[model.free_idx] = direction
    h = 1e-3
    plus = model.deposition_result(h * perturbation).current_A[model.free_idx]
    minus = model.deposition_result(-h * perturbation).current_A[model.free_idx]
    np.testing.assert_allclose(jacobian @ direction, -(plus-minus)/(2*h),
                               rtol=1e-10, atol=1e-20)
    if dimension == "3D":
        terms = model._local_deposition_terms(state)
        np.testing.assert_allclose(model._local_source_jacobian(terms[2]).toarray(),
                                   jacobian.toarray(), rtol=1e-12, atol=1e-25)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_discontinuous_constant_charge_does_not_invent_zero_field_slope(dimension):
    model = planar_model(dimension, 1, active=True)
    model.cfg["rate_loading"].update(
        deposited_charge_model="constant",
        reference_charge={"source": "fixed_pC", "value_pC": 20.0},
    )
    model.apply_operations(hv_scale=0., flux_scale=1.)
    state = model.initial_state()
    assert not np.any(model.deposition_result(state).current_A)
    assert model.deposition_residual_jacobian(model.deposition_result(state)).nnz == 0


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_continuation_crosses_flat_source_branch_in_two_gap_rpc(dimension):
    from test_planar_eqs_verification import planar_spec
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import StationarySolveError
    spec = planar_spec(dimension, 1, active=True)
    spec.cfg["geometry"].update(n_gaps=2, stagger_offsets_mm=[0., 0.])
    spec.cfg["world"]["z_max_mm"] = 8.
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"] = [RHO_OHM_CM]*3
    spec.cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": [0., 4.8e6, 6e6], "q_pC": [0., 0., 30.],
    }
    model = build_model(spec)
    solver = SplitEQSSolver(model)
    seed = SplitVoltageState.from_reference(model.initial_state())
    assert np.max(np.abs(solver.fields(seed)) / model.E0) < 0.8
    with pytest.raises(StationarySolveError, match="locally unanchored"):
        solver.solve_stationary(seed)
    solved = solver.continue_stationary(seed, dt_s=0.005, max_steps=40)
    assert 0 < solved.continuation_steps <= 40
    assert solved.stationary.max_normalized_current_error <= 1.
    field = solver.fields(solved.stationary.state) / model.E0
    assert np.min(field) > 0.8
    # In the planar symmetric limit the three glass plates carry the same
    # current density. Total HV = two gap drops + three glass drops.
    resistance_area = 3 * GLASS_M * RHO_OHM_CM / 100
    slope_A_m2 = 1e7 * 30e-12 / 0.2
    expected_ratio = (2*HV + resistance_area*slope_A_m2*0.8)/(2*HV + resistance_area*slope_A_m2)
    np.testing.assert_allclose(field, expected_ratio, rtol=1e-9, atol=1e-12)


def test_continuation_does_not_certify_underdetermined_flat_branch():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import StationaryContinuationError
    model = _active_lead(0.)
    model.cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": [0., 1000., 2000.], "q_pC": [0., 0., 0.2],
    }
    solver = SplitEQSSolver(model)
    seed = SplitVoltageState.from_reference([2000., 0., 0.])
    with pytest.raises(StationaryContinuationError, match="stagnated"):
        solver.continue_stationary(seed, dt_s=1., max_steps=2)


def test_continuation_rejects_invalid_budget():
    solver = SplitEQSSolver(_active_lead(1e-6))
    seed = SplitVoltageState.from_reference([2000., 2000., 0.])
    for dt, steps in [(0., 1), (float("nan"), 1), (1., 0), (1., 2.5)]:
        with pytest.raises(ValueError, match="continuation requires"):
            solver.continue_stationary(seed, dt_s=dt, max_steps=steps)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_production_checkpoint_preserves_both_voltage_arrays(dimension, tmp_path, monkeypatch):
    from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
    from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
    from mrpc_sim.shared.recording import RecordingPolicy
    from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
    from mrpc_sim.storage.result_store import load_wall_clock_resume_state, save_point_result
    from test_planar_eqs_verification import planar_spec

    point = planar_spec(dimension, 2, active=True)
    temporal = point.cfg[f"temporal{dimension.lower()}"]
    temporal["newton"] = {"potential_representation": "split"}
    temporal["adaptive_time"] = dict(dt_initial_s=1e-4, dt_min_s=1e-4, dt_max_s=1e-4)
    policy = RecordingPolicy.final_only()
    stop = FixedTimeStop(4e-4)
    schedule = OperationSchedule((OperationEvent(1e-4, hv_scale=0.9),))
    timer = [0.0]
    monkeypatch.setattr(simulation, "perf_counter", lambda: timer[0])

    def tick(event):
        if event["event"] == "solver_attempt" and event["status"] == "accepted":
            timer[0] = 2.0

    partial = execute_point(point, WallClockStop(1, target_policy=stop),
                            recording_policy=policy, operation_schedule=schedule,
                            timing_callback=tick)
    assert not partial.completed and 0 < partial.end_time_s < stop.end_time_s
    save_point_result(partial, tmp_path)
    checkpoint = load_wall_clock_resume_state(tmp_path, point, policy, schedule)
    assert checkpoint["controller"]["version"] == 2
    resumed = execute_point(point, stop, recording_policy=policy, resume_state=checkpoint,
                            operation_schedule=schedule)
    full = execute_point(point, stop, recording_policy=policy, operation_schedule=schedule)
    for name in ("potential_reference_V", "potential_correction_V", "times_s"):
        np.testing.assert_array_equal(getattr(resumed, name), getattr(full, name))


def test_production_stationary_continuation_exposes_certificate():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
    from test_planar_eqs_verification import planar_spec

    run = SlowRPCSimulation(planar_spec("2D", 2, active=True))
    with pytest.raises(ValueError, match="specify both"):
        run.solve_stationary(continuation_dt_s=0.005)
    result = run.solve_stationary(continuation_dt_s=0.005, continuation_max_steps=10)
    certificate = result.continuation
    assert certificate.history[-1].status == "stationary_certified"
    assert certificate.stationary.max_normalized_current_error <= 1
    assert result.residual_inf_A == certificate.stationary.free_residual_inf_A


def test_equipotential_reference_preserves_initial_voltage_and_finite_lead():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import equipotential_reference_state

    model = _active_lead(1e6)
    initial = np.array([2000., 2000. - 1e-8, 0.])
    state = equipotential_reference_state(model, initial, 1.)
    np.testing.assert_array_equal(state.rounded_potential_V(), initial)
    assert state.reference_V[0] == state.reference_V[1]
    result = SplitEQSSolver(model).solve_stationary(state)
    assert result.state.correction_V[1] != 0
    assert result.max_normalized_current_error <= 1


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_production_hv_jump_matches_analytical_capacitive_division(dimension):
    from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
    from mrpc_sim.shared.recording import RecordingPolicy
    from mrpc_sim.shared.run_contracts import FixedTimeStop
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
    from test_planar_eqs_verification import INITIAL_GAS_V, planar_spec

    point = planar_spec(dimension, 2)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {"potential_representation": "split"}
    time_s = 1e-4
    schedule = OperationSchedule((OperationEvent(time_s, hv_scale=1.),),
                                 initial_hv_scale=0., initial_flux_scale=0.)
    result = execute_point(point, FixedTimeStop(time_s), operation_schedule=schedule,
                           recording_policy=RecordingPolicy(record_terminal_reaction_history=True))
    assert result.completed
    state = SplitVoltageState(result.potential_reference_V, result.potential_correction_V)
    np.testing.assert_allclose(SplitEQSSolver(result.model).fields(state) * GAP_M,
                               INITIAL_GAS_V, rtol=2e-11, atol=0)
    reactions = result.terminal_reaction_history
    impulse = reactions["terminal_charge_C"].sum(axis=0)
    assert impulse[-1] > 0
    assert abs(impulse.sum()) < 1e-12 * abs(impulse[-1])


def test_split_final_analysis_uses_edge_current_below_absolute_voltage_resolution():
    from mrpc_analysis.shared.derived_point import _electrical_diagnostics
    model = _active_lead(1e6)
    model.nominal_fixed_V = model.fixed_V
    solver = SplitEQSSolver(model)
    result = solver.solve_stationary(SplitVoltageState.from_reference([2000., 2000., 0.]))
    deposition = model.deposition_from_gap_fields(solver.fields(result.state))
    diagnostic = _electrical_diagnostics(model, result.state, "3D", deposition)
    assert diagnostic["absolute_terminal_group_reaction_current_A"] == pytest.approx(4e-9, rel=1e-8)
    assert diagnostic["stationary_edge_residual_inf_A"] < 1e-17


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_derived_final_state_matches_signed_gap_fields(dimension, tmp_path):
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
    from mrpc_sim.storage.result_store import save_point_result
    from mrpc_analysis.shared.derived_point import derive_point_outputs
    from test_planar_eqs_verification import planar_spec
    point = planar_spec(dimension, 2, active=True)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {"potential_representation": "split"}
    result = SlowRPCSimulation(point).run_transient(end_time_s=0.0001)
    path = tmp_path / "run" / "points" / "p0"
    save_point_result(result, path)
    output = derive_point_outputs(path)
    solver = SplitEQSSolver(result.model)
    state = SplitVoltageState(result.potential_reference_V, result.potential_correction_V)
    with np.load(output / "derived_state.npz") as data:
        expected = solver.fields(state).reshape(result.model.gap_effective_fields(result.V).shape)
        np.testing.assert_array_equal(data["gap_effective_fields_V_m"], expected)
    import json
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["electrical_diagnostic_method"] == "edge_differences_of_split_potentials"


def test_split_seed_interpolation_keeps_sub_ulp_correction():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import interpolate_split_states
    a = SplitVoltageState([2000., 2000., 0.], [0., -2e-15, 0.])
    b = SplitVoltageState([2000., 2000., 0.], [0., -6e-15, 0.])
    result = interpolate_split_states(a, b, 0.25)
    assert result.difference(1, 0) == pytest.approx(-3e-15, rel=1e-14, abs=1e-30)
    assert result.rounded_potential_V()[1] == 2000.


def test_split_final_state_seed_preserves_arrays_and_controls(tmp_path):
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
    from mrpc_sim.storage.result_store import save_point_result, load_final_state_seed
    from test_planar_eqs_verification import planar_spec
    point = planar_spec("2D", 2, active=True)
    point.cfg["temporal2d"]["newton"] = {
        "potential_representation": "split",
        "split_newton": {"current_rtol": 1e-9, "max_iter": 60},
    }
    run = SlowRPCSimulation(point)
    result = run.run_transient(end_time_s=0.0001)
    save_point_result(result, tmp_path)
    seed = load_final_state_seed(tmp_path, point)
    np.testing.assert_array_equal(seed["split_state"].reference_V, result.potential_reference_V)
    np.testing.assert_array_equal(seed["split_state"].correction_V, result.potential_correction_V)
    restarted = SlowRPCSimulation(point).run_transient(
        end_time_s=0, initial_potential_V=seed["split_state"], initial_state_source="final_state_seed")
    np.testing.assert_array_equal(restarted.potential_correction_V, result.potential_correction_V)
    assert restarted.effective_solver_settings["split_newton"]["current_rtol"] == 1e-9
    assert restarted.effective_solver_settings["split_newton"]["max_iter"] == 60


@pytest.mark.parametrize("block", [{"max_iter": 1.5}, {"current_rtol": 1.0}, {"unknown": 1}])
def test_split_newton_rejects_invalid_explicit_controls(block):
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import split_newton_controls
    with pytest.raises(ValueError, match="split_newton"):
        split_newton_controls({"split_newton": block})


def test_split_backward_euler_diagnostic_matches_reference_current():
    from mrpc_analysis.shared.electrode_currents import backward_euler_reaction
    model = _active_lead(1e6)
    model.nominal_fixed_V = model.fixed_V
    solver = SplitEQSSolver(model)
    seed = SplitVoltageState.from_reference([2000., 2000., 0.])
    result = solver.step(seed, 1e-18)
    reaction = backward_euler_reaction(model, seed, result.state, 1e-18)
    np.testing.assert_allclose(reaction["reaction_vector_A"], result.reaction_A,
                               atol=1e-18, rtol=1e-8)
    np.testing.assert_allclose(reaction["terminal_reaction_A"], result.reaction_A[[2, 0]],
                               atol=1e-18, rtol=1e-8)


def test_split_gmres_retains_physical_current_certificate():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import split_newton_controls
    controls = split_newton_controls({"split_newton": {"linear_solver": {
        "method": "gmres", "preconditioner": "jacobi", "fallback_to_direct": False,
    }}})
    solver = SplitEQSSolver(_active_lead(1e6))
    result = solver.solve_stationary(SplitVoltageState.from_reference([2000.,2000.,0.]), **controls)
    assert result.max_normalized_current_error <= 1.
    assert result.reaction_A[0] == pytest.approx(2e-9, rel=1e-8)
    with pytest.raises(ValueError, match="method"):
        split_newton_controls({"split_newton": {"linear_solver": {"method": "cg"}}})


def test_stale_rounded_split_derived_product_is_not_reused(tmp_path):
    import json
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
    from mrpc_sim.storage.result_store import save_point_result
    from mrpc_analysis.shared.derived_point import derive_point_outputs
    from mrpc_analysis.shared.store import load_stored_point
    from test_planar_eqs_verification import planar_spec
    point = planar_spec("2D", 2, active=True)
    point.cfg["temporal2d"]["newton"] = {"potential_representation": "split"}
    result = SlowRPCSimulation(point).run_transient(end_time_s=0.0001)
    path = tmp_path / "run" / "points" / "p0"
    save_point_result(result, path)
    output = derive_point_outputs(path)
    assert load_stored_point(path).derived_state
    marker = output / "manifest.json"
    manifest = json.loads(marker.read_text())
    manifest["schema_version"] = 4
    manifest["electrical_diagnostic_method"] = "edge_differences_of_stored_potentials"
    marker.write_text(json.dumps(manifest))
    with pytest.warns(RuntimeWarning, match="stale or unverified"):
        assert not load_stored_point(path).derived_state
