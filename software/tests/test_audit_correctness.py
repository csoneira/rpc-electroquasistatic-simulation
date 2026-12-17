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
        "mesh_nodes": {
            f"{axis}_nodes_m": getattr(partial.model, axis).copy()
            for axis in (("x", "y", "z") if dimension == "3D" else ("x", "z"))
        },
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
    geometry = model.deposition_geometry
    fields = _flat_finite_fields(model, model.initial_state())
    assert fields.size == np.count_nonzero(~geometry.blocked_columns)
    assert np.any(geometry.blocked_columns)


def test_weighted_statistics_on_nonuniform_patches():
    from mrpc_analysis.shared.metrics import _weighted_summary
    mean, median, std, minimum, maximum = _weighted_summary(
        np.array([10.0, 20.0, 1000.0]), np.array([9.0, 1.0, 0.0])
    )
    assert mean == pytest.approx(11.0)
    assert std == pytest.approx(3.0)
    assert (minimum, maximum) == (10.0, 20.0)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_temporal_dataframe_restores_actual_flux(dimension):
    from mrpc_analysis.shared.metrics import temporal_history_dataframe
    sim = _simulation(dimension, 0.001, voltage_atol=100.0, active=True)
    schedule = OperationSchedule((
        OperationEvent(0.002, flux_scale=1.0),
        OperationEvent(0.004, flux_scale=0.0),
    ), initial_flux_scale=0.0)
    result = sim.run_transient(
        end_time_s=0.006, operation_schedule=schedule,
        recording_policy=RecordingPolicy.full_state_history(),
    )
    history = temporal_history_dataframe(result)
    on = history[history.time_s == 0.002]
    assert list(on.incident_flux_Hz_cm2) == [0.0, 1000.0]
    assert on.mean_abs_j_nAcm2.iloc[0] == 0.0
    assert on.mean_abs_j_nAcm2.iloc[1] > 0.0
    assert sim.model.flux_Hz_cm2 == 0.0


def test_embedded_electrodes_use_prescribed_nodes():
    from mrpc_analysis.shared.electrode_currents import terminal_groups, backward_euler_reaction
    spec = planar_spec("2D", 1)
    spec.cfg["world"].update(z_min_mm=-1.0, z_max_mm=6.0)
    model = simulation.build_model(spec)
    bottom, top = terminal_groups(model)
    assert np.all(bottom >= model.nx)
    assert np.all(top < model.N - model.nx)
    voltage = model.initial_state()
    state = model.implicit_step(voltage, 0.001)
    currents = backward_euler_reaction(model, voltage, state, 0.001)
    assert currents["I_plus_A"] == pytest.approx(currents["reaction_vector_A"][top].sum())
    assert currents["I_minus_A"] == pytest.approx(currents["reaction_vector_A"][bottom].sum())


def test_equilibrium_cutoff_snapshot_is_post_event():
    from mrpc_sim.shared.operations import PotentialEquilibriumCriterion
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    schedule = OperationSchedule((), equilibrium_hv_off=PotentialEquilibriumCriterion(
        window_s=0.001, relative_tolerance=0.9,
    ))
    result = sim.run_transient(
        end_time_s=0.002, operation_schedule=schedule,
        recording_policy=RecordingPolicy.full_state_history(snapshot_times_s=(0.001,)),
    )
    assert result.applied_operation_events[0]["time_s"] == pytest.approx(0.001)
    indices = np.flatnonzero(result.times_s == 0.001)
    assert len(indices) == 2
    np.testing.assert_array_equal(result.snapshots[0.001], result.potential_history_V[indices[-1]])


def test_exhausted_initial_wall_budget_does_not_advance(monkeypatch):
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    def unexpected_step(*args):
        raise AssertionError("solver ran after budget was exhausted")
    monkeypatch.setattr(sim.model, "implicit_step", unexpected_step)
    result = sim.run_transient(
        stop_policy=WallClockStop(1.0, 0.01),
        wall_time_before_transient_s=2.0,
    )
    assert result.stop_reason == "wall_clock_limit_reached"
    assert result.end_time_s == 0.0
    assert result.resume_checkpoint is not None


