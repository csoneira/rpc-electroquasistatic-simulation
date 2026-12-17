"""Roundoff-scale grading duplicates must not create artificial elements."""
import numpy as np
import pytest

from mrpc_sim.stage0_setup.mesh2d import (
    _coalesce_critical_coordinates, build_temporal_2d_x_mesh,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import verify_linear_solution
from test_microphysics_delta_circular_2d import model
from test_planar_eqs_verification import planar_spec


def test_two_fishing_line_grading_windows_have_no_roundoff_cell():
    spec = planar_spec("2D",2,active=True)
    spec.cfg["geometry"].update(spacer_center_offsets_mm_by_gap=[[-1.,1.]],
                                fishing_line_diameter_mm=.8)
    # Independently enumerate the actual feature/window combinations.
    features_mm = [v for c in (2.,4.) for v in (c-.4,c,c+.4)]
    raw = sorted(set(np.asarray([0.,6.] + [
        f+o for f in features_mm for o in (-1.,-.5,0.,.5,1.)
        if 0.<f+o<6.])*1e-3))
    assert np.min(np.diff(raw)) < 1e-17
    x,centers,widths = build_temporal_2d_x_mesh(spec.cfg,"aligned","fishing_line")
    assert x[0]==0. and x[-1]==.006
    # This fixture has macroscopic (>= 0.1 mm) feature separations.
    assert np.min(widths)>1e-6
    np.testing.assert_array_equal(widths,np.diff(x))
    np.testing.assert_array_equal(centers,.5*(x[:-1]+x[1:]))
    assert np.all(np.isin(np.asarray(features_mm)*1e-3,x))
    assert np.count_nonzero(np.isclose(x,.0034,rtol=0.,atol=1e-17))==1


def test_coalescing_preserves_protected_coordinate_and_endpoints():
    feature=.0034
    left=np.nextafter(feature,0.)
    right=np.nextafter(feature,1.)
    end=.006
    result=_coalesce_critical_coordinates(
        [0.,np.nextafter(0.,1.),left,feature,right,np.nextafter(end,0.),end],
        [feature])
    assert result==[0.,feature,end]


def test_coalescing_rejects_distinct_roundoff_close_protected_features():
    a=.0034
    b=np.nextafter(a,1.)
    with pytest.raises(ValueError,match="distinct protected"):
        _coalesce_critical_coordinates([0.,a,b,.006],[a,b])


def test_native_circular_initial_state_certified_without_delta_binding():
    m=model(1,"center")
    assert np.min(np.diff(m.x))>1e-6
    assert np.min(np.diff(m.z))>1e-6
    assert m._experimental_delta_binding is None
    v=m.initial_state()
    np.testing.assert_array_equal(v[m.fixed_idx],m.fixed_V)
    assert np.all(np.isfinite(v))
    relative,backward=verify_linear_solution(
        m.Cff,-m.Cfb@m.fixed_V,v[m.free_idx],context="native circular initialization")
    assert relative<=1.05e-8
    assert np.isfinite(backward)
