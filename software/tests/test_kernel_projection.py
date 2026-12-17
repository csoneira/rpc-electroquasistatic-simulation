"""Independent arithmetic checks of the output interface overlap primitives."""
import numpy as np
import pytest
from scipy.sparse import coo_matrix, csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_kernel_projection import (
    ConservativeSurfaceOverlap,
    project_kernel_density,
    receiver_current_from_input_rates_A,
)


def _source():
    # Input areas [2,3] mm²; target [1,2,2] mm².
    return ConservativeSurfaceOverlap(
        np.array([[1., 0.], [1., 1.], [0., 2.]]) * 1e-6,
        input_area_m2=np.array([2., 3.]) * 1e-6,
        target_area_m2=np.array([1., 2., 2.]) * 1e-6,
    )


def _receiver():
    # Input [1,4,2] mm²; target [2,4,1] mm².
    return ConservativeSurfaceOverlap(
        np.array([[1., 1., 0.], [0., 3., 1.], [0., 0., 1.]]) * 1e-6,
        input_area_m2=np.array([1., 4., 2.]) * 1e-6,
        target_area_m2=np.array([2., 4., 1.]) * 1e-6,
    )


def test_two_sided_projection_and_flux_correlated_current():
    s, r = _source(), _receiver()
    # Independently calculated K density in pC/mm²/event; all input
    # columns integrate to zero signed charge.
    k = csc_matrix(np.array([[2., -1.], [.25, .75], [-1.5, -1.]]) * 1e-6)
    expected = np.array([[1.125, .5, -.125],
                         [-.1875, .0625, .3125],
                         [-1.5, -1.25, -1.]]) * 1e-6
    out = project_kernel_density(k, receiver=r, source=s)
    np.testing.assert_allclose(out.toarray(), expected, rtol=1e-13, atol=1e-21)
    np.testing.assert_allclose(r.target_area_m2 @ out.toarray(), 0., atol=1e-26)
    np.testing.assert_allclose(
        out @ s.target_area_m2, r.project_density(k @ s.input_area_m2),
        rtol=1e-13, atol=1e-26,
    )
    phi = np.array([2., 4., 1.]) * 1e6
    rates = s.input_event_rates_Hz(phi)
    np.testing.assert_allclose(rates, [6., 6.], rtol=1e-13, atol=0)
    expected_current = np.array([12., 3., -15.]) * 1e-12
    actual = receiver_current_from_input_rates_A(
        k, receiver=r, input_event_rate_Hz=rates,
    )
    np.testing.assert_allclose(actual, expected_current, rtol=1e-13, atol=1e-26)
    projected = r.target_area_m2 * (out @ (s.target_area_m2 * phi))
    np.testing.assert_allclose(projected, expected_current, rtol=1e-13, atol=1e-26)


def test_species_projection_preserves_integrated_charge_independently():
    s, r = _source(), _receiver()
    k = np.array([[2., -1.], [.25, .75], [-1.5, -1.]]) * 1e-6
    for component in (np.maximum(k, 0), np.minimum(k, 0)):
        out = project_kernel_density(component, receiver=r, source=s)
        # Input integrated charge columns are averaged over the target
        # source support, not normalized to neutral.
        original_q = r.input_area_m2 @ component
        expected_q = np.array([original_q[0], original_q.mean(), original_q[1]])
        np.testing.assert_allclose(r.target_area_m2 @ out.toarray(), expected_q,
                                   rtol=1e-13, atol=1e-26)


def test_exact_delta_nonmatching_mesh_and_direct_local_action():
    overlap = _source()
    q = np.array([2., -3.]) * 1e-12
    phi = np.array([2., 5.]) * 1e6
    k = overlap.local_kernel_density(q)
    expected_k = np.array([[1., 0.], [.5, -.5], [0., -1.]]) * 1e-6
    np.testing.assert_allclose(k.toarray(), expected_k, rtol=1e-13, atol=1e-21)
    np.testing.assert_allclose(overlap.target_area_m2 @ k.toarray(), q,
                               rtol=1e-13, atol=1e-26)
    expected = np.array([4., -11., -30.]) * 1e-12
    direct = overlap.local_receiver_current_A(q, phi)
    explicit = overlap.target_area_m2 * (k @ (overlap.input_area_m2 * phi))
    np.testing.assert_allclose(direct, expected, rtol=1e-13, atol=1e-26)
    np.testing.assert_allclose(explicit, expected, rtol=1e-13, atol=1e-26)
    np.testing.assert_array_equal(overlap.local_receiver_current_A(q, [0., 0.]),
                                  np.zeros(3))


def test_identity_projection_and_owned_input_arrays():
    areas = np.array([2., 3.]) * 1e-6
    original = csc_matrix(np.diag(areas))
    o = ConservativeSurfaceOverlap(original, input_area_m2=areas, target_area_m2=areas)
    original.data[:] = 0.
    areas[:] = 0.
    o.target_area_m2[:] = 0.
    o.density_transfer().data[:] = 0.
    k = csc_matrix([[1., -2.], [3., 4.]])
    np.testing.assert_array_equal(
        project_kernel_density(k, receiver=o, source=o).toarray(), k.toarray(),
    )


@pytest.mark.parametrize("overlap,source,target", [
    ([[1., 0.]], [1., 1.], [1.]),  # incomplete input coverage
    ([[1.]], [1.], [2.]),          # incomplete target coverage
    ([[2.]], [1.], [2.]),          # excessive input coverage
    ([[-1.]], [1.], [1.]),
    ([[np.nan]], [1.], [1.]),
    ([[0.]], [0.], [1.]),
    ([[1.]], [1., 1.], [1.]),     # wrong dimensions
    ([[0.]], [1e-25], [1e-25]),   # no absolute tolerance loophole
])
def test_invalid_overlap_rejected(overlap, source, target):
    with pytest.raises(DepositionError):
        ConservativeSurfaceOverlap(overlap, input_area_m2=source, target_area_m2=target)


def test_duplicate_negative_overlap_cannot_cancel():
    overlap = coo_matrix(([2., -1.], ([0, 0], [0, 0])), shape=(1, 1))
    with pytest.raises(DepositionError, match="nonnegative"):
        ConservativeSurfaceOverlap(overlap, input_area_m2=[1.], target_area_m2=[1.])


def test_invalid_kernel_and_flux_rejected():
    o = _source()
    with pytest.raises(DepositionError, match="shape"):
        project_kernel_density([[1.]], receiver=o, source=o)
    with pytest.raises(DepositionError, match="finite"):
        o.local_kernel_density([np.inf, 0.])
    with pytest.raises(DepositionError, match="nonnegative"):
        o.input_event_rates_Hz([1., -1., 0.])
    with pytest.raises(DepositionError, match="nonnegative"):
        o.local_receiver_current_A([1., 1.], [1., -1.])