def test_analysis_refuses_changed_simulation_inputs(tmp_path, monkeypatch):
    from mrpc_analysis.shared import derived_point
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    result = sim.run_transient(end_time_s=0.001)
    point = tmp_path / "run" / "points" / "p0"
    save_point_result(result, point)
    monkeypatch.setattr(derived_point, "simulation_code_digest", lambda: "different")
    with pytest.raises(RuntimeError, match="simulation input digest differs"):
        derive_point_outputs(point)
    with pytest.warns(RuntimeWarning, match="reinterpreting"):
        output = derive_point_outputs(point, allow_changed_simulation_inputs=True)
    import json
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["input_provenance"]["status"] == "reinterpretation"


def test_region_summary_uses_active_source_area(tmp_path):
    from mrpc_analysis.shared.region_summary import summarize_stored_point
    from mrpc_analysis.shared.store import load_stored_point
    spec = planar_spec("3D", 2)
    spec.cfg["world3d"].update(y_min_mm=-5.0, y_max_mm=5.0)
    sim = simulation.SlowRPCSimulation(spec)
    result = sim.run_transient(end_time_s=0.001)
    point = tmp_path / "run" / "points" / "p0"
    save_point_result(result, point)
    derive_point_outputs(point)
    stored = load_stored_point(point)
    weights = stored.derived_state["active_source_area_m2"]
    fields = stored.derived_state["gap_effective_fields_V_m"]
    assert np.any(weights == 0.0)
    assert weights.sum() == pytest.approx(36e-6)
    assert summarize_stored_point(stored)["effective_gap_E_mean_kVcm"] == pytest.approx(
        np.average(np.abs(fields), weights=weights) / 1e5
    )


def test_configuration_inheritance_cycle(tmp_path):
    from mrpc_sim.shared.config import load_config
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text('{"_extends": "b.json"}')
    b.write_text('{"_extends": "a.json"}')
    with pytest.raises(ValueError, match="cyclic configuration inheritance"):
        load_config(a)


def test_default_charge_catalog_is_checkout_relative(tmp_path, monkeypatch):
    from mrpc_sim.stage1_run.step_1_deposition.charge_closures import default_charge_closure_registry_path
    from mrpc_sim.stage1_run.step_1_deposition.closure_inputs import CHARGE_CLOSURE_CATALOG
    fake = tmp_path / "configs/shared/charge_closures/catalog.json"
    fake.parent.mkdir(parents=True)
    fake.write_text("{}")
    monkeypatch.chdir(tmp_path)
    assert default_charge_closure_registry_path() == CHARGE_CLOSURE_CATALOG


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_gap_field_error_control_rejects_voltage_acceptable_step(dimension):
    loose = _simulation(dimension, 0.004, voltage_atol=1e6, fixed=False)
    reference = loose.run_transient(end_time_s=0.004)
    assert reference.supersteps == 1
    tight = _simulation(dimension, 0.004, voltage_atol=1e6, fixed=False)
    tight.spec.cfg[f"temporal{dimension.lower()}"]["adaptive_time"].update(
        gap_field_atol_V_m=1000.0, gap_field_rtol=0.0,
    )
    rows = []
    result = tight.run_transient(end_time_s=0.004, timing_callback=rows.append)
    attempts = [row for row in rows if row["event"] == "solver_attempt"]
    assert attempts[0]["details"]["normalized_potential_error"] < 1.0
    assert attempts[0]["details"]["normalized_gap_field_error"] > 1.0
    assert result.supersteps > 1
    assert all(row["details"]["normalized_gap_field_error"] <= 1.0
               for row in attempts if row["status"] == "accepted")


@pytest.mark.parametrize("setting", [
    {"gap_field_atol_V_m": 0.0}, {"gap_field_atol_V_m": float("nan")},
    {"gap_field_rtol": 0.1}, {"gap_field_rtol": -0.1},
])
def test_invalid_gap_field_error_controls(setting):
    with pytest.raises(ValueError, match="gap_field"):
        simulation.AdaptiveTimeControl.from_mapping(setting)


