"""Regression for the real Abbrescia proposal's initial HV operation."""
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    certify_ordinary_capacitive_jump, certify_capacitive_jump,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian


@pytest.mark.parametrize("point_id", ["reference_geometry__p0001","reference_geometry__p0007"])
def test_real_abbrescia_hv_startup(point_id):
    root = Path(__file__).resolve().parents[2]
    with pytest.warns(RuntimeWarning, match="single-gap table anchor"):
        plan = build_proposal_plan(root/"configs/specific/proposals", "abbrescia_alice",
            abstract_experiment_ids={"reference_geometry"}, dimensions={"2D"})
    point = next(p for p in plan.region.points if p.point_id == point_id)
    model = simulation.build_model(point)
    expected = model.initial_state()
    model.apply_operations(hv_scale=0.,flux_scale=0.)
    old = model.initial_state()
    report = model.apply_operations_report(hv_scale=1.,flux_scale=0.,potential_V=old)
    updated = report.state
    np.testing.assert_array_equal(updated, expected)
    np.testing.assert_array_equal(updated[model.fixed_idx], model.fixed_V)
    assert np.all(np.isfinite(model.gap_effective_fields(updated)))
    assert report.diagnostics["hv_jump_roundoff_allowance_inf_C"] > 0.
    # This operation must work without changing the configured timestep,
    # physical model or charge closure. Do not claim the later transient
    # meets the existing minimum-timestep accuracy requirement.


def test_ordinary_charge_check_retains_corruption_detection_and_strict_status():
    c = laplacian(3,np.array([0,1]),np.array([1,2]),np.array([1e-9,1e-27]))
    model = SimpleNamespace(N=3,C=c,free_idx=np.array([1]))
    report = certify_ordinary_capacitive_jump(model,[9000.,9000.,0.])
    assert report["hv_jump_strict_charge_certified"] is False
    with pytest.raises(RuntimeError,match="free-node charge conservation"):
        certify_capacitive_jump(model,[9000.,9000.,0.])
    with pytest.raises(RuntimeError,match="free-node charge conservation"):
        certify_ordinary_capacitive_jump(model,[9000.,8999.,0.])
