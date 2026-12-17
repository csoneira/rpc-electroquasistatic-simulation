"""Physical correspondence is stronger than equal areas or matrix shape."""
from dataclasses import replace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    PlanarSurfaceChart, RectangularPatch, PlanarPatchLayout,
    PhysicalPlanarKernel, planar_surface_overlap, project_physical_planar_kernel,
)


def chart(sid, z=0., geometry="domain-A"):
    return PlanarSurfaceChart(geometry, sid, (0., 0., z),
                              (1., 0., 0.), (0., 1., 0.))


def patch(pid, surface, lo, hi, vlo=0., vhi=1.):
    return RectangularPatch(pid, surface, (lo*1e-3, hi*1e-3, vlo*1e-3, vhi*1e-3))


def layout(role, *patches, geometry="domain-A"):
    return PlanarPatchLayout(geometry, role, patches)


def test_same_area_disjoint_physical_patches_rejected():
    c = chart("source")
    with pytest.raises(DepositionError, match="cover"):
        planar_surface_overlap(layout("source", patch("a", c, 0, 1)),
                               layout("source", patch("b", c, 1, 2)))


def test_distinct_surfaces_do_not_mix_even_if_coordinates_match():
    a, b = chart("lower"), chart("upper", .001)
    old = layout("receiver", patch("a", a, 0, 1), patch("b", b, 0, 1))
    new = layout("receiver", patch("c", b, 0, 1), patch("d", a, 0, 1))
    np.testing.assert_array_equal(planar_surface_overlap(old, new).density_transfer().toarray(),
                                  [[0., 1.], [1., 0.]])


@pytest.mark.parametrize("change", ["surface", "origin", "geometry", "role"])
def test_mismatched_identity_or_frame_rejected(change):
    c = chart("source")
    old = layout("source", patch("a", c, 0, 1))
    if change == "surface":
        new = layout("source", patch("a", chart("different"), 0, 1))
    elif change == "origin":
        new = layout("source", patch("a", chart("source", .001), 0, 1))
    elif change == "geometry":
        new = layout("source", patch("a", chart("source", geometry="domain-B"), 0, 1),
                     geometry="domain-B")
    else:
        new = layout("receiver", patch("a", c, 0, 1))
    with pytest.raises(DepositionError):
        planar_surface_overlap(old, new)


def test_invalid_chart_and_overlapping_patches_rejected():
    c = chart("source")
    with pytest.raises(DepositionError, match="orthonormal"):
        replace(c, axis_v=(1., 1., 0.))
    with pytest.raises(DepositionError, match="positive area"):
        patch("a", c, 1, 1)
    with pytest.raises(DepositionError, match="overlapping"):
        layout("source", patch("a", c, 0, 2), patch("b", c, 1, 3))
    with pytest.raises(DepositionError, match="unique"):
        layout("source", patch("a", c, 0, 1), patch("a", c, 1, 2))
    with pytest.raises(DepositionError, match="inconsistent"):
        layout("source", patch("a", c, 0, 1), patch("b", chart("source", .001), 1, 2))


def test_nonmonotone_target_upper_bounds_and_order():
    c = chart("source")
    # Disjoint rectangles can have nonmonotone right edges when sorted
    # by left edge. They can also be ordered arbitrarily in K.
    old = layout("source", patch("a", c, 0, 1, 0, 2),
                 patch("b", c, 1, 2, 0, 2), patch("c", c, 2, 3, 0, 2))
    new = layout("source", patch("d", c, 1, 2, 1, 2),
                 patch("e", c, 0, 3, 0, 1), patch("f", c, 0, 1, 1, 2),
                 patch("g", c, 2, 3, 1, 2))
    expected = [[0., 1., 0.], [1/3, 1/3, 1/3], [1., 0., 0.], [0., 0., 1.]]
    np.testing.assert_allclose(planar_surface_overlap(old, new).density_transfer().toarray(),
                               expected, rtol=1e-13, atol=0.)