def test_masked_charge_closure_never_evaluates_inactive_fields():
    from mrpc_sim.stage1_run.step_1_deposition.charge_closures import evaluate_active_charge_closure
    cfg = {"rate_loading": {"deposited_charge_model": "tabulated_absolute_field",
                            "tabulated_absolute_field": {"E_abs_V_m": [0.0, 1.0], "q_pC": [0.0, 20.0]}}}
    charge, derivative = evaluate_active_charge_closure(
        np.array([[0.5, np.nan, np.inf]]), cfg, np.array([[False, True, True]])
    )
    np.testing.assert_allclose(charge, [[10e-12, 0.0, 0.0]])
    np.testing.assert_allclose(derivative, [[20e-12, 0.0, 0.0]])
    with pytest.raises(ValueError, match="finite"):
        evaluate_active_charge_closure(np.array([np.nan]), cfg, np.array([False]))


def test_resume_does_not_recompute_initial_state(monkeypatch):
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    partial = sim.run_transient(stop_policy=WallClockStop(1.0, 0.003),
                               wall_time_before_transient_s=2.0)
    restarted = _simulation("2D", 0.001, voltage_atol=100.0)
    def unexpected():
        raise AssertionError("checkpoint restart must not recompute the initial state")
    monkeypatch.setattr(restarted.model, "initial_state", unexpected)
    monkeypatch.setattr(restarted.model, "initial_state_report", unexpected)
    events = []
    result = restarted.run_transient(end_time_s=0.003, timing_callback=events.append, resume_state={
        "controller": partial.resume_checkpoint, "potential_V": partial.V,
        "mesh_nodes": {"x_nodes_m": partial.model.x.copy(),
                       "z_nodes_m": partial.model.z.copy()},
        "times_s": partial.times_s, "accepted_dt_s": partial.accepted_dt_s,
        "max_gap_field_change_fraction": partial.max_gap_field_change_fraction,
    })
    assert result.completed
    event = next(e for e in events if e["event"] == "initialize_state")
    assert event["details"] == {
        "unknowns": restarted.model.N, "initialization_mode": "checkpoint_restore",
    }


@pytest.mark.parametrize("factor", [1.0, 0.5])
def test_fractional_3d_disk_source_area_and_current(factor):
    from dataclasses import replace
    spec = planar_spec("3D", 2, active=True)
    spec.cfg["geometry3d"].update(
        spacer_geometry="disk", disk_spacer_diameter_mm=1.3,
        disk_spacer_centers_xy_mm=[[2.7, 0.1]],
    )
    spec.cfg["temporal3d"]["mesh"].update(
        dx_mm=2*factor, dy_mm=2*factor, deposition_patch_rule="fractional",
    )
    spec.cfg["rate_loading"].update(
        deposited_charge_model="constant",
        reference_charge={"source": "fixed_pC", "value_pC": 20.0},
    )
    model = simulation.build_model(spec)
    geometry = model.deposition_geometry
    expected_area = (36.0 - np.pi*0.65**2)*1e-6
    assert geometry.patch_area_m2.sum() == pytest.approx(expected_area, rel=1e-9)
    voltage = model.initial_state()
    deposition = model.deposition_result(voltage)
    expected_current = expected_area * spec.rate_hz_cm2 * 1e4 * 20e-12
    assert np.abs(deposition.current_A).sum()/2 == pytest.approx(expected_current, rel=1e-9)
    np.testing.assert_allclose(
        model.deposition_current_A(voltage),
        deposition.current_A, rtol=1e-12, atol=1e-25,
    )


def test_projected_area_uses_union_not_sum():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.projected_area import active_patch_areas
    # Overlapping rectangles cover 3 m^2, not the sum of their individual areas.
    area = active_patch_areas([0, 1, 2], [0, 1, 2],
                             rectangles=[(0, 2, 0, 1), (0, 1, 0, 2)])
    assert area.sum() == pytest.approx(1.0)
    # Duplicate disk shadows must be counted only once.
    area = active_patch_areas([-2, 0, 2], [-2, 0, 2],
                             disks=[(0, 0, 1), (0, 0, 1)])
    assert area.sum() == pytest.approx(16-np.pi, rel=1e-10)


