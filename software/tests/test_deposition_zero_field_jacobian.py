"""Signed one-sided derivatives at zero field for supported transport limits."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition import (
    GAUSSIAN_SPECIES_SPREAD_BACKEND,
    LIGHTWEIGHT_MONTE_CARLO_BACKEND,
    deposition_residual_jacobian,
    evaluate_gap_column_deposition,
)
from test_deposition_step1 import _five_column_geometry, _spread_cfg, _mc_cfg


def _case(backend, electron, ion, *, q0=0.):
    if backend == "local":
        cfg = {}
    elif backend == "gaussian":
        cfg = _spread_cfg(electron_sigma_mm=electron, ion_sigma_mm=ion)
        assert cfg["deposition"]["backend"] == GAUSSIAN_SPECIES_SPREAD_BACKEND
    else:
        cfg = _mc_cfg(electron_sigma_mm=electron, ion_sigma_mm=ion)
        assert cfg["deposition"]["backend"] == LIGHTWEIGHT_MONTE_CARLO_BACKEND
    cfg["rate_loading"] = {
        "deposited_charge_model": "tabulated",
        "tabulated": {"E_over_E0": [0., 1.], "q_pC": [q0, q0 + 2.]},
    }
    return cfg


def _operators(cfg, geometry):
    E0, gap = 1e5, 1e-3
    flux = np.array([10., 20., 30., 40., 50.])
    n = geometry.n_eqs_nodes

    def residual(v):
        fields = (v[geometry.upper_nodes] - v[geometry.lower_nodes]) / gap
        return evaluate_gap_column_deposition(
            E_V_m=fields, E0_V_m=E0, local_flux_Hz_cm2=flux,
            geometry=geometry, cfg=cfg,
        )

    zero = residual(np.zeros(n))
    assert not np.any(zero.current_A)
    assert not np.any(zero.field_sign)
    J = deposition_residual_jacobian(
        result=zero, geometry=geometry, E0_V_m=E0, gap_m=gap,
        global_to_free=np.arange(n),
    ).toarray()
    h = 1e-3
    plus = np.column_stack([-residual(v).current_A / h for v in h*np.eye(n)])
    minus = np.column_stack([residual(v).current_A / h for v in -h*np.eye(n)])
    return J, plus, minus


@pytest.mark.parametrize("backend,electron,ion", [
    ("local", 0., 0.),
    ("gaussian", 0., 0.),
    ("mc", 0., 0.),
    ("gaussian", 1.2, 1.2),
])
def test_symmetric_transport_has_common_zero_field_jacobian(backend, electron, ion):
    geometry = _five_column_geometry(blocked=[False, False, True, False, False])
    J, plus, minus = _operators(_case(backend, electron, ion), geometry)
    scale = np.max(np.abs(plus))
    assert scale > 0.
    np.testing.assert_allclose(J, plus, rtol=1e-12, atol=1e-14*scale)
    np.testing.assert_allclose(J, minus, rtol=1e-12, atol=1e-14*scale)
    # Equal transport of both species cancels their spacer contributions;
    # all assembled derivative columns remain neutral in this limit.
    np.testing.assert_allclose(J.sum(axis=0), 0., atol=1e-14*scale)
    np.testing.assert_allclose(J @ np.ones(geometry.n_eqs_nodes), 0.,
                               atol=1e-14*scale)
    assert not np.any(J[:, [2, 7]])  # blocked source, no field sensitivity


@pytest.mark.parametrize("backend,electron,ion", [
    ("gaussian", 1.5, 0.5),
    ("mc", 1.5, 0.5),
])
def test_asymmetric_transport_retains_nonsmooth_zero_linearization(backend, electron, ion):
    J, plus, minus = _operators(_case(backend, electron, ion), _five_column_geometry())
    assert np.max(np.abs(plus)) > 0.
    assert np.linalg.norm(plus - minus) > 0.01 * np.linalg.norm(plus)
    assert not np.any(J)  # explicit convention; neither one-sided derivative


def test_nonzero_zero_field_charge_does_not_invent_common_derivative():
    J, plus, minus = _operators(_case("gaussian", 0., 0., q0=1.), _five_column_geometry())
    # Physical current is discontinuous at zero despite equal transport.
    assert np.max(np.abs(plus)) > 0.
    assert np.max(np.abs(minus)) > 0.
    assert not np.any(J)
