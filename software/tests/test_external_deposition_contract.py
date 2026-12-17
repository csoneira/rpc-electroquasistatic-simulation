"""Independent external-kernel arithmetic and geometric support contracts."""
import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition import (
    DepositionError, SurfaceDepositionComponent, SurfaceDepositionKernel,
)


def test_unequal_area_nonlocal_signed_kernel_and_receiver_accounting():
    # Q in pC/event; two sources, three receiving patches. The first two
    # patches share one EQS node, and the third is not yet assembled.
    # Independently calculated rates: 2 and 6 events/s.
    q_pc = np.array([[2., -1.], [1., 3.], [-3., -2.]])
    receiver_area = np.array([1., 4., 2.]) * 1e-6
    source_area = np.array([2., 3.]) * 1e-6
    k = q_pc * 1e-12 / receiver_area[:, None]
    kernel = SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=csc_matrix(k),
        receiver_nodes=np.array([1, 1, -1]),
        receiver_area_m2=receiver_area,
        source_area_m2=source_area,
        n_eqs_nodes=3,
        source_shape=(1, 2),
        backend_id="independent_fixture",
        components=(
            SurfaceDepositionComponent("positive", csc_matrix(np.maximum(k, 0.))),
            SurfaceDepositionComponent("negative", csc_matrix(np.minimum(k, 0.))),
        ),
    )
    flux = np.array([[1e6, 2e6]])
    a = kernel.integrate_flux_accounting_Hz_m2(flux)
    np.testing.assert_allclose(a["receiver_current_A"],
                               np.array([-2., 20., -18.]) * 1e-12,
                               rtol=1e-13, atol=1e-27)
    np.testing.assert_allclose(a["receiver_current_density_A_m2"],
                               np.array([-2., 5., -9.]) * 1e-6,
                               rtol=1e-13, atol=1e-21)
    np.testing.assert_allclose(a["nodal_current_A"],
                               np.array([0., 18., 0.]) * 1e-12,
                               rtol=1e-13, atol=1e-27)
    assert a["assembled_receiver_current_A"] == pytest.approx(18e-12, rel=1e-13, abs=1e-27)
    assert a["unassembled_receiver_current_A"] == pytest.approx(-18e-12, rel=1e-13, abs=1e-27)
    assert a["net_physical_receiver_current_A"] == pytest.approx(0., abs=1e-26)
    np.testing.assert_allclose(kernel.column_charge_balance_C(), [0., 0.],
                               rtol=0., atol=1e-26)
    np.testing.assert_allclose(kernel.assembled_column_charge_C(),
                               np.array([3., 2.]) * 1e-12, rtol=1e-13, atol=1e-27)
    np.testing.assert_allclose(kernel.unassembled_column_charge_C(),
                               np.array([-3., -2.]) * 1e-12, rtol=1e-13, atol=1e-27)
    np.testing.assert_allclose(
        kernel.nodal_current_operator_A_per_source(flux).toarray(),
        np.array([[0., 0.], [6., 12.], [0., 0.]]) * 1e-12,
        rtol=1e-13, atol=1e-27,
    )
    components = kernel.integrate_component_flux_Hz_m2(flux)
    np.testing.assert_allclose(components["positive"][0],
                               np.array([0., 24., 0.]) * 1e-12,
                               rtol=1e-13, atol=1e-27)
    np.testing.assert_allclose(components["negative"][0],
                               np.array([0., -6., 0.]) * 1e-12,
                               rtol=1e-13, atol=1e-27)


@pytest.mark.parametrize("bad_index", [0.5, -0.5, -1.5, np.nan, np.inf, "1", True])
def test_receiver_mapping_rejects_noninteger_indices(bad_index):
    with pytest.raises(DepositionError, match="receiver node indices must be finite integers"):
        SurfaceDepositionKernel(
            csc_matrix([[1e-6]]), np.array([bad_index]), np.array([1e-6]),
            np.array([1e-6]), 2, (1,), "invalid_mapping",
        )


@pytest.mark.parametrize("axis", ["receiver", "source"])
def test_cancelling_components_cannot_populate_zero_area_slots(axis):
    areas_r = np.array([1e-6, 1e-6])
    areas_s = np.array([1e-6, 1e-6])
    component = np.zeros((2, 2))
    if axis == "receiver":
        areas_r[1] = 0.
        component[1, 0] = 1e-6
    else:
        areas_s[1] = 0.
        component[0, 1] = 1e-6
    with pytest.raises(DepositionError, match=f"zero-area {axis}"):
        SurfaceDepositionKernel(
            csc_matrix((2, 2)), np.array([0, 1]), areas_r, areas_s,
            2, (2,), "invalid_component",
            components=(
                SurfaceDepositionComponent("ion", csc_matrix(component)),
                SurfaceDepositionComponent("electron", csc_matrix(-component)),
            ),
        )


def test_exact_integer_float_mapping_and_empty_zero_area_slots_remain_legal():
    k = csc_matrix([[1e-6, 0.], [0., 0.]])
    kernel = SurfaceDepositionKernel(
        k, np.array([1., -1.]), np.array([1e-6, 0.]),
        np.array([1e-6, 0.]), 2, (2,), "valid_mapping",
        components=(SurfaceDepositionComponent("ion", k),),
    )
    np.testing.assert_array_equal(kernel.receiver_nodes, [1, -1])
    np.testing.assert_allclose(kernel.column_charge_balance_C(), [1e-12, 0.],
                               rtol=1e-13, atol=1e-27)