def test_stale_derived_products_not_loaded_after_point_rerun(tmp_path):
    from mrpc_analysis.shared.store import load_stored_point
    point = tmp_path / "run" / "points" / "p0"
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    save_point_result(sim.run_transient(end_time_s=0.001), point)
    derive_point_outputs(point)
    assert load_stored_point(point).derived_state
    save_point_result(sim.run_transient(end_time_s=0.002), point)
    with pytest.warns(RuntimeWarning, match="stale or unverified"):
        stored = load_stored_point(point)
    assert not stored.derived_state
    assert not any(key.startswith("final_") for key in stored.diagnostics)
    derive_point_outputs(point)
    assert load_stored_point(point).derived_state


def test_derived_cache_requires_current_analysis_implementation(tmp_path, monkeypatch):
    from mrpc_analysis.shared import store
    from mrpc_analysis.shared.store import load_stored_point
    from mrpc_sim.shared.payload_integrity import sha256_file
    point = tmp_path / "run" / "points" / "p0"
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    save_point_result(sim.run_transient(end_time_s=0.001), point)
    raw_hash = sha256_file(point / "manifest.json")
    output = derive_point_outputs(point)
    assert load_stored_point(point).derived_state
    monkeypatch.setattr(store, "analysis_implementation_digest", lambda: "different")
    with pytest.warns(RuntimeWarning, match="stale or unverified"):
        assert not load_stored_point(point).derived_state
    monkeypatch.undo()
    marker = output / "manifest.json"
    original = marker.read_bytes()
    marker.write_text("{malformed", encoding="utf-8")
    with pytest.warns(RuntimeWarning, match="stale or unverified"):
        assert not load_stored_point(point).derived_state
    marker.write_bytes(original)
    assert load_stored_point(point).derived_state
    assert sha256_file(point / "manifest.json") == raw_hash


def test_derived_payload_checksum_is_verified(tmp_path):
    from mrpc_analysis.shared.store import load_stored_point
    point = tmp_path / "run" / "points" / "p0"
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    save_point_result(sim.run_transient(end_time_s=0.001), point)
    output = derive_point_outputs(point)
    with (output / "derived_state.npz").open("ab") as stream:
        stream.write(b"unexpected bytes")
    with pytest.raises(ValueError, match="derived payload checksum mismatch"):
        load_stored_point(point)


def test_model_rebuild_refreshes_cached_numeric_closure_inputs(tmp_path, monkeypatch):
    from mrpc_sim.stage1_run.step_1_deposition import closure_inputs
    path = tmp_path / "probe.csv"
    monkeypatch.setattr(closure_inputs, "CHARGE_CLOSURE_ROOT", tmp_path)
    path.write_text("q\n1\n")
    try:
        simulation.build_model(planar_spec("2D", 1))
        assert closure_inputs.load_numeric_charge_closure_input("probe.csv", ("q",))["q"][0] == 1
        path.write_text("q\n2\n")
        simulation.build_model(planar_spec("2D", 1))
        assert closure_inputs.load_numeric_charge_closure_input("probe.csv", ("q",))["q"][0] == 2
    finally:
        closure_inputs._load_numeric_table_cached.cache_clear()


