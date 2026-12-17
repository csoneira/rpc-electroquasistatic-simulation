"""Common global-coordinate interface for both numerical dimensions."""
from dataclasses import replace

import numpy as np
import pytest

from mrpc_sim.stage0_setup.world import World2D, WorldBounds2D
from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_domain_geometry import (
    export_domain_geometry,
)
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_state import (
    ElectricalCoordinateGrid, PotentialSnapshot, MicrophysicsState,
)
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_fields import MicrophysicsFields


def fields_2d(section=None, split=False):
    world = World2D("w", WorldBounds2D(0., .002, 0., .001), "gas",
                    metadata={} if section is None else {"cross_section": section})
    geom = export_domain_geometry(RPCWorldSetup(world, {}), dimension="2D",
                                  represented_depth_m=1.)
    g = ElectricalCoordinateGrid(geom.geometry_id, "m2", [0., .001],
                                 u_m=[0., .002], represented_depth_m=1., section_id="s")
    z, u = np.meshgrid(g.z_m, g.u_m, indexing="ij")
    ref = np.full(g.shape, 6000.) if split else 20+1000*u+2000*z
    corr = 2e-14*z/.001 if split else None
    state = MicrophysicsState(3., "trial", "trial", PotentialSnapshot(g, ref, corr),
                              {"HV": 6000.}, [1e6, 3e6])
    return MicrophysicsFields(state, geom)


def fields_3d(split=False):
    g = ElectricalCoordinateGrid("declared-domain", "m3", [0., .001],
                                 x_m=[0., .002], y_m=[0., .003])
    z, y, x = np.meshgrid(g.z_m, g.y_m, g.x_m, indexing="ij")
    ref = np.full(g.shape, 6000.) if split else 20+1000*x+2000*z
    corr = 2e-14*z/.001 if split else None
    flux = np.broadcast_to([1e6, 3e6], g.lateral_shape)
    state = MicrophysicsState(3., "trial", "trial", PotentialSnapshot(g, ref, corr),
                              {"HV": 6000.}, flux)
    return MicrophysicsFields(state)


def test_same_public_calls_and_affine_interpolation_in_2d_and_3d():
    a, b = fields_2d(), fields_3d()
    x = np.array([0., .001, .002])
    for f in (a, b):
        assert f.HV(3.)["HV"] == 6000.
        np.testing.assert_allclose(f.Phi(x, 0., 3.), [1e6, 2e6, 3e6], rtol=1e-14)
        np.testing.assert_allclose(f.V(x, 0., .0005, 3.), [21., 22., 23.], rtol=1e-14)
    np.testing.assert_allclose(b.Phi(x, .002), a.Phi(x, 0.), rtol=1e-14)
    np.testing.assert_allclose(b.V(x, .002, .0005), a.V(x, 0., .0005), rtol=1e-14)


def test_vectorized_genuinely_y_dependent_3d_fields():
    f = fields_3d()
    g = f.state.grid
    z, y, x = np.meshgrid(g.z_m, g.y_m, g.x_m, indexing="ij")
    state = replace(f.state, potential=PotentialSnapshot(g, 20+1000*x+3000*y+2000*z),
                    flux_Hz_m2=np.array([[1., 3.], [4., 6.]])*1e6)
    f = MicrophysicsFields(state)
    xx = np.array([[0.], [.001]])
    yy = np.array([[0., .001, .002]])
    np.testing.assert_allclose(f.Phi(xx, yy), np.array([[1, 2, 3], [2, 3, 4]])*1e6)
    np.testing.assert_allclose(f.V(xx, yy, .0005), [[21, 24, 27], [22, 25, 28]])


@pytest.mark.parametrize("section", [
    {"plane": "xz", "coordinate_mm": 1.},
    {"plane": "yz", "coordinate_mm": 1.},
    {"type": "theta_b", "theta_deg": 37., "b_mm": 1.},
])
def test_section_global_coordinate_access(section):
    f = fields_2d(section)
    x, y, z = f.domain_geometry.frame.position_xyz_m(.001, .0005)
    assert f.Phi(x, y) == pytest.approx(2e6)
    assert f.V(x, y, z) == pytest.approx(22.)
    ux, uy = f.domain_geometry.frame.axis_u_xy
    with pytest.raises(DepositionError, match="section"):
        f.Phi(x-.0001*uy, y+.0001*ux)


@pytest.mark.parametrize("make", [fields_2d, fields_3d])
def test_split_difference_below_absolute_rounding_at_interpolated_points(make):
    f = make(split=True)
    upper = (.001, 0., .00075)
    lower = (.001, 0., .00025)
    assert float(f.V(*upper)) == float(f.V(*lower)) == 6000.
    assert f.delta_V(upper, lower) == pytest.approx(1e-14, rel=1e-13, abs=1e-28)
    assert f.delta_V(lower, upper) == pytest.approx(-1e-14, rel=1e-13, abs=1e-28)
    assert f.delta_V(upper, upper) == 0.


@pytest.mark.parametrize("make", [fields_2d, fields_3d])
def test_no_extrapolation_or_time_inference(make):
    f = make()
    with pytest.raises(DepositionError, match="grid"):
        f.Phi(-.001, 0.)
    with pytest.raises(DepositionError, match="grid"):
        f.V(.001, 0., .002)
    with pytest.raises(DepositionError, match="time"):
        f.V(.001, 0., .0005, 4.)
    with pytest.raises(DepositionError, match="time"):
        f.HV(4.)


def test_geometry_binding_and_native_grid_coverage():
    f = fields_2d()
    with pytest.raises(DepositionError, match="geometry"):
        MicrophysicsFields(f.state)
    with pytest.raises(DepositionError, match="geometry"):
        MicrophysicsFields(f.state, replace(f.domain_geometry, geometry_id="other"))
    with pytest.raises(DepositionError, match="depth"):
        MicrophysicsFields(f.state, replace(f.domain_geometry, represented_depth_m=2.))
    with pytest.raises(DepositionError, match="span"):
        MicrophysicsFields(f.state, replace(f.domain_geometry, bounds_uz_m=(0., .003, 0., .001)))
    with pytest.raises(DepositionError, match="3D DOMAIN"):
        MicrophysicsFields(fields_3d().state, f.domain_geometry)
