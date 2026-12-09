"""Protect the validated finite-mesh Abbrescia direct-electrode plateau.

This is an explicitly different physical model from the native finite-feed
proposal: full-face prescribed electrodes and literature-equivalent bulk
resistivity. It does not certify external routing or switching dynamics.
"""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from mrpc_analysis.shared.derived_point import _evaluate_state
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import FixedTimeStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian_edge_balance
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation


@pytest.mark.parametrize("point_id,planar_gap_V", [
    ("reference_geometry__p0001", 9795.412765),
    ("reference_geometry__p0007", 10051.539509),
])
def test_abbrescia_finite_mesh_seeded_plateau(point_id, planar_gap_V):
    root = Path(__file__).resolve().parents[2]
    with pytest.warns(RuntimeWarning, match="single-gap table anchor"):
        plan = build_proposal_plan(
            root / "configs/specific/proposals", "abbrescia_alice",
            abstract_experiment_ids={"reference_geometry"}, dimensions={"2D"},
        )
    native = next(p for p in plan.region.points if p.point_id == point_id)
    cfg = deepcopy(native.cfg)
    cfg["hv_feed"] = None
    # R*A/d from the paper's effective R=10 Mohm, 0.25 m2 area,
    # 4 mm total resistive thickness. Convert ohm m to ohm cm.
    rho = 1e7 * 0.25 / 0.004 * 100.
    point = replace(native, cfg=cfg, rho_ohm_cm=rho)
    sim = SlowRPCSimulation(point)
    model = sim.model
    assert np.any(model.sigma_elem == 1. / (rho * .01))
    assert len(model.fixed_idx) > 2
    model.apply_operations(hv_scale=1., flux_scale=0.)
    seed = sim.solve_stationary(initial_potential_V=model.initial_state()).V.copy()
    for scale in np.linspace(0., 1., 9)[1:]:
        model.apply_operations(hv_scale=1., flux_scale=float(scale))
        seed = sim.solve_stationary(initial_potential_V=seed).V.copy()
    result = sim.run_transient(
        stop_policy=FixedTimeStop(1000.),
        recording_policy=RecordingPolicy.final_only(snapshot_times_s=(999.,)),
        operation_schedule=OperationSchedule(events=()),
        initial_potential_V=seed, initial_state_source="prepared_stationary_protocol",
    )
    assert result.completed
    assert result.end_time_s == 1000.
    V = result.snapshots[999.]
    np.testing.assert_array_equal(V[model.fixed_idx], model.fixed_V)
    np.testing.assert_allclose(result.V, V, atol=1e-6, rtol=0.)
    state, _ = _evaluate_state(model, V, "2D")
    weights = state["active_source_area_m2"]
    mask = weights > 0.
    fields = np.abs(state["gap_effective_fields_V_m"])
    j = np.abs(state["gap_current_density_A_cm2"])
    mean_gap_V = float(np.average(fields[mask], weights=weights[mask]) * model.gap)
    # Independent archived planar reference with the same charge closure.
    # Allow finite boundary/side-closure effects (locally observed <0.43 V).
    assert mean_gap_V == pytest.approx(planar_gap_V, abs=1., rel=0.)
    expected_j = point.rate_hz_cm2 * 45.091702815832456e-12
    assert np.average(j[mask], weights=weights[mask]) == pytest.approx(expected_j, rel=1e-10)
    I = state["deposition_current_A"]
    positive_deposition = I[I > 0.].sum()
    assert positive_deposition > 0.
    assert abs(I.sum()) <= positive_deposition * 1e-12
    # Independent edge evaluation, not the assembled Newton residual.
    balance = laplacian_edge_balance(model.G, V) - I
    assert np.max(np.abs(balance[model.free_idx])) <= 1e-14
    terminal = balance[model.fixed_idx]
    assert abs(terminal.sum()) <= 1e-12
    assert terminal[model.fixed_V > 0.].sum() == pytest.approx(positive_deposition, rel=1e-6)
    assert terminal[model.fixed_V <= 0.].sum() == pytest.approx(-positive_deposition, rel=1e-6)