def test_input_change_after_model_construction_is_rejected(monkeypatch):
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    monkeypatch.setattr(simulation, "simulation_code_digest", lambda: "changed")
    with pytest.raises(RuntimeError, match="inputs changed after model construction"):
        sim.run_transient(end_time_s=0.001)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_terminal_charge_records_two_half_steps_and_hv_impulse(dimension, tmp_path):
    from mrpc_analysis.shared.operating_state import history_scales, restore_scales
    from mrpc_analysis.shared.store import load_stored_point
    sim = _simulation(dimension, 0.001, voltage_atol=100.0, active=True)
    schedule = OperationSchedule((OperationEvent(0.002, hv_scale=1.0),),
                                 initial_hv_scale=0.0)
    policy = RecordingPolicy(record_potential_history=True,
                             record_terminal_reaction_history=True)
    result = sim.run_transient(end_time_s=0.005, operation_schedule=schedule,
                               recording_policy=policy)
    data = result.terminal_reaction_history
    q = data["terminal_charge_C"]
    mean_current = data["terminal_mean_current_A"]
    assert q.shape == (len(result.times_s), 2)
    assert np.all(np.isnan(mean_current[result.accepted_dt_s == 0]))
    event = np.flatnonzero(result.times_s == 0.002)[-1]
    assert np.max(np.abs(q[event])) > 0.0
    model = sim.model
    fixed = model.fixed_idx
    levels = data["terminal_nominal_voltage_V"]
    groups = [fixed[model.nominal_fixed_V == level] for level in levels]
    operations = history_scales(schedule.as_dict(), result.applied_operation_events,
                                result.times_s, result.accepted_dt_s)
    for i in range(1, len(result.times_s)):
        previous, current = result.potential_history_V[i-1:i+1]
        dt = result.accepted_dt_s[i]
        restore_scales(model, operations[i])
        expected = model.C @ (current-previous)
        if dt > 0.0:
            midpoint = model.implicit_step(previous, dt/2)
            for voltage in (midpoint, current):
                expected += (dt/2)*(model.G @ voltage - model.deposition_result(voltage).current_A)
        np.testing.assert_allclose(q[i], [expected[group].sum() for group in groups],
                                   rtol=1e-8, atol=1e-19)
    point = tmp_path / "run" / "points" / "p0"
    save_point_result(result, point)
    stored = load_stored_point(point)
    np.testing.assert_array_equal(stored.diagnostics["terminal_charge_C"], q)
    np.testing.assert_array_equal(stored.diagnostics["terminal_mean_current_A"], mean_current)


def test_terminal_charge_history_survives_wall_clock_checkpoint(tmp_path, monkeypatch):
    from mrpc_sim.storage.result_store import load_wall_clock_resume_state
    policy = RecordingPolicy(record_terminal_reaction_history=True)
    schedule = OperationSchedule((OperationEvent(0.002, hv_scale=1.0),), initial_hv_scale=0.0)
    def make():
        return _simulation("2D", 0.001, voltage_atol=100.0)
    complete = make().run_transient(end_time_s=0.005, operation_schedule=schedule,
                                    recording_policy=policy)
    clock = [0.0]
    monkeypatch.setattr(simulation, "perf_counter", lambda: clock[0])
    def timing(row):
        if row.get("event") == "operation_update" and row.get("status") == "scheduled":
            clock[0] = 2.0
    sim = make()
    partial = sim.run_transient(stop_policy=WallClockStop(1.0, 0.005, FixedTimeStop(0.005)),
                                operation_schedule=schedule, recording_policy=policy,
                                timing_callback=timing)
    assert partial.stop_reason == "wall_clock_limit_reached"
    point = tmp_path / "run" / "points" / "p0"
    save_point_result(partial, point)
    resume = load_wall_clock_resume_state(point, sim.spec, policy, schedule)
    assert resume is not None
    clock[0] = 0.0
    final = make().run_transient(end_time_s=0.005, operation_schedule=schedule,
                                 recording_policy=policy, resume_state=resume)
    np.testing.assert_allclose(final.terminal_reaction_history["terminal_charge_C"],
                               complete.terminal_reaction_history["terminal_charge_C"],
                               rtol=1e-9, atol=1e-19)


def test_terminal_reaction_output_request():
    from mrpc_sim.shared.recording import outputs_from_definition
    request = outputs_from_definition({"terminal_reaction_history": True})
    assert request.recording_policy().record_terminal_reaction_history
    with pytest.raises(TypeError, match="terminal_reaction_history"):
        outputs_from_definition({"terminal_reaction_history": "true"})


