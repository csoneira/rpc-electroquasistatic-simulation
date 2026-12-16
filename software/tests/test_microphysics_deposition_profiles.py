"""Stage 03 unit tests, independent of geometry, flux and EQS."""
from math import erf, pi, sqrt

import numpy as np
import pytest
from scipy.integrate import dblquad

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, TabulatedOffsetProfile, SeparableOffsetProfile,
    SignedDepositionProfile, SourceProfileComponent, SourceDepositionProfiles,
    paired_charge_profiles,
)

ALL = (-np.inf, np.inf, -np.inf, np.inf)


def test_delta_is_exact_and_half_open():
    p = SignedDepositionProfile("electron", -3e-12, ZeroSpreadProfile())
    assert p.charge_in_rectangle_C_per_event(ALL) == -3e-12
    assert p.charge_in_rectangle_C_per_event((0, 1, 0, 1)) == -3e-12
    assert p.charge_in_rectangle_C_per_event((-1, 0, 0, 1)) == 0.
    with pytest.raises(DepositionError, match="distribution"):
        p.density_C_m2_per_event([0., 0.])


def test_nonuniform_table_normalization_and_partial_overlap():
    x = np.array([-1., 0., 2.]) * 1e-3
    y = np.array([0., 1., 4.]) * 1e-3
    w = np.array([[1., 2.], [3., 4.]])
    p = TabulatedOffsetProfile(x, y, w)
    area = np.outer(np.diff(y), np.diff(x))
    np.testing.assert_allclose(p.cell_mass, w/10)
    np.testing.assert_allclose(p.cell_density_per_m2 * area, w/10)
    assert p.mass_in_rectangle(ALL) == pytest.approx(1.)
    # Half of the first row's second cell plus a quarter of its first.
    assert p.mass_in_rectangle((-.25e-3, 1e-3, 0, 1e-3)) == pytest.approx(.125)
    points = [[-.5e-3, .5e-3], [1e-3, 2e-3], [2e-3, 0.], [0., -1e-3]]
    np.testing.assert_allclose(p.density_per_m2(points),
                               [1e5, 4e-1/6e-6, 0., 0.])
    # Owned immutable arrays; caller buffers cannot mutate the shape.
    x[:] = 0.
    w[:] = 0.
    assert p.mass_in_rectangle(ALL) == pytest.approx(1.)
    with pytest.raises(ValueError):
        p.cell_mass.setflags(write=True)


@pytest.mark.parametrize("family", ["gaussian", "lorentzian"])
@pytest.mark.parametrize("half_width", [None, (2e-3, 3e-3)])
def test_continuous_profiles_integrate_to_signed_event_charge(family, half_width):
    p = SeparableOffsetProfile(family, (1e-3, 2e-3), half_width)
    s = SignedDepositionProfile("electron", -2.5e-12, p)
    assert s.charge_in_rectangle_C_per_event(ALL) == pytest.approx(-2.5e-12, rel=1e-13, abs=0)
    assert p.mass_in_rectangle((0, np.inf, 0, np.inf)) == pytest.approx(.25)
    # Independent quadrature over a finite physical rectangle, integrating
    # density in scaled coordinates to keep the numerical value O(1).
    val, _ = dblquad(lambda y, x: p.density_per_m2([x*1e-3, y*1e-3])*1e-6,
                     -.7, .9, lambda x: -.6, lambda x: 1.1)
    assert p.mass_in_rectangle((-.7e-3, .9e-3, -.6e-3, 1.1e-3)) == pytest.approx(val, rel=1e-11)
    assert s.density_C_m2_per_event([0., 0.]) < 0
    if half_width is not None:
        assert p.density_per_m2([3e-3, 0.]) == 0.
        assert p.mass_in_rectangle((3e-3, 4e-3, -1, 1)) == 0.


def test_gaussian_and_lorentzian_scale_conventions():
    g = SeparableOffsetProfile("gaussian", (1e-3, 2e-3))
    c = SeparableOffsetProfile("lorentzian", (1e-3, 2e-3))
    assert g.density_per_m2([0., 0.]) == pytest.approx(1/(2*pi*2e-6))
    assert g.mass_in_rectangle((-1e-3, 1e-3, -2e-3, 2e-3)) == pytest.approx(erf(1/sqrt(2))**2)
    assert c.density_per_m2([1e-3, 0.]) == pytest.approx(c.density_per_m2([0., 0.])/2)
    assert c.mass_in_rectangle((-1e-3, 1e-3, -2e-3, 2e-3)) == pytest.approx(.25)


