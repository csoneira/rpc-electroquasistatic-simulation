"""Independent material-edge flux check for split-voltage diagnostics."""
from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_analysis.shared.electrode_currents import (
    backward_euler_reaction,
    direct_boundary_flux_reaction,
)
from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver,
    SplitVoltageState,
)
from test_planar_eqs_verification import planar_model


@pytest.mark.parametrize("increment", [1e-18, -1e-18])
def test_direct_split_boundary_flux_preserves_small_signed_currents(increment):
    # Imposed diagnostic trajectory, not a free-node EQS solution.
    # Unit dimensions; two vertical edges per row, each with area 1/2 m2.
    # The upper row is conductive and has a synthetic linear deposition law.
    # All upper-row reference drops vanish; rounding hides the perturbation.
    fixed = np.array([0, 1, 4, 5])
    nominal = np.array([0., 0., 9000., 9000.])
    lower = np.array([[2, 3]])
    upper = np.array([[4, 5]])
    c = laplacian(6, np.array([0, 1, 2, 3]), np.array([2, 3, 4, 5]),
                  np.full(4, EPS0 / 2))
    sigma = 2.
    alpha = 3.  # synthetic total deposition coefficient [A/(V/m)]
    g = laplacian(6, np.array([2, 3]), np.array([4, 5]),
                  np.full(2, sigma / 2))

    def deposition(fields):
        current = np.zeros(6)
        current[2:4] = alpha * fields[0] / 2
        current[4:6] = -current[2:4]
        return SimpleNamespace(current_A=current)

    model = SimpleNamespace(
        N=6, nx=2, nz=3, fixed_idx=fixed, free_idx=np.array([2, 3]),
        fixed_V=nominal, _nominal_fixed_V=nominal, C=c, G=g,
        dx=np.ones(1), dz=np.ones(2), depth=1., gap=1.,
        epsr_elem=np.ones((2, 1)), sigma_elem=np.array([[0.], [sigma]]),
        lower_interface_rows=[1], upper_interface_rows=[2],
        deposition_geometry=SimpleNamespace(lower_nodes=lower, upper_nodes=upper),
        deposition_from_gap_fields=deposition,
    )
    old = SplitVoltageState.from_reference([0., 0., 9000., 9000., 9000., 9000.])
    correction = np.zeros(6)
    correction[2:4] = increment
    new = SplitVoltageState(old.reference_V, correction)
    assert np.array_equal(old.rounded_potential_V(), new.rounded_potential_V())
    dt = 1e-12
    expected_minus = -EPS0 * increment / dt
    expected_plus = expected_minus - sigma * increment - alpha * increment

    direct = direct_boundary_flux_reaction(model, old, new, dt)
    assembled = backward_euler_reaction(model, old, new, dt)
    for result in (direct, assembled):
        assert result["I_minus_A"] == pytest.approx(expected_minus, rel=1e-14, abs=0.)
        assert result["I_plus_A"] == pytest.approx(expected_plus, rel=1e-14, abs=0.)
    assert assembled["I_plus_cond_A"] == pytest.approx(-sigma * increment, rel=1e-14, abs=0.)
    assert assembled["I_plus_dep_A"] == pytest.approx(alpha * increment, rel=1e-14, abs=0.)
    assert abs(assembled["global_residual_sum_A"]) <= abs(expected_plus) * 1e-14

    for a, b in ((old, new.rounded_potential_V()), (old.rounded_potential_V(), new)):
        with pytest.raises(ValueError, match="same representation"):
            direct_boundary_flux_reaction(model, a, b, dt)


@pytest.mark.parametrize("active", [False, True])
def test_direct_split_boundary_flux_matches_production_planar_model(active):
    model = planar_model("2D", 1, active=active)
    old = SplitVoltageState.from_reference(model.initial_state())
    dt = 1e-3
    new = SplitEQSSolver(model).step(old, dt).state
    direct = direct_boundary_flux_reaction(model, old, new, dt)
    assembled = backward_euler_reaction(model, old, new, dt)
    # Independent material-edge coefficients must reproduce graph reactions.
    # Scale the absolute floor to both terminal currents, not to an arbitrary
    # macroscopic current; this allows roundoff when a reaction approaches zero.
    scale = max(abs(assembled["I_minus_A"]), abs(assembled["I_plus_A"]))
    assert scale > 0.
    for key in ("I_minus_A", "I_plus_A"):
        assert direct[key] == pytest.approx(assembled[key], rel=1e-12, abs=1e-12 * scale)
