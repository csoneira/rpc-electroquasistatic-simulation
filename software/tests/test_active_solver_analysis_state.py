"""State selection and provenance tests; no numerical evolution is performed."""
from types import SimpleNamespace
import json

import numpy as np
import pytest

from mrpc_analysis.specific.disk_spacer_active_solver_assessment import analyze
from mrpc_sim.shared.payload_integrity import point_payload_checksums
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from mrpc_sim.storage.timing_log import simulation_code_digest


class _Model:
    N = 3
    fixed_idx = np.array([0, 2])

    def apply_operations(self, *, hv_scale, flux_scale, potential_V=None):
        assert potential_V is None
        self.fixed_V = np.array([0., 2000.*hv_scale])
        self.flux_scale = flux_scale

    def deposition_from_gap_fields(self, fields):
        value = float(np.asarray(fields).reshape(-1)[0])*self.flux_scale
        return SimpleNamespace(closure_id="test", gap_current_density_A_cm2=np.array([value]),
                               current_A=np.array([value, -value, 0.]))

    def deposition_result(self, potential):
        return self.deposition_from_gap_fields([potential[1]-potential[2]])


class _SplitFields:
    def __init__(self, model):
        self.model = model

    def fields(self, state):
        assert isinstance(state, SplitVoltageState)
        return state.difference(np.array([1]), np.array([2]))


def _point(tmp_path, monkeypatch, *, split, active):
    model = _Model()
    monkeypatch.setattr(analyze, "build_model", lambda point: model)
    monkeypatch.setattr(analyze, "backend_for_dimension",
                        lambda dimension: SimpleNamespace(primitive_spatial_arrays=lambda m: {"x_nodes_m": np.arange(3.)}))
    monkeypatch.setattr(analyze, "SplitEQSSolver", _SplitFields)
    ref = np.array([0., 2000., 2000.]) if active else np.zeros(3)
    correction = np.array([0., 1e-18, 0.])
    arrays = {"potential_V": ref + correction if split else ref, "x_nodes_m": np.arange(3.)}
    if split:
        arrays.update(potential_reference_V=ref, potential_correction_V=correction)
    np.savez(tmp_path/"final_state.npz", **arrays)
    np.savez(tmp_path/"diagnostics.npz", time_s=[0., 10.])
    np.savez(tmp_path/"snapshots.npz", time_s=[6., 9.],
             potential_V=[[0., 1000., 1200.], [0., 0., 0.]])
    schedule = {"initial_hv_scale": .6, "initial_flux_scale": .25,
                "events": [{"time_s": 5., "hv_scale": 1., "flux_scale": 1.}]}
    events = [{"time_s": 8., "hv_scale": 1. if active else 0.,
               "flux_scale": 1. if active else 0.}]
    manifest = {"schema_version": 3, "simulation_input_digest": simulation_code_digest(),
        "point": {"cfg": {"temporal2d": {"newton": {"potential_representation": "split" if split else "absolute"}}},
                  "point_id": "p", "label": "test/p", "rho_ohm_cm": 1., "rate_hz_cm2": 100.,
                  "layout": "aligned", "spacer_shape": "disk", "dimension": "2D"},
        "execution": {"end_time_s": 10., "operation_schedule": schedule,
                      "applied_operation_events": events, "completed": not active},
        "payload_sha256": point_payload_checksums(tmp_path)}
    (tmp_path/"manifest.json").write_text(json.dumps(manifest))
    return model


def test_ordinary_snapshot_uses_realized_not_planned_scales(tmp_path, monkeypatch):
    model = _point(tmp_path, monkeypatch, split=False, active=False)
    report = analyze._deposition_diagnostic(tmp_path)
    assert report["deposition_state_time_s"] == 6.
    assert report["deposition_state_selection"] == "latest_active_snapshot"
    assert report["hv_scale"] == .6 and report["flux_scale"] == .25
    assert report["flux_Hz_cm2"] == 25.
    assert report["gap_current_density_max_abs_A_cm2"] == 50.
    assert model.flux_scale == .25


def test_active_split_uses_authoritative_final_pair(tmp_path, monkeypatch):
    _point(tmp_path, monkeypatch, split=True, active=True)
    report = analyze._deposition_diagnostic(tmp_path)
    assert report["deposition_state_time_s"] == 10.
    assert report["deposition_state_precision"] == "split_final"
    assert report["active_state_available"]
    assert report["gap_current_density_max_abs_A_cm2"] == pytest.approx(1e-18, rel=1e-12, abs=0.)


def test_dark_split_does_not_invent_active_current_from_snapshot(tmp_path, monkeypatch):
    _point(tmp_path, monkeypatch, split=True, active=False)
    report = analyze._deposition_diagnostic(tmp_path)
    assert report["deposition_state_selection"] == "final_state_active_split_unavailable"
    assert report["deposition_state_time_s"] == 10.
    assert not report["active_state_available"]
    assert not report["nonzero_deposition"]


def test_modified_raw_payload_is_rejected(tmp_path, monkeypatch):
    _point(tmp_path, monkeypatch, split=False, active=False)
    np.savez(tmp_path/"snapshots.npz", time_s=[6.], potential_V=[[0., 1., 1200.]])
    with pytest.raises(ValueError, match="checksum mismatch"):
        analyze._deposition_diagnostic(tmp_path)


def test_static_schedule_defaults_to_nominal_scales():
    assert analyze._current_scales({}) == (1., 1.)
    assert analyze._flux_window({}) == (0., None)


def test_work_counters_read_legacy_split_and_ordinary_2d_rows():
    legacy_split = {"newton_iterations": 5}
    ordinary_2d = {"nonlinear_iterations": 3, "nonlinear_linear_iterations": 7,
                   "nonlinear_direct_fallbacks": 1}
    new_split = {"nonlinear_iterations": 4, "nonlinear_krylov_iterations": 6,
                 "nonlinear_direct_fallbacks": 0}
    assert analyze._sum_work([legacy_split, ordinary_2d, new_split],
                             "nonlinear_iterations", "newton_iterations") == 12
    assert analyze._sum_work([ordinary_2d, new_split],
                             "nonlinear_krylov_iterations", "nonlinear_linear_iterations") == 13
    assert analyze._sum_work([legacy_split, new_split],
                             "nonlinear_krylov_iterations", "nonlinear_linear_iterations") is None
    assert analyze._sum_work([legacy_split], "nonlinear_direct_fallbacks") is None
    assert analyze._sum_work([{}], "nonlinear_direct_fallbacks") == 0