@pytest.mark.parametrize("shape", ["disk", "fishing_line"])
@pytest.mark.parametrize("spacing", [0.7, 1.3])
def test_fractional_2d_projected_area_and_current(shape, spacing):
    from dataclasses import replace
    spec = replace(planar_spec("2D", 2, active=True), spacer_shape=shape)
    spec.cfg["geometry"].update(spacer_width_mm=0.8, aligned_offset_mm=0.23)
    spec.cfg["temporal2d"]["fishing_line_diameter_mm"] = 0.8
    spec.cfg["temporal2d"]["mesh"].update(
        x_fine_dx_mm=spacing, x_medium_dx_mm=spacing, x_coarse_dx_mm=spacing,
        deposition_patch_rule="fractional",
    )
    spec.cfg["rate_loading"].update(
        deposited_charge_model="constant",
        reference_charge={"source": "fixed_pC", "value_pC": 20.0},
    )
    model = simulation.build_model(spec)
    expected_area = 5.2e-3 * model.depth
    assert model.deposition_geometry.patch_area_m2.sum() == pytest.approx(expected_area, rel=1e-12)
    result = model.deposition_result(model.initial_state())
    expected_current = expected_area * spec.rate_hz_cm2 * 1e4 * 20e-12
    assert np.abs(result.current_A).sum()/2 == pytest.approx(expected_current, rel=1e-12)
    assert result.current_A.sum() == pytest.approx(0.0, abs=1e-19)


def test_fractional_2d_union_and_clipping():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.projected_area import (
        active_patch_lengths, clipped_dual_edges,
    )
    edges = clipped_dual_edges([-2, -0.5, 0, 0.1, 0.6, 1, 2], 0, 1)
    lengths = active_patch_lengths(edges, [(-1, 0.2), (0.1, 0.3), (0.8, 2)])
    assert lengths.sum() == pytest.approx(0.5)
    assert np.all(lengths >= 0)


