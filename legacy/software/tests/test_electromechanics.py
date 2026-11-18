from __future__ import annotations

import numpy as np
import pytest

from mrpc_sim_legacy.electromechanics import (
    gaussian_regularize_profile,
    maxwell_quantities_pa,
    solve_simply_supported_beam,
)
from mrpc_sim.shared.physics import EPS0


def test_uniform_vertical_field_has_expected_maxwell_pressure():
    ex = np.zeros((2, 3))
    ez = np.full((2, 3), 6.0e6)
    scalar, normal, shear = maxwell_quantities_pa(ex, ez, epsilon_r=1.0)
    expected = 0.5 * EPS0 * (6.0e6) ** 2
    assert np.allclose(scalar, expected)
    assert np.allclose(normal, expected)
    assert np.allclose(shear, 0.0)


def test_gaussian_regularization_preserves_selected_force():
    x = np.linspace(0.0, 0.02, 101)
    widths = np.full_like(x, x[1] - x[0])
    values = np.exp(-((x - 0.01) / 0.0002) ** 2)
    values[48:53] = np.nan
    result = gaussian_regularize_profile(
        x, values, widths, sigma_m=0.0005, preserve_between_m=(0.005, 0.015)
    )
    selected = (x >= 0.005) & (x <= 0.015)
    raw = np.sum(np.nan_to_num(values[selected]) * widths[selected])
    smoothed = np.sum(result[selected] * widths[selected])
    assert np.isfinite(result).all()
    assert smoothed == pytest.approx(raw, rel=1e-12, abs=1e-18)


def test_beam_matches_uniform_load_euler_bernoulli_solution():
    length = 0.1
    x = np.linspace(0.0, length, 201)
    q = 3.0
    E = 70e9
    width = 1.0
    thickness = 0.002
    solution = solve_simply_supported_beam(
        x, np.full_like(x, q), E, width, thickness
    )
    inertia = width * thickness**3 / 12.0
    expected_max = 5.0 * q * length**4 / (384.0 * E * inertia)
    assert np.max(solution.deflection_m) == pytest.approx(expected_max, rel=2e-4)
    assert solution.integrated_load_N == pytest.approx(q * length)
    assert np.sum(solution.support_reactions_N) == pytest.approx(q * length)


def test_timoshenko_deflection_exceeds_euler_bernoulli_for_thick_beam():
    x = np.linspace(0.0, 0.01, 101)
    load = np.ones_like(x)
    E = 70e9
    nu = 0.22
    eb = solve_simply_supported_beam(x, load, E, 1.0, 0.002)
    timo = solve_simply_supported_beam(
        x,
        load,
        E,
        1.0,
        0.002,
        shear_modulus_pa=E / (2.0 * (1.0 + nu)),
    )
    assert np.max(timo.deflection_m) > np.max(eb.deflection_m)
