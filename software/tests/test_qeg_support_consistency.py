"""Shared nominal/runtime q(E,P,g) support and curve identity contracts."""
from copy import deepcopy

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition import rate_loading as rate
from mrpc_sim.stage1_run.step_1_deposition.charge_closures import (
    evaluate_charge_closure, charge_closure_scope_warnings,
)


def _cfg(gap=0.2, pressure=1000., field=100., mode="error", name="alice_250um_empirical"):
    return {"geometry":{"gap_mm":gap},
            "electrical":{"voltage_per_gap_V":field*gap*100.},
            "environment":{"internal_pressure_mbar":pressure},
            "rate_loading":{"deposited_charge_model":name,
                "tabulated_qEg_lut":{"table_file":"custom.csv","out_of_support":mode}}}


def _mock_table(monkeypatch, rows):
    data = np.asarray(rows, dtype=float)
    calls = []
    def load(path, columns):
        calls.append(path)
        assert path == "custom.csv"
        return dict(zip(columns, data.T))
    monkeypatch.setattr(rate, "load_numeric_charge_closure_input", load)
    return calls


@pytest.mark.parametrize("gap,pressure", [(0.2,1000.),(0.2000001,1000.005)])
def test_close_but_distinct_axis_coordinates_are_not_merged(monkeypatch, gap, pressure):
    rows = [(g,p,e,q) for g,gain in [(0.2,1.),(0.2000001,3.)]
            for p,pgain in [(1000.,1.),(1000.005,2.)]
            for e,q in [(0.,0.),(200.,gain*pgain*2.)]]
    _mock_table(monkeypatch, rows)
    cfg = _cfg(gap,pressure)
    q,dq = evaluate_charge_closure(np.array([1e7]),cfg)
    expected = 1. if gap == 0.2 else 6.
    np.testing.assert_allclose(q/1e-12,[expected],rtol=1e-14)
    np.testing.assert_allclose(dq/1e-12,[expected/1e7],rtol=1e-14,atol=0.)
    assert not charge_closure_scope_warnings(cfg)


@pytest.mark.parametrize("gap,pressure,expected_outside", [
    (0.2,1000.,True),(0.3,1000.,False),(0.25,1000.,True),
    (0.2,1100.,False),(0.2,1050.,True),(0.3,1100.,False),
])
def test_nominal_scope_matches_contributing_curve_upper_support(monkeypatch,gap,pressure,expected_outside):
    rows = [(g,p,e,q) for g in (0.2,0.3) for p in (1000.,1100.)
            for e,q in [(0.,0.),(80. if (g,p)==(0.2,1000.) else 120.,2.)]]
    calls = _mock_table(monkeypatch,rows)
    cfg = _cfg(gap,pressure)
    messages = charge_closure_scope_warnings(cfg)
    assert bool(messages) == expected_outside
    if expected_outside:
        assert "upper limit (80 kV/cm)" in messages[0]
        with pytest.raises(ValueError,match="upper limit"):
            evaluate_charge_closure(np.array([1e7]),cfg)
    else:
        q,dq = evaluate_charge_closure(np.array([1e7]),cfg)
        np.testing.assert_allclose(q/1e-12,[100./60.],rtol=1e-14)
    assert calls == ["custom.csv","custom.csv"]


def test_generic_lut_scope_uses_override_and_low_turnoff(monkeypatch):
    _mock_table(monkeypatch,[(0.2,1000.,80.,2.),(0.2,1000.,120.,4.)])
    cfg = _cfg(field=60.,name="tabulated_qEg_lut")
    assert "declared turnoff convention" in charge_closure_scope_warnings(cfg)[0]
    q,dq = evaluate_charge_closure(np.array([6e6]),cfg)
    assert q[0] == dq[0] == 0.


def test_pressure_gap_field_interpolation_and_derivative(monkeypatch):
    rows = [(g,p,e,(g/0.1+p/1000.)*e/100.) for g in (0.2,0.3)
            for p in (1000.,1100.) for e in (0.,100.,200.)]
    _mock_table(monkeypatch,rows)
    cfg = _cfg(gap=0.25,pressure=1050.,field=100.)
    q,dq = evaluate_charge_closure(np.array([0.,5e6,1e7,2e7]),cfg)
    np.testing.assert_allclose(q/1e-12,[0.,1.775,3.55,7.1],rtol=1e-14)
    np.testing.assert_allclose(dq/1e-12,np.array([3.55,3.55,3.55,0.])/1e7,rtol=1e-14,atol=0.)
    # Interior analytic derivative with independently chosen finite difference.
    plus = evaluate_charge_closure(np.array([5e6+100.]),cfg)[0]
    minus = evaluate_charge_closure(np.array([5e6-100.]),cfg)[0]
    np.testing.assert_allclose((plus-minus)/200.,dq[1:2],rtol=1e-10,atol=0.)


@pytest.mark.parametrize("mode",["allow","warn","error"])
def test_nonfinite_absolute_field_is_not_endpoint_extension(monkeypatch,mode):
    _mock_table(monkeypatch,[(0.2,1000.,0.,0.),(0.2,1000.,120.,4.)])
    cfg = _cfg(mode=mode)
    with pytest.raises(ValueError,match="absolute field must be finite"):
        evaluate_charge_closure(np.array([np.inf]),cfg)


@pytest.mark.parametrize("override",[None,"","  "])
def test_blank_override_uses_catalog_table_for_both_paths(monkeypatch,override):
    calls = []
    def load(path, columns):
        calls.append(path)
        assert path == "alice_250um_empirical.csv"
        return dict(zip(columns,np.array([[0.2,1000.,0.,0.],
                                         [0.2,1000.,120.,4.]]).T))
    monkeypatch.setattr(rate,"load_numeric_charge_closure_input",load)
    cfg = _cfg()
    cfg["rate_loading"]["tabulated_qEg_lut"]["table_file"] = override
    assert not charge_closure_scope_warnings(cfg)
    q,dq = evaluate_charge_closure(np.array([1e7]),cfg)
    assert q[0]/1e-12 == pytest.approx(100./30.,rel=1e-14)
    assert calls == ["alice_250um_empirical.csv"]*2


def test_interior_exact_axis_coordinate_ignores_zero_weight_neighbor(monkeypatch):
    rows = [(g,p,e,q) for g in (0.1,0.2,0.3) for p in (900.,1000.,1100.)
            for e,q in [(0.,0.),(120. if (g,p)==(0.2,1000.) else 80.,2.)]]
    _mock_table(monkeypatch,rows)
    cfg = _cfg()
    assert not charge_closure_scope_warnings(cfg)
    q,dq = evaluate_charge_closure(np.array([1e7]),cfg)
    np.testing.assert_allclose(q/1e-12,[100./60.],rtol=1e-14)
