"""First-hit transport and well-defined degenerate MC sampling."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition import (
    LocalGapColumnGeometry, evaluate_gap_column_deposition,
)
from mrpc_sim.stage1_run.step_1_deposition.deposition_geometry import (
    _narrow_conditioned_samples,
)
from test_deposition_step1 import _spread_cfg, _mc_cfg, _five_column_geometry


@pytest.mark.parametrize("backend", ["gaussian", "mc"])
@pytest.mark.parametrize("source,near,far,side", [(0, 0, 1, "left"), (4, 1, 0, "right")])
def test_two_spacers_intercept_at_first_hit(backend, source, near, far, side):
    geometry = _five_column_geometry(blocked=[False, True, False, True, False])
    if backend == "gaussian":
        cfg = _spread_cfg(electron_sigma_mm=3., ion_sigma_mm=0.)
        block = cfg["deposition"]["gaussian_species_spread"]
    else:
        cfg = _mc_cfg(electron_sigma_mm=3., ion_sigma_mm=0., samples=512)
        block = cfg["deposition"]["lightweight_monte_carlo"]
    fields = np.zeros(geometry.source_shape)
    fields[0, source] = 1e5
    def evaluate(first_hit):
        block["respect_blocked_segments"] = first_hit
        return evaluate_gap_column_deposition(
            E_V_m=fields, E0_V_m=1e5, local_flux_Hz_cm2=np.ones(5),
            geometry=geometry, cfg=cfg,
        ).kernel

    endpoint, first = evaluate(False), evaluate(True)
    def charge(kernel, segment):
        sid = f"rpc_detector_0:gap0:spacer{segment}:{side}_side"
        return kernel.surface_column_charge_C(sid, "electron")[source]
    assert charge(endpoint, far) < 0.
    assert charge(first, far) == 0.
    assert charge(first, near) < charge(endpoint, near)
    # All electrons leaving the source column reach the first spacer.
    electron = first.component_matrix("electron")[:, source].toarray().ravel()
    source_row = 5 + source
    expected_intercept = -2e-12 - electron[source_row] * first.receiver_area_m2[source_row]
    assert charge(first, near) == pytest.approx(expected_intercept, rel=1e-13, abs=1e-24)
    assert np.count_nonzero(electron[:10]) == 1
    np.testing.assert_allclose(first.column_charge_balance_C(), 0., atol=1e-24)


def test_single_receiver_mc_is_local_and_conservative():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1, 2]]), upper_nodes=np.array([[3, 4, 5]]),
        dual_width_x_m=np.array([0., 1e-3, 0.]), depth_m=1.,
        blocked_columns=np.array([[True, False, True]]),
        n_eqs_nodes=6, x_m=np.array([0., 1e-3, 2e-3]),
    )
    result = evaluate_gap_column_deposition(
        E_V_m=np.full((1, 3), 1e5), E0_V_m=1e5,
        local_flux_Hz_cm2=np.ones(3), geometry=geometry, cfg=_mc_cfg(),
    )
    np.testing.assert_allclose(result.current_A, [0., 2e-11, 0., 0., -2e-11, 0.],
                               rtol=1e-14, atol=0.)


@pytest.mark.parametrize("width,sigma,truncate", [(1e-12, 1., 4.), (1., 1., 1e-12)])
def test_narrow_mc_support_finishes_and_is_reproducible(width, sigma, truncate):
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1]]), upper_nodes=np.array([[2, 3]]),
        dual_width_x_m=np.full(2, width/2), depth_m=1.,
        blocked_columns=np.zeros((1, 2), dtype=bool), n_eqs_nodes=4,
        x_m=np.array([0., width]),
    )
    cfg = _mc_cfg(electron_sigma_mm=sigma*1000, ion_sigma_mm=0., samples=2048)
    cfg["deposition"]["lightweight_monte_carlo"]["truncate_sigma"] = truncate
    def evaluate():
        return evaluate_gap_column_deposition(
            E_V_m=np.array([[1e5, 0.]]), E0_V_m=1e5,
            local_flux_Hz_cm2=np.ones(2), geometry=geometry, cfg=cfg,
        ).kernel
    a, b = evaluate(), evaluate()
    np.testing.assert_array_equal(a.K_sigma_C_m2_per_event.toarray(),
                                  b.K_sigma_C_m2_per_event.toarray())
    np.testing.assert_allclose(a.column_charge_balance_C(), 0., atol=1e-24)
    far = -a.component_matrix("electron")[3, 0] * a.receiver_area_m2[3] / 2e-12
    if width == 1e-12:
        # Conditional normal is effectively uniform across this interval.
        assert 0.45 < far < 0.55
    else:
        assert far == 0.


def test_narrow_proposal_matches_truncated_normal_second_moment():
    # For N(0,1) conditioned to [-1,1], E[X^2]=1-2*phi(1)/(2*Phi(1)-1).
    from scipy.special import erf
    samples = _narrow_conditioned_samples(np.random.default_rng(42),
                                         lo=-1., hi=1., sigma_m=1., n=20000)
    expected = 1 - 2*np.exp(-0.5)/np.sqrt(2*np.pi)/erf(1/np.sqrt(2))
    assert np.max(np.abs(samples)) <= 1.
    assert abs(samples.mean()) < 0.02
    assert np.mean(samples**2) == pytest.approx(expected, abs=0.015)
