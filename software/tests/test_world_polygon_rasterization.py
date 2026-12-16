"""Native convex-polygon WORLD material rasterization, not a box surrogate."""
import numpy as np
import pytest

from mrpc_sim.stage0_setup.world import (
    World2D, WorldBounds2D, WorldDefinitionError, WorldObject2D, WorldRegion2D,
)
from mrpc_sim.stage0_setup.world_mesh import (
    EQSMaterial2D, _region_mask, rasterize_world_materials,
)


def polygon(reverse=False):
    vertices = [(0.,0.),(.004,0.),(.003,.002),(.001,.002)]
    if reverse:
        vertices.reverse()
    return WorldRegion2D(
        region_id="trapezoid", material_id="spacer", role="spacer",
        object_id="rpc", priority=100,
        bounds=WorldBounds2D(.0005,.0035,0.,.002),
        geometry={"type":"convex_polygon","vertices_m":vertices},
    )


@pytest.mark.parametrize("reverse",[False,True])
def test_native_polygon_mask_matches_scalar_clipped_membership(reverse):
    region = polygon(reverse)
    X,Z = np.meshgrid(
        [-.001,0.,.0004,.0005,.00075,.001,.002,.003,.0035,.0036,.004],
        [-.001,0.,.0005,.001,.0015,.002,.003],
    )
    expected = np.array([region.contains_point(x,z)
                         for x,z in zip(X.ravel(),Z.ravel())]).reshape(X.shape)
    actual = _region_mask(region,X,Z)
    np.testing.assert_array_equal(actual,expected)
    assert actual.any() and not actual.all()
    # Inside the original polygon but outside the clipped rectangle.
    assert not actual[1,1]
    # Inside the rectangle but outside the polygon near its upper corner.
    assert not actual[5,3]


def test_native_polygon_assigns_constitutive_properties_and_priority():
    region=polygon()
    bounds=WorldBounds2D(0.,.004,0.,.002)
    gas=WorldRegion2D(region_id="gap",material_id="gas",
        object_id="rpc",role="gas_gap",bounds=bounds,priority=10)
    detector=WorldObject2D(object_id="rpc",kind="rpc_detector",
                           region_ids=("trapezoid","gap"))
    world=World2D(world_id="polygon",bounds=bounds,fill_material_id="gas",
                  regions=(region,gas),objects=(detector,))  # deliberately reversed priority order
    x=np.linspace(0.,.004,17)
    z=np.linspace(0.,.002,9)
    materials={"gas":EQSMaterial2D("gas",1.,0.),
               "spacer":EQSMaterial2D("spacer",4.,2e-10)}
    raster=rasterize_world_materials(world,x,z,materials)
    X,Z=np.meshgrid(.5*(x[:-1]+x[1:]),.5*(z[:-1]+z[1:]))
    expected=np.array([region.contains_point(a,b)
                       for a,b in zip(X.ravel(),Z.ravel())]).reshape(X.shape)
    assert expected.any() and not expected.all()
    np.testing.assert_array_equal(raster.material_id_elem,np.where(expected,"spacer","gas"))
    np.testing.assert_array_equal(raster.region_id_elem,np.where(expected,"trapezoid","gap"))
    np.testing.assert_array_equal(raster.role_elem,np.where(expected,"spacer","gas_gap"))
    np.testing.assert_array_equal(raster.object_id_elem,np.full(X.shape,"rpc"))
    np.testing.assert_array_equal(raster.epsilon_r_elem,np.where(expected,4.,1.))
    np.testing.assert_array_equal(raster.sigma_S_m_elem,np.where(expected,2e-10,0.))


@pytest.mark.parametrize("vertices",[
    [(0.,0.),(1.,1.)],
    [(0.,0.),(1.,0.),(np.nan,1.)],
])
def test_native_polygon_rejects_malformed_vertices(vertices):
    region=WorldRegion2D(region_id="invalid",material_id="spacer",
        bounds=WorldBounds2D(0.,1.,0.,1.),
        geometry={"type":"convex_polygon","vertices_m":vertices})
    X,Z=np.meshgrid([.25,.75],[.25,.75])
    with pytest.raises(WorldDefinitionError,match="finite Nx2"):
        _region_mask(region,X,Z)
