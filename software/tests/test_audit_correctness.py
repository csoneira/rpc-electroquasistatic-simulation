"""Regression tests for the 2026-12-03 source audit."""
import numpy as np
import pytest

from mrpc_analysis.shared.derived_point import derive_point_outputs
from mrpc_analysis.shared.charge_closure_report import _flat_finite_fields
from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import WallClockStop, FixedTimeStop
from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
from mrpc_sim.storage.result_store import save_point_result
from test_adaptive_time_accuracy import _simulation
from test_planar_eqs_verification import planar_spec


def test_world_extension_preserves_detector_material_volume():
    def volumes(padding):
        spec = planar_spec("3D", 2)
        spec.cfg["world3d"].update(y_min_mm=-3.0-padding, y_max_mm=3.0+padding)
        model = simulation.build_model(spec)
        volume = model.dz[:, None, None] * model.dy[None, :, None] * model.dx[None, None, :]
        return [volume[model.role_elem == role].sum()
                for role in ("gas_gap", "resistive_plate")]
    np.testing.assert_allclose(volumes(0.0), volumes(6.0), rtol=1e-12, atol=0.0)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_resume_after_hv_step_preserves_state(dimension, monkeypatch):
    schedule = OperationSchedule((OperationEvent(0.003, hv_scale=1.0),),
                                 initial_hv_scale=0.0)
    def make():
        return _simulation(dimension, 0.001, voltage_atol=100.0)
    end = 0.006
    full = make().run_transient(end_time_s=end, operation_schedule=schedule)
    clock = [0.0]
    monkeypatch.setattr(simulation, "perf_counter", lambda: clock[0])
    def timing(row):
        if row.get("event") == "operation_update" and row.get("status") == "scheduled":
            clock[0] = 2.0
    partial = make().run_transient(
        stop_policy=WallClockStop(1.0, end, FixedTimeStop(end)),
        operation_schedule=schedule, timing_callback=timing,
    )
    assert partial.stop_reason == "wall_clock_limit_reached"
    assert partial.end_time_s == pytest.approx(0.003)
    resume = {
        "controller": partial.resume_checkpoint,
        "potential_V": partial.V,
        "times_s": partial.times_s,
        "accepted_dt_s": partial.accepted_dt_s,
        "max_gap_field_change_fraction": partial.max_gap_field_change_fraction,
    }
    clock[0] = 0.0
    restored = make().run_transient(
        end_time_s=end, operation_schedule=schedule, resume_state=resume,
    )
    assert restored.completed
    np.testing.assert_allclose(restored.V, full.V, rtol=1e-10, atol=1e-8)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_derived_current_and_residual_follow_actual_operations(tmp_path, dimension):
    sim = _simulation(dimension, 0.001, voltage_atol=100.0, active=True)
    schedule = OperationSchedule((
        OperationEvent(0.002, flux_scale=1.0),
        OperationEvent(0.004, flux_scale=0.0),
        OperationEvent(0.005, hv_scale=0.0),
    ), initial_flux_scale=0.0)
    result = sim.run_transient(
        end_time_s=0.006, operation_schedule=schedule,
        recording_policy=RecordingPolicy.full_state_history(),
    )
    point = tmp_path / "run" / "points" / "p0"
    save_point_result(result, point)
    output = derive_point_outputs(point)
    with np.load(output / "derived_state.npz") as final:
        assert not np.any(final["deposition_current_A"])
    with np.load(output / "derived_history.npz") as history:
        current = history["gap_current_density_A_cm2"]
        active = np.any(current != 0.0, axis=tuple(range(1, current.ndim)))
        on = np.flatnonzero(result.times_s == 0.002)
        off = np.flatnonzero(result.times_s == 0.004)
        assert len(on) == len(off) == 2
        assert not active[on[0]] and active[on[1]]
        assert active[off[0]] and not active[off[1]]
        assert not np.any(active[off[1]:])
    with np.load(output / "diagnostics.npz") as diag:
        expected = simulation.stationary_residual_inf_A(sim.model, result.V)
        assert float(diag["final_stationary_residual_inf_A"]) == pytest.approx(expected)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_closure_coverage_excludes_exterior(dimension):
    spec = planar_spec(dimension, 2)
    spec.cfg["world"].update(x_min_mm=-2.0, x_max_mm=8.0)
    model = simulation.build_model(spec)
    geometry = getattr(model, "_deposition_geometry", None)
    if geometry is None:
        geometry = model.deposition_geometry
    fields = _flat_finite_fields(model, model.initial_state())
    assert fields.size == np.count_nonzero(~geometry.blocked_columns)
    assert np.any(geometry.blocked_columns)
