"""Independent checks for input interface state, coordinates and split precision."""
from dataclasses import replace

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_state import (
    ElectricalCoordinateGrid, PotentialSnapshot, MicrophysicsState,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState


def section():
    return ElectricalCoordinateGrid(
        "domain-A", "mesh-2D", [0., .001], u_m=[-.002, 0., .003],
        represented_depth_m=1., section_id="oblique-section",
    )


def volume():
    return ElectricalCoordinateGrid(
        "domain-A", "mesh-3D", [0., .001], x_m=[0., .001, .003],
        y_m=[0., .004],
    )


def state():
    grid = section()
    return MicrophysicsState(
        2., "trial-7", "trial", PotentialSnapshot(grid, np.zeros(grid.shape)),
        {"HV": -6000., "ground": 0.}, [1e6, 0., 2e6],
    )


def test_native_2d_section_coordinates_and_state():
    s = state()
    assert s.grid.dimension == "2D"
    assert s.grid.axis_order == ("z", "u")
    assert s.grid.shape == (2, 3) and s.grid.lateral_shape == (3,)
    assert s.grid.x_m is None and s.grid.y_m is None
    assert s.geometry_id == "domain-A" and s.mesh_id == "mesh-2D"
    assert s.state_kind == "trial" and s.time_s == 2.
    assert s.HV_V["HV"] == -6000.
    np.testing.assert_array_equal(s.flux_Hz_m2, [1e6, 0., 2e6])


def test_native_3d_order_and_c_order_differences():
    g = volume()
    p = PotentialSnapshot(g, np.arange(12.).reshape(g.shape))
    s = MicrophysicsState(0., "accepted-0", "accepted", p,
                          {"HV": 5000.}, np.ones(g.lateral_shape)*1e6)
    assert g.axis_order == ("z", "y", "x") and g.shape == (2, 2, 3)
    np.testing.assert_array_equal(p.difference_V([6, 11], [0, 3]), [6., 8.])
    assert s.flux_Hz_m2.shape == (2, 3)


def test_split_tiny_drop_matches_authoritative_split_state():
    g = section()
    ref = np.full(g.shape, 6000.)
    corr = np.zeros(g.shape)
    corr[1, 0] = 2e-14
    corr[1, 2] = -3e-14
    native = SplitVoltageState(ref.ravel(), corr.ravel())
    p = PotentialSnapshot(g, native.reference_V.reshape(g.shape),
                          native.correction_V.reshape(g.shape))
    assert p.is_split
    np.testing.assert_array_equal(p.rounded_potential_V(), ref)
    upper, lower = [3, 5], [0, 2]
    np.testing.assert_array_equal(p.difference_V(upper, lower),
                                  native.difference(upper, lower))
    np.testing.assert_array_equal(p.difference_V(upper, lower),
                                  np.array([2e-14, -3e-14], dtype=np.longdouble))


def test_snapshot_does_not_alias_inputs_or_allow_write_flag():
    axis = np.array([0., .001])
    g = ElectricalCoordinateGrid("d", "m", axis, u_m=axis,
                                 represented_depth_m=1., section_id="xz")
    ref = np.ones(g.shape)
    corr = np.zeros(g.shape)
    phi = np.ones(g.lateral_shape)
    hv = {"HV": 1.}
    s = MicrophysicsState(0., "a", "accepted", PotentialSnapshot(g, ref, corr), hv, phi)
    axis[:] = 0.
    ref[:] = 3.
    corr[:] = 4.
    phi[:] = 5.
    hv["HV"] = 6.
    np.testing.assert_array_equal(g.z_m, [0., .001])
    np.testing.assert_array_equal(s.potential.rounded_potential_V(), np.ones(g.shape))
    np.testing.assert_array_equal(s.flux_Hz_m2, np.ones(2))
    assert s.HV_V["HV"] == 1.
    for a in (g.z_m, s.potential.reference_V, s.potential.correction_V, s.flux_Hz_m2):
        with pytest.raises(ValueError):
            a.setflags(write=True)
    with pytest.raises(TypeError):
        s.HV_V["HV"] = 3.


@pytest.mark.parametrize("change", [
    {"z_m": [0., 0.]}, {"u_m": [0., np.inf]}, {"represented_depth_m": 0.},
    {"section_id": None}, {"x_m": [0., 1.]}, {"geometry_id": ""},
])
def test_bad_section_grid_rejected(change):
    with pytest.raises(DepositionError):
        replace(section(), **change)


@pytest.mark.parametrize("change", [
    {"y_m": None}, {"represented_depth_m": 1.}, {"section_id": "xz"},
])
def test_bad_volume_grid_rejected(change):
    with pytest.raises(DepositionError):
        replace(volume(), **change)


@pytest.mark.parametrize("upper,lower", [
    ([-1], [0]), ([6], [0]), ([1.5], [0]), ([True], [0]), ([1], [0, 1]),
])
def test_invalid_indices_rejected(upper, lower):
    with pytest.raises(DepositionError):
        state().potential.difference_V(upper, lower)


@pytest.mark.parametrize("change", [
    {"reference_V": np.zeros((3, 2))},
    {"correction_V": np.zeros((2, 2))},
    {"reference_V": np.full((2, 3), np.nan)},
])
def test_bad_potential_rejected(change):
    with pytest.raises(DepositionError):
        replace(state().potential, **change)


@pytest.mark.parametrize("change", [
    {"time_s": -1.}, {"time_s": np.nan}, {"state_id": ""},
    {"state_kind": "previous"}, {"HV_V": {"": 0.}}, {"HV_V": {"HV": np.inf}},
    {"flux_Hz_m2": [-1., 0., 1.]}, {"flux_Hz_m2": np.ones((1, 3))},
])
def test_invalid_state_rejected(change):
    with pytest.raises(DepositionError):
        replace(state(), **change)