def test_fractional_2d_rejects_spread():
    spec = planar_spec("2D", 2)
    spec.cfg["temporal2d"]["mesh"]["deposition_patch_rule"] = "fractional"
    spec.cfg["deposition"] = {"backend": "local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(ValueError, match="fractional deposition patches"):
        simulation.build_model(spec)


@pytest.mark.parametrize("contact", ["center", "lower", "upper"])
@pytest.mark.parametrize("diameter", [0.0, -0.1, float("nan"), 1.01])
def test_fishing_line_rejects_invalid_diameter(contact, diameter):
    from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup
    spec = planar_spec("2D", 2)
    spec.cfg["geometry"]["fishing_line_contact_side"] = contact
    spec.cfg["temporal2d"]["fishing_line_diameter_mm"] = diameter
    with pytest.raises(ValueError, match="fishing-line diameter"):
        build_rpc_world_setup(spec.cfg, "aligned", "fishing_line", spec.rho_ohm_cm / 100)


@pytest.mark.parametrize("contact", ["center", "lower", "upper"])
def test_fishing_line_diameter_equal_to_gap_is_legal(contact):
    from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup
    spec = planar_spec("2D", 2)
    spec.cfg["geometry"]["fishing_line_contact_side"] = contact
    spec.cfg["temporal2d"]["fishing_line_diameter_mm"] = 1.0
    setup = build_rpc_world_setup(spec.cfg, "aligned", "fishing_line", spec.rho_ohm_cm / 100)
    spacers = [r for r in setup.active_world.regions if r.role == "spacer"]
    assert spacers
    assert spacers[0].geometry["radius_m"] == pytest.approx(0.0005)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_unscheduled_run_restores_nominal_conditions_after_previous_run(dimension):
    sim = _simulation(dimension, 0.001, voltage_atol=100.0, active=True)
    schedule = OperationSchedule((), initial_hv_scale=0.0, initial_flux_scale=0.0)
    off = sim.run_transient(end_time_s=0.002, operation_schedule=schedule)
    assert not np.any(off.V)
    nominal = sim.run_transient(end_time_s=0.002)
    fresh = _simulation(dimension, 0.001, voltage_atol=100.0, active=True)
    reference = fresh.run_transient(end_time_s=0.002)
    np.testing.assert_allclose(nominal.V, reference.V, rtol=1e-11, atol=1e-9)
    assert sim.model.flux_Hz_cm2 == sim.spec.rate_hz_cm2


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_hard_field_change_limit_rejects_and_retries(dimension):
    sim = _simulation(dimension, 0.004, voltage_atol=1e6, fixed=False)
    sim.spec.cfg[f"temporal{dimension.lower()}"]["adaptive_time"].update(
        enforce_max_gap_field_change=True, max_gap_field_change_fraction=0.01,
    )
    rows = []
    result = sim.run_transient(end_time_s=0.004, timing_callback=rows.append)
    attempts = [row for row in rows if row["event"] == "solver_attempt"]
    assert result.completed
    assert attempts[0]["status"] == "rejected_field_change"
    assert all(row["details"]["signed_active_field_change"] <= 0.01
               for row in attempts if row["status"] == "accepted")


def test_hard_field_change_limit_at_minimum_step():
    sim = _simulation("2D", 0.004, voltage_atol=1e6)
    sim.spec.cfg["temporal2d"]["adaptive_time"].update(
        enforce_max_gap_field_change=True, max_gap_field_change_fraction=1e-6,
    )
    with pytest.raises(RuntimeError, match="hard gap-field change limit exceeded"):
        sim.run_transient(end_time_s=0.004)


def test_hard_field_change_limit_does_not_reject_hv_jump():
    sim = _simulation("2D", 0.001, voltage_atol=1e6)
    sim.spec.cfg["temporal2d"]["adaptive_time"].update(
        enforce_max_gap_field_change=True, max_gap_field_change_fraction=1e-6,
    )
    schedule = OperationSchedule((OperationEvent(0.002, hv_scale=1.0),), initial_hv_scale=0.0)
    result = sim.run_transient(end_time_s=0.002, operation_schedule=schedule)
    assert result.completed
    assert result.accepted_dt_s[-1] == 0
    assert result.max_gap_field_change_fraction[-1] > 1e-6


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("closure", ["threshold", "constant", "clamped"])
@pytest.mark.parametrize("linear_solver", ["direct", "gmres"])
def test_stationary_locally_unanchored_modes_are_not_silently_accepted(dimension, closure, linear_solver):
    from scipy.sparse import csc_matrix
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
        StationarySolveError, solve_stationary_eqs,
    )
    spec = planar_spec(dimension, 2, active=True)
    spec.cfg[f"temporal{dimension.lower()}"]["stationary"] = {"linear_solver": linear_solver}
    if closure == "threshold":
        spec.cfg["rate_loading"]["tabulated_absolute_field"] = {
            "E_abs_V_m": [0.0, 4.8e6, 6e6], "q_pC": [0.0, 0.0, 30.0],
        }
    elif closure == "constant":
        spec.cfg["rate_loading"].update(
            deposited_charge_model="constant",
            reference_charge={"source": "fixed_pC", "value_pC": 20.0},
        )
    else:
        spec.cfg["rate_loading"]["tabulated_absolute_field"] = {
            "E_abs_V_m": [0.0, 6e5], "q_pC": [0.0, 20.0],
        }
    model = simulation.build_model(spec)
    seed = model.initial_state()
    model.Gff = csc_matrix(model.Gff.shape)
    model.Gfb = csc_matrix(model.Gfb.shape)
    with pytest.raises(StationarySolveError, match="locally unanchored Jacobian") as error:
        solve_stationary_eqs(model, seed)
    assert error.value.iteration == 1
    assert error.value.locally_unanchored_components > 0
    if closure == "threshold":
        assert error.value.component_net_residual_inf_A == 0.0
    else:
        assert error.value.component_net_residual_inf_A > 0.0


@pytest.mark.parametrize("event", [OperationEvent(0.001, hv_scale=0.0),
                                    OperationEvent(0.001, flux_scale=0.0)])
