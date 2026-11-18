from __future__ import annotations

from copy import deepcopy

import pytest

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.proposal.expansion import config_for_point, expand_scan


def _scan(parameters: dict) -> dict:
    fixed = {
        "rate_Hz_cm2": 10000.0,
        "rho_ohm_cm": 2.1e10,
        "layout": "aligned",
        "spacer_shape": "fishing_line",
        "gap_mm": 0.25,
        "glass_thickness_mm": 0.35,
        "voltage_per_gap_V": 2500.0,
        **parameters,
    }
    return {
        "version": 1,
        "scans": {
            "profile": {
                "fixed": fixed,
                "axes": {"irradiation_center_mm": [30.0, 40.0]},
            }
        },
    }


def test_scan_maps_gaussian_irradiation_into_resolved_config():
    catalog = _scan(
        {
            "irradiation_profile": "gaussian",
            "irradiation_normalization": "peak",
            "irradiation_sigma_mm": 4.0,
        }
    )
    _, points = expand_scan(catalog, "profile")
    assert len(points) == 2
    base = load_shared_default_config()
    original = deepcopy(base)
    cfg = config_for_point(base, points[1]["parameters"])
    assert cfg["irradiation"] == {
        "profile": "gaussian",
        "normalization": "peak",
        "parameters": {"center_mm": 40.0, "sigma_mm": 4.0},
    }
    assert base == original


def test_scan_maps_box_bounds():
    catalog = _scan(
        {
            "irradiation_profile": "box",
            "irradiation_normalization": "mean",
            "irradiation_x_min_mm": 20.0,
            "irradiation_x_max_mm": 50.0,
        }
    )
    _, points = expand_scan(catalog, "profile")
    cfg = config_for_point(load_shared_default_config(), points[0]["parameters"])
    assert cfg["irradiation"]["profile"] == "box"
    assert cfg["irradiation"]["parameters"]["x_min_mm"] == 20.0
    assert cfg["irradiation"]["parameters"]["x_max_mm"] == 50.0


def test_scan_rejects_unregistered_profile():
    catalog = _scan({"irradiation_profile": "future-profile"})
    with pytest.raises(ValueError, match="registered profile"):
        expand_scan(catalog, "profile")


def test_scan_rejects_invalid_normalization_and_box_bounds():
    with pytest.raises(ValueError, match="must be mean or peak"):
        expand_scan(_scan({"irradiation_normalization": "integral"}), "profile")
    with pytest.raises(ValueError, match="greater than"):
        expand_scan(
            _scan(
                {
                    "irradiation_profile": "box",
                    "irradiation_x_min_mm": 50.0,
                    "irradiation_x_max_mm": 20.0,
                }
            ),
            "profile",
        )
