"""Independent physical impulse verification, separate from linear residuals."""
from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import certify_capacitive_jump
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import verify_linear_solution
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
from mrpc_sim.shared.run_contracts import FixedTimeStop
from mrpc_sim.shared.recording import RecordingPolicy
from test_planar_eqs_verification import planar_model, planar_spec, HV, INITIAL_GAS_V


def test_assembled_residual_can_certify_wrong_physical_jump():
    # A strong terminal-free capacitor and a weak free-return capacitor.
    # The weak term disappears from Cff's diagonal. The rounded linear
    # equation accepts a jump of 1 V on both driven and free nodes, even
    # though the return capacitor acquires charge without an injection.
    c = laplacian(3, np.array([0,1]), np.array([1,2]), np.array([1e6,1e-12]))
    model = SimpleNamespace(N=3, C=c, free_idx=np.array([1]))
    free = model.free_idx
    fixed = np.array([0,2])
    rhs = -(c[free,:][:,fixed] @ np.array([1.,0.]))
    assert verify_linear_solution(c[free,:][:,free], rhs, np.array([1.])) == (0.,0.)
    with pytest.raises(RuntimeError, match="free-node charge conservation"):
        certify_capacitive_jump(model, [1.,1.,0.])
    # Analytical split voltage: delta = -Cweak/(Cstrong+Cweak).
    correction = -1e-12/(1e6+1e-12)
    report = certify_capacitive_jump(model, [1.,1.,0.], [0.,correction,0.])
    assert report["hv_jump_free_charge_residual_inf_C"] < 1e-26


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("method", ["direct", "jacobi_cg"])
def test_planar_jump_charge_and_capacitive_division(dimension, method):
    model = planar_model(dimension, 2)
    model.cfg[f"temporal{dimension.lower()}"]["newton"] = {"capacitance_solver":method}
    if dimension == "2D":
        model._factorize_capacitance()
    model.apply_operations(hv_scale=0., flux_scale=0.)
    initial = model.initial_state()
    operation_report = model.apply_operations_report(hv_scale=1., flux_scale=0., potential_V=initial)
    final = operation_report.state
    np.testing.assert_allclose(model.gap_effective_fields(final)*model.gap,
                               INITIAL_GAS_V, rtol=2e-10)
    report = certify_capacitive_jump(model, final-initial)
    assert report["hv_jump_free_charge_relative_error"] < 1e-6
    assert "hv_jump_free_charge_residual_inf_C" in operation_report.diagnostics


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("representation", ["absolute", "split"])
def test_driver_rejects_bad_realized_hv_jump(dimension, representation, monkeypatch):
    point = planar_spec(dimension, 1)
    cfg = point.cfg[f"temporal{dimension.lower()}"]
    cfg["newton"] = {"potential_representation":representation}
    cfg["adaptive_time"] = dict(dt_initial_s=1e-4, dt_min_s=1e-4, dt_max_s=1e-4)
    sim = simulation.SlowRPCSimulation(point)
    from dataclasses import replace
    original = sim.model.apply_operations_report
    def corrupt(**kwargs):
        report = original(**kwargs)
        v = report.state
        if v is not None and kwargs["hv_scale"] == 1.:
            if isinstance(v, SplitVoltageState):
                correction = v.correction_V.copy()
                correction[sim.model.free_idx[0]] += 1.
                v = SplitVoltageState(v.reference_V, correction)
            else:
                v[sim.model.free_idx[0]] += 1.
        return replace(report, state=v)
    monkeypatch.setattr(sim.model, "apply_operations_report", corrupt)
    schedule = OperationSchedule((OperationEvent(1e-4, hv_scale=1.),),
                                 initial_hv_scale=0., initial_flux_scale=0.)
    with pytest.raises(RuntimeError, match="free-node charge conservation"):
        sim.run_transient(end_time_s=1e-4, operation_schedule=schedule)


@pytest.mark.parametrize("representation", ["absolute", "split"])
def test_driver_reports_realized_charge_certificate_without_terminal_history(representation):
    point = planar_spec("2D", 1)
    cfg = point.cfg["temporal2d"]
    cfg["newton"] = {"potential_representation":representation}
    cfg["adaptive_time"] = dict(dt_initial_s=1e-4, dt_min_s=1e-4, dt_max_s=1e-4)
    events = []
    schedule = OperationSchedule((OperationEvent(1e-4, hv_scale=1.),),
                                 initial_hv_scale=0., initial_flux_scale=0.)
    result = simulation.execute_point(point, FixedTimeStop(1e-4),
        operation_schedule=schedule, recording_policy=RecordingPolicy.final_only(),
        timing_callback=events.append)
    assert result.completed
    operation = next(e for e in events if e["event"] == "operation_update" and e["status"] == "scheduled")
    assert operation["details"]["realized_hv_jump_free_charge_relative_error"] < 1e-6
    assert result.terminal_reaction_history is None


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("failure", ["bad_jump", "bad_shape", "overflow"])
def test_failed_backend_operation_does_not_publish_setpoints(dimension, failure, monkeypatch):
    model = planar_model(dimension, 1, active=True)
    state = model.initial_state()
    fixed = model.fixed_V.copy()
    flux = model.flux_Hz_cm2
    if failure == "bad_jump":
        from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_reporting import CapacitanceSolveReport
        monkeypatch.setattr(
            model, "_solve_capacitance" if dimension == "2D" else "_capacitance_solve",
            lambda rhs: CapacitanceSolveReport(np.zeros_like(rhs), {}),
        )
        with pytest.raises(RuntimeError, match="free-node charge conservation"):
            model.apply_operations(hv_scale=0.5, flux_scale=0., potential_V=state)
    elif failure == "bad_shape":
        with pytest.raises(ValueError, match="incompatible shape"):
            model.apply_operations(hv_scale=0.5, flux_scale=0., potential_V=state[:1])
    else:
        with pytest.raises(ValueError, match="setpoints must be finite"):
            model.apply_operations(hv_scale=np.finfo(float).max, flux_scale=0.)
    np.testing.assert_array_equal(model.fixed_V, fixed)
    assert model.flux_Hz_cm2 == flux
