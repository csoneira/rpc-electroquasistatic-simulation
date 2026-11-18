from __future__ import annotations

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.irradiation import irradiation_shape, local_flux_density_Hz_cm2
from software.tests.support import build_2d_model


def _nodes():
    x = np.linspace(0.0, 0.010, 11)
    dx = np.diff(x)
    w = np.empty_like(x)
    w[0] = 0.5 * dx[0]
    w[-1] = 0.5 * dx[-1]
    w[1:-1] = 0.5 * (dx[:-1] + dx[1:])
    return x, w


def test_uniform_is_exact_legacy_flux():
    x, w = _nodes()
    cfg = {"irradiation": {"profile": "uniform", "normalization": "mean"}}
    local = local_flux_density_Hz_cm2(x, w, 1234.0, cfg)
    assert np.all(local == 1234.0)


def test_gaussian_peak_normalization():
    x, w = _nodes()
    cfg = {
        "irradiation": {
            "profile": "gaussian",
            "normalization": "peak",
            "parameters": {"center_mm": 5.0, "sigma_mm": 1.0},
        }
    }
    shape = irradiation_shape(x, w, cfg)
    assert shape[5] == pytest.approx(1.0)
    assert shape[4] == pytest.approx(shape[6])
    assert shape[0] < shape[4]


def test_mean_normalization_conserves_integrated_rate():
    x, w = _nodes()
    cfg = {
        "irradiation": {
            "profile": "gaussian",
            "normalization": "mean",
            "parameters": {"center_mm": 4.0, "sigma_mm": 1.3},
        }
    }
    local = local_flux_density_Hz_cm2(x, w, 250.0, cfg)
    weighted_mean = np.sum(local * w) / np.sum(w)
    assert weighted_mean == pytest.approx(250.0)


def test_box_and_square_alias_match():
    x, w = _nodes()
    block = {
        "normalization": "peak",
        "parameters": {"x_min_mm": 3.0, "x_max_mm": 7.0},
    }
    box = irradiation_shape(x, w, {"irradiation": {"profile": "box", **block}})
    square = irradiation_shape(x, w, {"irradiation": {"profile": "square", **block}})
    assert np.array_equal(box, square)
    assert np.all(box[(x >= 0.003) & (x <= 0.007)] == 1.0)
    assert np.all(box[(x < 0.003) | (x > 0.007)] == 0.0)


def test_delta_mean_normalization_preserves_integral():
    x, w = _nodes()
    cfg = {
        "irradiation": {
            "profile": "delta",
            "normalization": "mean",
            "parameters": {"center_mm": 5.2},
        }
    }
    shape = irradiation_shape(x, w, cfg)
    assert np.count_nonzero(shape) == 1
    assert np.argmax(shape) == 5
    assert np.sum(shape * w) == pytest.approx(np.sum(w))


def _model_cfg(profile="gaussian"):
    return {
        "geometry": {
            "n_gaps": 1,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.35,
            "spacer_width_mm": 0.01,
            "domain_mm": 10.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        },
        "electrical": {
            "voltage_per_gap_V": 2500.0,
            "epsilon_r_glass": 7.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 3.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
        },
        "temporal2d": {"fishing_line_diameter_mm": 0.25},
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": 2.0},
        },
        "irradiation": {
            "profile": profile,
            "normalization": "peak",
            "parameters": {"center_mm": 5.0, "sigma_mm": 1.0},
        },
        "avalanche": {},
    }


def test_canonical_source_uses_local_flux_and_flux_setter_refreshes_profile():
    cfg = _model_cfg()
    x = np.linspace(0.0, 0.010, 11)
    z = np.array([0.0, 0.00035, 0.00060, 0.00095])
    model = build_2d_model(
        x,
        z,
        layout="aligned",
        spacer_shape="disk",
        rho_ohm_m=1e10,
        rate_hz_cm2=1000.0,
        cfg=cfg,
    )
    V = model.initial_state()
    _, jmap = model.source_vector(V)
    assert not np.any(model.blocked_columns)
    assert np.allclose(np.abs(jmap[0]), model.local_flux_Hz_cm2 * 2.0e-12)

    old = model.local_flux_Hz_cm2.copy()
    model.flux_Hz_cm2 = 2500.0
    assert np.allclose(model.local_flux_Hz_cm2, old * 2.5)


def test_invalid_profile_rejected():
    x, w = _nodes()
    with pytest.raises(ValueError):
        irradiation_shape(x, w, {"irradiation": {"profile": "not-a-profile"}})
