"""Shared spatial data and construction reports have dimension-neutral access."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import _active_gap_mask, execute_point
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver
from mrpc_sim.shared.run_contracts import FixedTimeStop
from test_planar_eqs_verification import planar_model, planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_public_spatial_geometry_matches_nodal_operators(dimension):
    model = planar_model(dimension, 2, active=True)
    state = model.initial_split_state()
    geometry = model.deposition_geometry
    assert geometry.n_eqs_nodes == model.N
    assert model.C.shape == model.G.shape == (model.N, model.N)
    assert model.Cff.shape == model.Gff.shape == (len(model.free_idx),) * 2
    assert model.Cfb.shape == model.Gfb.shape == (len(model.free_idx), len(model.fixed_idx))
    solver = SplitEQSSolver(model)
    assert solver.geometry is geometry
    expected = state.difference(geometry.upper_nodes, geometry.lower_nodes) / model.gap
    np.testing.assert_array_equal(solver.fields(state), expected.astype(float))
    fields = model.gap_effective_fields(state.rounded_potential_V())
    np.testing.assert_array_equal(_active_gap_mask(model, fields.shape),
                                  ~geometry.blocked_columns.reshape(fields.shape))
    np.testing.assert_allclose(solver.fields(state).reshape(fields.shape), fields,
                               rtol=2e-10, atol=1e-8)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_construction_diagnostics_are_detached_and_propagated(dimension):
    events = []
    result = execute_point(planar_spec(dimension, 2), FixedTimeStop(0.001),
                           timing_callback=events.append)
    model = result.model
    report = model.construction_diagnostics()
    assert report
    assert all(np.isfinite(value) and value >= 0. for value in report.values())
    event = next(e for e in events if e["event"] == "model_build")
    assert event["details"]["model_constructor_phases_s"] == report
    snapshot = dict(report)
    report.clear()
    assert model.construction_diagnostics() == snapshot
    event["details"]["model_constructor_phases_s"].clear()
    assert model.construction_diagnostics() == snapshot
