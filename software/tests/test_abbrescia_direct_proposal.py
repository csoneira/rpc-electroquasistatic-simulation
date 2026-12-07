"""Check the approved declarative direct-electrode proposal against RPC-023/025."""
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
from mrpc_sim.shared.run_contracts import FixedTimeStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model

ROOT = Path(__file__).resolve().parents[2] / "configs/specific/proposals"
DIRECT = "abbrescia_alice_direct_electrode"


def _reference_schedule():
    events = []
    for start, key, up in ((10., "hv_scale", True), (100., "flux_scale", True),
                           (1000., "flux_scale", False), (10000., "hv_scale", False)):
        for k in range(1, 101):
            u = k / 100
            s = 3*u*u - 2*u*u*u
            events.append(OperationEvent(start+10*u, **{key: s if up else 1.-s}))
    return OperationSchedule(tuple(events), initial_hv_scale=0., initial_flux_scale=0.)


def test_direct_proposal_matches_validated_model_and_schedule():
    with pytest.warns(RuntimeWarning, match="single-gap table anchor"):
        native = build_proposal_plan(ROOT, "abbrescia_alice",
            abstract_experiment_ids={"reference_geometry"}, dimensions={"2D"})
    with pytest.warns(RuntimeWarning, match="single-gap table anchor"):
        direct = build_proposal_plan(ROOT, DIRECT)
    assert len(direct.region.points) == 2
    assert direct.stop_policy == FixedTimeStop(11000.)
    assert direct.recording_policy == native.recording_policy
    assert direct.numerical_policy == native.numerical_policy
    assert direct.region.metadata["post_analysis"] == {
        "2D": native.region.metadata["post_analysis"]["2D"]}
    assert direct.operation_schedule is not None
    expected_schedule = _reference_schedule()
    for point, old_id in zip(direct.region.points,
                             ("reference_geometry__p0001", "reference_geometry__p0007")):
        original = next(p for p in native.region.points if p.point_id == old_id)
        assert original.cfg["hv_feed"] is not None
        assert original.rho_ohm_cm == 1.5625e10
        assert point.rho_ohm_cm == 6.25e10
        assert point.dimension == original.dimension == "2D"
        assert point.rate_hz_cm2 == original.rate_hz_cm2
        assert (point.layout, point.spacer_shape) == (original.layout, original.spacer_shape)
        expected_cfg = deepcopy(original.cfg)
        expected_cfg["hv_feed"] = None
        # RPC-023/025 passed an explicit schedule, bypassing inherited stopping.
        # The declarative proposal must disable that computational criterion.
        assert expected_cfg["stopping"]["after_hv_off_equilibrium"] is not None
        expected_cfg["stopping"]["after_hv_off_equilibrium"] = None
        native_schedule = native.operation_schedule[old_id]
        assert native_schedule.equilibrium_hv_off is not None
        assert native_schedule.equilibrium_stop_after_hv_off is not None
        # The previous temporary runner supplied the schedule separately.
        # The permanent setup declares that same schedule in its physical config.
        actual_cfg = deepcopy(point.cfg)
        actual_cfg.pop("physical_program")
        expected_cfg.pop("physical_program")
        assert actual_cfg == expected_cfg
        schedule = direct.operation_schedule[point.point_id]
        assert schedule == expected_schedule
        assert schedule.equilibrium_hv_off is None
        assert schedule.equilibrium_stop_after_hv_off is None
        assert point.cfg["physical_program"]["equilibrium_hv_off"] is None
        assert point.cfg["physical_program"]["equilibrium_stop_after_hv_off"] is None
        assert point.cfg["stopping"]["after_hv_off_equilibrium"] is None
        params = dict(direct.fixed_experiment_parameters[point.point_id])
        expected = dict(native.fixed_experiment_parameters[old_id])
        expected["rho_ohm_cm"] = 6.25e10
        assert params == expected
        model = build_model(point)
        assert model.N == 4625
        assert len(model.fixed_idx) == 366
        assert np.any(model.sigma_elem == 1.6e-9)
        np.testing.assert_array_equal(np.unique(model.sigma_elem), [0., 1e-16, 1.6e-9])
