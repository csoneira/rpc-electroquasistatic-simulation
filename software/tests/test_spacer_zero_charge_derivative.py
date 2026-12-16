"""Spacer receiver assembly must not divide by deposited charge."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition import (
    deposition_residual_jacobian, evaluate_gaussian_species_spread_deposition,
)
from mrpc_sim.stage1_run.step_1_deposition.spacer_idep import assemble_spacer_idep_to_eqs
from test_spacer_idep import _toy_geometry, _cfg


@pytest.mark.parametrize("shape", ["disk", "fishing_line"])
@pytest.mark.parametrize("symmetric", [False, True])
def test_spacer_zero_field_derivative(shape, symmetric):
    geometry, x, z = _toy_geometry(spacer_shape=shape)
    cfg = _cfg(tabulated=True)
    cfg["rate_loading"]["tabulated_absolute_field"]["q_pC"] = [0., 2.]
    if symmetric:
        cfg["deposition"]["gaussian_species_spread"]["ion_sigma_mm"] = 3.
    flux = np.array([10., 0., 0., 0., 0.])
    E0, gap = 1e5, 1e-3

    def evaluate(ratio):
        fields = np.zeros(geometry.source_shape)
        fields[0, 0] = E0 * ratio
        raw = evaluate_gaussian_species_spread_deposition(
            E_V_m=fields, E0_V_m=E0, local_flux_Hz_cm2=flux,
            geometry=geometry, cfg=cfg,
        )
        return assemble_spacer_idep_to_eqs(
            raw, local_flux_Hz_cm2=flux, x_m=x, z_m=z, nx=5,
            gap_bounds_z_m=((0., gap),), spacer_shape=shape, depth_m=1.,
        )

    zero = evaluate(0.)
    assert not np.any(zero.current_A)
    assert np.all(zero.kernel.receiver_nodes >= 0)
    J = deposition_residual_jacobian(
        result=zero, geometry=geometry, E0_V_m=E0, gap_m=gap,
        global_to_free=np.arange(geometry.n_eqs_nodes),
    ).toarray()
    h = 1e-5
    positive = -evaluate(h).current_A / (h * E0 * gap)
    negative = evaluate(-h).current_A / (h * E0 * gap)
    scale = np.max(np.abs(positive))
    assert scale > 0.
    if symmetric:
        np.testing.assert_allclose(J[:, 10], positive, rtol=1e-12, atol=1e-14*scale)
        np.testing.assert_allclose(J[:, 10], negative, rtol=1e-12, atol=1e-14*scale)
        np.testing.assert_allclose(J.sum(axis=0), 0., atol=1e-14*scale)
    else:
        assert not np.any(J)
        assert np.linalg.norm(positive - negative) > 0.01 * np.linalg.norm(positive)


@pytest.mark.parametrize("shape", ["disk", "fishing_line"])
def test_spacer_zero_charge_at_nonzero_field_knot_has_right_derivative(shape):
    geometry, x, z = _toy_geometry(spacer_shape=shape)
    cfg = _cfg(tabulated=True)
    cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": [0., 5e4, 1e5], "q_pC": [0., 0., 2.],
    }
    flux = np.array([10., 0., 0., 0., 0.])
    E0, gap = 1e5, 1e-3

    def evaluate(ratio):
        fields = np.zeros(geometry.source_shape)
        fields[0, 0] = E0 * ratio
        raw = evaluate_gaussian_species_spread_deposition(
            E_V_m=fields, E0_V_m=E0, local_flux_Hz_cm2=flux,
            geometry=geometry, cfg=cfg,
        )
        return assemble_spacer_idep_to_eqs(
            raw, local_flux_Hz_cm2=flux, x_m=x, z_m=z, nx=5,
            gap_bounds_z_m=((0., gap),), spacer_shape=shape, depth_m=1.,
        )

    at_knot = evaluate(0.5)
    assert not np.any(at_knot.current_A)
    derivative = at_knot.dcurrent_dratio_A_per_source[:, 0].toarray().ravel()
    h = 2.0**-20
    numeric = (evaluate(0.5+h).current_A - at_knot.current_A) / h
    scale = np.max(np.abs(numeric))
    assert scale > 0.
    np.testing.assert_allclose(derivative, numeric, rtol=1e-10, atol=1e-12*scale)
    assert abs(derivative.sum()) <= 1e-12 * scale
    spacer_nodes = np.unique(at_knot.kernel.receiver_nodes[
        np.array(at_knot.kernel.receiver_kinds) == "spacer_gas_face"])
    assert np.max(np.abs(derivative[spacer_nodes])) > 0.
