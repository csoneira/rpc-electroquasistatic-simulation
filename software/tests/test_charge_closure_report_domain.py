"""The synthetic q(E) plot must not cause spurious LUT extrapolation."""
import numpy as np
import pytest

from mrpc_analysis.shared import charge_closure_report as report
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import ChargeClosureDomainWarning


class FieldModel:
    def gap_effective_fields(self, potential):
        return np.asarray(potential, dtype=float)


def _cfg(policy="error"):
    return {
        "geometry": {"gap_mm": 0.2},
        "electrical": {"voltage_per_gap_V": 3600.0},
        "environment": {"internal_pressure_mbar": 1013.0},
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
            "tabulated_qEg_lut": {"out_of_support": policy},
        },
    }


def _product(cfg, fields):
    fields = np.asarray(fields, dtype=float) * 1.0e5
    return report.build_point_charge_closure_product(
        model=FieldModel(), cfg=cfg, final_potential_V=fields,
        history_potential_V=None, history_times_s=None,
    )


def test_plot_does_not_exceed_real_lut_upper_limit_under_strict_policy():
    metadata, arrays = _product(_cfg(), [100.0, 180.0])
    upper = metadata["table_field_support_kV_cm"][1]
    assert arrays["runtime_field_kV_cm"][-1] == upper
    assert metadata["field_above_support_accepted_state_samples"] == 0
    assert not metadata["extrapolation_observed"]


def test_actual_outside_field_is_not_hidden_by_plot_limit():
    with pytest.warns(ChargeClosureDomainWarning, match="field"):
        metadata, arrays = _product(_cfg("warn"), [100.0, 1000.0])
    assert metadata["field_above_support_accepted_state_samples"] == 1
    assert metadata["extrapolation_observed"]
    assert arrays["observed_field_kV_cm"][-1] == pytest.approx(1000.0)
    with pytest.raises(ValueError, match="field"):
        _product(_cfg(), [1000.0])


def test_unequal_contributing_curve_support_uses_intersection(monkeypatch):
    cfg = _cfg()
    cfg["geometry"]["gap_mm"] = 0.25
    table = np.array([
        (0.2, 1013., 10., 0.), (0.2, 1013., 200., 1.),
        (0.3, 1013., 20., 0.), (0.3, 1013., 150., 1.),
    ], dtype=[("gap_mm", float), ("pressure_mbar", float),
              ("field_kV_cm", float), ("q_pC_per_gap", float)])
    monkeypatch.setattr(report, "_table_for_spec", lambda *args: table)

    def evaluate(ratio, cfg):
        fields = ratio * cfg["electrical"]["voltage_per_gap_V"] / cfg["geometry"]["gap_mm"] / 100.
        assert np.max(fields) <= 150. + 1e-10
        return np.zeros_like(ratio), np.zeros_like(ratio)

    monkeypatch.setattr(report, "evaluate_charge_closure", evaluate)
    metadata, arrays = _product(cfg, [100.0])
    assert metadata["table_field_support_kV_cm"] == [20., 150.]
    assert arrays["runtime_field_kV_cm"][-1] == 150.
