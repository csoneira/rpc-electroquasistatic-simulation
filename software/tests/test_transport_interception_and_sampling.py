"""Deterministic first-hit transport at multiple spacer surfaces."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition import evaluate_gap_column_deposition
from test_deposition_step1 import _spread_cfg, _five_column_geometry


@pytest.mark.parametrize("source,near,far,side", [(0, 0, 1, "left"), (4, 1, 0, "right")])
def test_two_spacers_intercept_at_first_hit(source, near, far, side):
    geometry = _five_column_geometry(blocked=[False, True, False, True, False])
    cfg = _spread_cfg(electron_sigma_mm=3., ion_sigma_mm=0.)
    block = cfg["deposition"]["gaussian_species_spread"]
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
