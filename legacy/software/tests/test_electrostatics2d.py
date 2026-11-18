import numpy as np

from mrpc_sim_legacy.reference_models.electrostatics2d import solve_local_gap_2d


def test_uniform_gap_recovers_parallel_plate_field():
    r = solve_local_gap_2d(
        shape="disk_edge",
        gap_mm=0.25,
        voltage_V=3000.0,
        epsilon_r_gas=1.0,
        epsilon_r_spacer=1.0,
        x_halfwidth_mm=0.25,
        dx_mm=0.02,
        dz_mm=0.01,
    )
    assert np.max(np.abs(r.Ex_V_m[2:-2, 2:-2])) < 1e-5 * r.nominal_E_V_m
    assert np.allclose(
        np.abs(r.Ez_V_m[2:-2, 2:-2]),
        r.nominal_E_V_m,
        rtol=2e-5,
    )


def test_vertical_disk_edge_does_not_distort_uniform_parallel_field():
    # With ideal equipotential glass faces, a vertical dielectric boundary is
    # parallel to the nominal field; V(z) is an exact solution even if eps jumps.
    r = solve_local_gap_2d(
        shape="disk_edge",
        gap_mm=0.25,
        voltage_V=3000.0,
        epsilon_r_gas=1.0,
        epsilon_r_spacer=3.2,
        x_halfwidth_mm=0.25,
        dx_mm=0.01,
        dz_mm=0.005,
    )
    gas = (~r.spacer_mask)[2:-2, 2:-2]
    values = r.E_V_m[2:-2, 2:-2][gas]
    assert np.allclose(values, r.nominal_E_V_m, rtol=5e-5)


def test_fishing_line_produces_genuine_2d_field_bending():
    r = solve_local_gap_2d(
        shape="fishing_line",
        gap_mm=0.25,
        voltage_V=3000.0,
        epsilon_r_gas=1.0,
        epsilon_r_spacer=3.2,
        fishing_line_diameter_mm=0.25,
        x_halfwidth_mm=0.35,
        dx_mm=0.01,
        dz_mm=0.005,
    )
    gas = ~r.spacer_mask
    assert np.max(np.abs(r.Ex_V_m[gas])) > 0.01 * r.nominal_E_V_m
    assert np.max(r.E_V_m[gas]) > 1.01 * r.nominal_E_V_m