def _kernel_fixture():
    s, l, u = chart("source"), chart("lower"), chart("upper", .001)
    source = layout("source", patch("s1", s, 0, 2), patch("s2", s, 2, 3))
    receiver = layout("receiver", patch("l1", l, 0, 3), patch("u1", u, 0, 3))
    target_s = layout("source", patch("t1", s, 0, 1), patch("t2", s, 1, 3))
    target_r = layout("receiver", patch("u2", u, 0, 1), patch("l2", l, 0, 3),
                      patch("u3", u, 1, 3))
    ions = np.array([[2., 4.], [0., 0.]])*1e-6
    electrons = np.array([[0., 0.], [-2., -4.]])*1e-6
    k = PhysicalPlanarKernel(
        ions + electrons, source=source, receiver=receiver,
        event_basis="incident_per_gap", provenance="independent fixture",
        validity="fixed declared response", state_id="trial-7",
        components={"ion": ions, "electron": electrons},
    )
    return k, target_s, target_r


def test_independent_physical_kernel_projection_with_components():
    k, s, r = _kernel_fixture()
    projected = project_physical_planar_kernel(k, source=s, receiver=r)
    expected = np.array([[-2., -3.], [2., 3.], [-2., -3.]])*1e-6
    np.testing.assert_allclose(projected.K_sigma_C_m2_per_event.toarray(), expected,
                               rtol=1e-13, atol=1e-21)
    np.testing.assert_allclose(projected.column_charge_C("ion"), [6e-12, 9e-12],
                               rtol=1e-13, atol=1e-26)
    np.testing.assert_allclose(projected.column_charge_C("electron"), [-6e-12, -9e-12],
                               rtol=1e-13, atol=1e-26)
    np.testing.assert_allclose(projected.column_charge_C(), [0., 0.], atol=1e-26)
    assert projected.source == s and projected.receiver == r
    assert projected.state_id == "trial-7"
    assert projected.event_basis == k.event_basis
    assert projected.provenance == k.provenance and projected.validity == k.validity


def test_owned_matrices_and_signed_cancellation():
    k, _, _ = _kernel_fixture()
    ion = csc_matrix([[1., 2.], [3., 4.]])
    electron = -ion
    zero = PhysicalPlanarKernel(
        np.zeros((2, 2)), source=k.source, receiver=k.receiver,
        event_basis="incident_primary", provenance="fixture", validity="fixed",
        components={"ion": ion, "electron": electron},
    )
    ion.data[:] = 0.
    zero.component_matrix("ion").data[:] = 0.
    assert zero.K_sigma_C_m2_per_event.nnz == 0
    np.testing.assert_array_equal(zero.component_matrix("ion").toarray(),
                                  [[1., 2.], [3., 4.]])


@pytest.mark.parametrize("change", ["conditional", "shape", "geometry", "component",
                                    "validity", "complex", "state"])
def test_invalid_physical_kernel_rejected(change):
    k, _, _ = _kernel_fixture()
    matrix = k.K_sigma_C_m2_per_event
    args = dict(source=k.source, receiver=k.receiver,
                event_basis=k.event_basis, provenance=k.provenance, validity=k.validity)
    if change == "conditional":
        args["event_basis"] = "conditional_avalanche"
    elif change == "shape":
        matrix = [[1.]]
    elif change == "geometry":
        args["receiver"] = layout("receiver",
            patch("x", chart("receiver", geometry="domain-B"), 0, 1),
            geometry="domain-B")
    elif change == "component":
        args["components"] = {"ion": [[1e-30, 0.], [0., 0.]]}
    elif change == "validity":
        args["validity"] = ""
    elif change == "complex":
        matrix = matrix.astype(complex)
    else:
        args["state_id"] = ""
    with pytest.raises(DepositionError):
        PhysicalPlanarKernel(matrix, **args)