def test_final_state_seed_requires_actual_matching_conditions(tmp_path, event):
    from mrpc_sim.storage.result_store import load_final_state_seed
    sim = _simulation("2D", 0.001, voltage_atol=100.0, active=True)
    schedule = OperationSchedule((event,))
    result = sim.run_transient(end_time_s=0.002, operation_schedule=schedule)
    point = tmp_path / "source"
    save_point_result(result, point)
    with pytest.raises(ValueError, match="operating state"):
        load_final_state_seed(point, sim.spec)
    target_schedule = OperationSchedule(
        (), initial_hv_scale=0.0 if event.hv_scale is not None else 1.0,
        initial_flux_scale=0.0 if event.flux_scale is not None else 1.0,
    )
    seed = load_final_state_seed(point, sim.spec, operation_schedule=target_schedule)
    resumed = _simulation("2D", 0.001, voltage_atol=100.0, active=True).run_transient(
        end_time_s=0.001, operation_schedule=target_schedule,
        initial_potential_V=seed["potential_V"], initial_state_source="final_state_seed",
        initial_seed_provenance=seed["provenance"],
    )
    destination = tmp_path / "target"
    save_point_result(resumed, destination)
    import json
    manifest = json.loads((destination / "manifest.json").read_text())
    assert manifest["execution"]["initial_seed_provenance"] == seed["provenance"]


def test_log_rate_seed_requires_matching_endpoint_operations(tmp_path):
    from dataclasses import replace
    from mrpc_sim.storage.result_store import load_final_state_seed_for_point
    base = planar_spec("2D", 2, active=True)
    for i, rate in enumerate([100.0, 10000.0]):
        spec = replace(base, point_id=f"scan__p{i}", rate_hz_cm2=rate)
        sim = simulation.SlowRPCSimulation(spec)
        schedule = OperationSchedule((), initial_flux_scale=float(i))
        result = sim.run_transient(end_time_s=0.001, operation_schedule=schedule)
        save_point_result(result, tmp_path / "points" / spec.point_id)
    target = replace(base, point_id="scan__p2", rate_hz_cm2=1000.0)
    with pytest.raises(ValueError, match="operating state"):
        load_final_state_seed_for_point(tmp_path, target)
    # Replace the incompatible low-rate endpoint with a nominal-condition run.
    spec = replace(base, point_id="scan__p0", rate_hz_cm2=100.0)
    result = simulation.SlowRPCSimulation(spec).run_transient(end_time_s=0.001)
    save_point_result(result, tmp_path / "points" / spec.point_id)
    seed = load_final_state_seed_for_point(tmp_path, target)
    assert seed["provenance"]["method"] == "log_rate_interpolation"
    assert [row["weight"] for row in seed["provenance"]["source_points"]] == pytest.approx([0.5, 0.5])


def test_final_state_seed_cannot_silently_change_boundary_voltage():
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    seed = np.zeros(sim.model.N)
    with pytest.raises(ValueError, match="seed does not match prescribed voltages"):
        sim.run_transient(end_time_s=0.001, initial_potential_V=seed,
                          initial_state_source="final_state_seed")


def test_atomic_derived_manifest_failure_invalidates_prior_output(tmp_path, monkeypatch):
    from mrpc_sim.shared import atomic_json
    from mrpc_analysis.shared.store import load_stored_point
    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    point = tmp_path / "run" / "points" / "p0"
    save_point_result(sim.run_transient(end_time_s=0.001), point)
    output = derive_point_outputs(point)
    def failed_replace(*args):
        raise OSError("simulated publication failure")
    monkeypatch.setattr(atomic_json.os, "replace", failed_replace)
    with pytest.raises(OSError, match="publication failure"):
        derive_point_outputs(point)
    assert not (output / "manifest.json").exists()
    assert not list(output.glob(".manifest-*.tmp"))
    with pytest.warns(RuntimeWarning, match="stale or unverified"):
        assert not load_stored_point(point).derived_state


def test_physical_fishing_line_diameter_and_legacy_conflict():
    from mrpc_sim.stage0_setup.geometry_dimensions import fishing_line_diameter_mm

    cfg = {"geometry": {"gap_mm": 1.0, "fishing_line_diameter_mm": 0.8}}
    assert fishing_line_diameter_mm(cfg) == 0.8
    cfg["temporal2d"] = {"fishing_line_diameter_mm": 0.8}
    assert fishing_line_diameter_mm(cfg) == 0.8
    cfg["temporal2d"]["fishing_line_diameter_mm"] = 0.9
    with pytest.raises(ValueError, match="conflicting"):
        fishing_line_diameter_mm(cfg)
    del cfg["geometry"]["fishing_line_diameter_mm"]
    assert fishing_line_diameter_mm(cfg) == 0.9
