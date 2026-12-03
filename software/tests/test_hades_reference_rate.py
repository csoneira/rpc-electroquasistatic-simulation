import numpy as np
import pytest

from mrpc_analysis.shared.hv_coating_profile import top_hv_coating_profile
from mrpc_analysis.specific.lip_monogap_rpc_2d_paint_resistivity_scan_2m.reference_rate import (
    HADES_RATE_HZ_CM2, reference_rows, write_reference_analysis,
)


def test_coating_profile_includes_gap_and_integrates_nonuniform_thickness():
    cfg = {
        "geometry": {"n_gaps": 1, "glass_thickness_mm": 0.6, "gap_mm": 0.3, "domain_mm": 2.0},
        "world": {"detector_origin_x_mm": 1.0, "detector_origin_z_mm": 0.2},
        "geometry3d": {"electrode_model": {"layer_thickness_mm": 0.1}},
    }
    x = np.array([0., 1., 2., 3., 4.])*1e-3
    z = np.array([0., 1.4, 1.5, 1.7, 1.72, 1.8, 2.])*1e-3
    v = np.broadcast_to(np.array([0., 1000., 1100., 2700., 2740., 2900., 3000.])[:,None],
                        (z.size, x.size))
    xx, profile = top_hv_coating_profile(cfg, x, z, v)
    np.testing.assert_allclose(xx, [1., 2., 3.])
    np.testing.assert_allclose(profile, 2800.)
    with pytest.raises(ValueError, match="interface"):
        top_hv_coating_profile(cfg, x, np.delete(z, 3), np.delete(v, 3, axis=0))


def profile(rate, voltage, x=(0., 1., 2.)):
    return dict(setup_id="resistive_paint_2d_hv_slice",
                surface_resistivity_ohm_square=1e8, rate_Hz_cm2=rate,
                x_mm=np.array(x), voltage_V=np.array(voltage),
                nominal_voltage_V=3000., point_id=f"p{rate}")


def test_hades_reference_brackets_70_and_preserves_contact_drop(tmp_path):
    p = [profile(10., [2990., 2980., 2990.]), profile(100., [2900., 2800., 2900.])]
    rows, points = reference_rows(p)
    assert HADES_RATE_HZ_CM2 == 70.
    row = rows[0]
    assert (row["lower_rate_Hz_cm2"], row["upper_rate_Hz_cm2"]) == (10., 100.)
    assert row["peak_drop_V"] == pytest.approx(140.)
    assert row["spatial_voltage_span_V"] == pytest.approx(70.)
    assert row["peak_drop_percent"] == pytest.approx(140/30)
    assert row["log_rate_peak_drop_V"] != row["peak_drop_V"]
    assert min(point["coating_voltage_V"] for point in points) == pytest.approx(2860.)
    assert write_reference_analysis(p, tmp_path).is_file()
    assert "70 Hz/cm²" in (tmp_path/"reference_rate_report.md").read_text()


def test_reference_exact_and_invalid_brackets():
    p = profile(70., [2990., 2900., 2980.])
    rows, _ = reference_rows([p])
    assert rows[0]["method"] == "direct_saved_state"
    assert rows[0]["peak_drop_V"] == 100.
    with pytest.raises(ValueError, match="no bracket"):
        reference_rows([p], 700.)
    with pytest.raises(ValueError, match="duplicate"):
        reference_rows([p,p])
