"""Rate-step convergence with a non-affine charge closure."""

from dataclasses import replace

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from test_planar_eqs_verification import (
    GAP_M, GLASS_M, HV, INITIAL_GAS_V, RHO_OHM_CM, TAU_S, planar_spec,
)


RATE_STEP_S = 0.09137
OBSERVATION_TIMES = tuple(RATE_STEP_S + offset for offset in (0.002, 0.004, 0.008, 0.016, 0.032))
FIELD_KNOTS = [0.0, 4.2e6, 4.8e6, 5.4e6, 6e6]
CHARGE_PC = [0.0, 3.0, 10.0, 23.0, 50.0]


def run_rate_step(dimension, *, atol_V, max_dt):
    spec = replace(planar_spec(dimension, 2, active=True), rate_hz_cm2=10_000.0)
    spec.cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": FIELD_KNOTS, "q_pC": CHARGE_PC,
    }
    spec.cfg[f"temporal{dimension.lower()}"]["adaptive_time"] = {
        "dt_min_s": 1e-6,
        "dt_initial_s": max_dt,
        "dt_max_s": max_dt,
        "potential_atol_V": atol_V,
        "potential_rtol": 0.0,
        "grow_below_fraction": 0.05,
    }
    sim = SlowRPCSimulation(spec)
    result = sim.run_transient(
        end_time_s=OBSERVATION_TIMES[-1],
        operation_schedule=OperationSchedule(
            (OperationEvent(RATE_STEP_S, flux_scale=1.0),), initial_flux_scale=0.0,
        ),
        recording_policy=RecordingPolicy.final_only(snapshot_times_s=OBSERVATION_TIMES),
    )
    assert result.applied_operation_events[0]["time_s"] == RATE_STEP_S
    assert result.completed
    fields, currents = [], []
    for time in OBSERVATION_TIMES:
        voltage = result.snapshots[time]
        fields.append(np.mean(sim.model.gap_effective_fields(voltage)) * GAP_M)
        current = sim.model.deposition_result(voltage).gap_current_density_A_cm2
        currents.append(np.mean(np.abs(current)))
    return np.array([fields, currents])


def scalar_reference():
    """Solve the independent series-stack ODE for the gas voltage."""
    resistance_area = 2 * GLASS_M * RHO_OHM_CM / 100

    def current_A_cm2(voltage):
        return 1e4 * np.interp(voltage / GAP_M, FIELD_KNOTS, CHARGE_PC) * 1e-12

    before_step = HV + (INITIAL_GAS_V - HV) * np.exp(-RATE_STEP_S / TAU_S)
    times = np.asarray(OBSERVATION_TIMES) - RATE_STEP_S
    reference = solve_ivp(
        lambda _, v: (HV - v - resistance_area * 1e4 * current_A_cm2(v)) / TAU_S,
        (0.0, times[-1]), [before_step], t_eval=times, rtol=1e-11, atol=1e-8,
    )
    assert reference.success
    return np.array([reference.y[0], current_A_cm2(reference.y[0])])


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_nonlinear_rate_step_converges_as_tolerance_tightens(dimension):
    reference = scalar_reference()
    loose = run_rate_step(dimension, atol_V=2.0, max_dt=0.004)
    tight = run_rate_step(dimension, atol_V=0.02, max_dt=0.004)
    assert np.min(reference[0]) < 0.9 * HV < np.max(reference[0])
    loose_error = np.max(np.abs(loose - reference), axis=1)
    tight_error = np.max(np.abs(tight - reference), axis=1)
    assert np.all(tight_error < 0.5 * loose_error)