@pytest.mark.parametrize("lateral_shape", [(3,), (2, 3)])
def test_coordinate_indexed_species_and_reusable_shapes(lateral_shape):
    xy = np.arange(np.prod(lateral_shape)*2, dtype=float).reshape(lateral_shape+(2,))*1e-3
    q = np.arange(2*np.prod(lateral_shape), dtype=float).reshape((2,)+lateral_shape)*1e-12
    delta = ZeroSpreadProfile()
    spread = SeparableOffsetProfile("gaussian", (1e-4, 2e-4))
    a = paired_charge_profiles(lateral_xy_m=xy, gap_ids=("g0", "g1"),
                               event_basis="incident_per_gap", charge_C_per_event=q,
                               ion_shape=delta, electron_shape=spread)
    expected = q.copy()
    xy[...] = 0.
    q[...] = 0.
    for index in np.ndindex(expected.shape):
        ion = a.profile_at("positive_ion", *index)
        electron = a.profile_at("electron", *index)
        assert ion.shape is delta and electron.shape is spread
        assert ion.charge_C_per_event == expected[index]
        assert electron.charge_C_per_event == -expected[index]
        assert ion.charge_in_rectangle_C_per_event(ALL) + electron.charge_in_rectangle_C_per_event(ALL) == pytest.approx(0., abs=1e-26)
    assert a.lateral_xy_m.reshape(-1, 2)[-1, 1] > 0
    with pytest.raises(ValueError):
        a.components[0].charge_C_per_event.setflags(write=True)


def test_arbitrary_signed_components_and_source_specific_shapes():
    d = ZeroSpreadProfile()
    g = SeparableOffsetProfile("gaussian", (1e-4, 1e-4))
    c = SourceProfileComponent("custom_role", [[1e-12, -2e-12]], (d, g))
    a = SourceDepositionProfiles([[0., 0.], [1e-3, 0.]], ("gap",),
                                 "incident_primary", (c,))
    assert a.profile_at("custom_role", 0, 0).shape is d
    assert a.profile_at("custom_role", 0, 1).shape is g
    assert a.profile_at("custom_role", 0, 1).charge_in_rectangle_C_per_event(ALL) == pytest.approx(-2e-12, abs=0)
    with pytest.raises(DepositionError):
        a.profile_at("custom_role", 0, -1)
    with pytest.raises(DepositionError):
        a.profile_at("missing", 0, 0)


@pytest.mark.parametrize("x,y,w", [
    ([0, 0], [0, 1], [[1]]),
    ([1, 0], [0, 1], [[1]]),
    ([0, 1], [0, 1], [[0]]),
    ([0, 1], [0, 1], [[-1]]),
    ([0, 1], [0, 1], [[1, 1]]),
    ([0, 1], [0, 1], [[np.nan]]),
    ([0, 1], [0, 1], [[1j]]),
    ([0, 1e-200], [0, 1e-200], [[1]]),
])
def test_bad_tables_rejected(x, y, w):
    with pytest.raises(DepositionError):
        TabulatedOffsetProfile(x, y, w)


@pytest.mark.parametrize("family,scale,half", [
    ("unknown", (1., 1.), None),
    ("gaussian", (0., 1.), None),
    ("gaussian", (1., 1.), (0., 1.)),
    ("lorentzian", (np.inf, 1.), None),
])
def test_bad_analytic_parameters_rejected(family, scale, half):
    with pytest.raises(DepositionError):
        SeparableOffsetProfile(family, scale, half)


@pytest.mark.parametrize("problem", ["shape", "event", "gap", "duplicate", "negative", "shapes"])
def test_invalid_source_association(problem):
    d = ZeroSpreadProfile()
    c = SourceProfileComponent("a", [[1.]], d)
    with pytest.raises(DepositionError):
        if problem == "shape":
            SourceDepositionProfiles([[0., 0.], [1., 0.]], ("g",), "incident_per_gap", (c,))
        elif problem == "event":
            SourceDepositionProfiles([[0., 0.]], ("g",), "conditional", (c,))
        elif problem == "gap":
            SourceDepositionProfiles([[0., 0.]], ("g", "g"), "incident_per_gap", (c,))
        elif problem == "duplicate":
            SourceDepositionProfiles([[0., 0.]], ("g",), "incident_per_gap", (c, c))
        elif problem == "negative":
            paired_charge_profiles(lateral_xy_m=[[0., 0.]], gap_ids=("g",),
                                   event_basis="incident_per_gap", charge_C_per_event=[[-1.]],
                                   ion_shape=d, electron_shape=d)
        else:
            SourceProfileComponent("a", [[1., 2.]], (d,))
