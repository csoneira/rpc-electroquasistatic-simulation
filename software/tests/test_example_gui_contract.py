"""Regression gates for the real Example 01 geometry and GUI confirmation."""
from copy import deepcopy
from dataclasses import replace
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from mrpc_analysis.shared import geometry_mesh as gm
from mrpc_sim.proposal.plan import build_proposal_plan

ROOT = Path(__file__).resolve().parents[2]


def test_example_null_feed_3d_context_has_same_axes_as_absent_feed():
    point = build_proposal_plan(ROOT / "configs/specific/proposals",
                                "example_01_rpc_irradiation").region.points[0]
    assert point.cfg["hv_feed"] is None
    setup, cfg = gm._setup(point)
    axes_2d = gm._mesh(point, setup, cfg)
    assert tuple(len(a) if a is not None else None for a in axes_2d) == (29, None, 28)
    context = replace(point, dimension="3D")
    setup, cfg = gm._setup(context)
    axes = gm._mesh(context, setup, cfg)
    absent = deepcopy(context.cfg)
    absent.pop("hv_feed")
    context_absent = replace(context, cfg=absent)
    setup, cfg = gm._setup(context_absent)
    expected = gm._mesh(context_absent, setup, cfg)
    for actual, baseline in zip(axes, expected):
        np.testing.assert_array_equal(actual, baseline)
        assert np.all(np.diff(actual) > 0)


@pytest.mark.parametrize("confirmed", [False, True])
def test_gui_confirmation_authorizes_child_without_second_cli_prompt(monkeypatch, confirmed):
    pytest.importorskip("tkinter")
    spec = importlib.util.spec_from_file_location("rpc_example_gui", ROOT / "software/gui/mrpc_gui.py")
    gui = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gui)
    monkeypatch.setattr(gui.messagebox, "askyesno", lambda *args: confirmed)
    app = SimpleNamespace(
        worker_active=False,
        proposal_label_to_id={"Example": "example_01_rpc_irradiation"},
        sim_proposal_var=SimpleNamespace(get=lambda: "Example"),
        result_id_var=SimpleNamespace(get=lambda: "test-run"),
        step_limit_var=SimpleNamespace(get=lambda: ""),
        simulation_progress=Mock(), simulation_progress_status=Mock(),
        _start_command=Mock(), _simulation_finished=Mock(),
    )
    gui.MRPCGui._simulate_proposal(app)
    if not confirmed:
        app._start_command.assert_not_called()
        return
    app._start_command.assert_called_once()
    title, command, callback = app._start_command.call_args.args
    assert title == "Proposal simulation"
    assert command.count("--yes") == 1
    assert command[command.index("--proposal") + 1] == "example_01_rpc_irradiation"
    assert command[command.index("--run-id") + 1] == "test-run"
    assert "--stop-after-steps" not in command
    assert callback == app._simulation_finished


@pytest.mark.parametrize("resume", [False, True])
@pytest.mark.parametrize("target", ["checkout", "reserved_name", "descendant"])
def test_distributed_example_reference_cannot_be_simulated_into(tmp_path, monkeypatch, resume, target):
    from mrpc_sim.proposal import run as runner

    plan = build_proposal_plan(ROOT / "configs/specific/proposals",
                               "example_01_rpc_irradiation")
    shipped = ROOT / "results/example_01_rpc_irradiation/reference"
    path = {"checkout": shipped, "reserved_name": tmp_path / "reference",
            "descendant": shipped / "accidental-child"}[target]
    # Fail before any filesystem or writer work, even if the protection regresses.
    monkeypatch.setattr(runner, "validate_run_paths", Mock(side_effect=AssertionError("write preflight reached")))
    with pytest.raises(ValueError, match="reference is read-only"):
        runner.execute_proposal_to_store(plan, path, resume=resume)
    runner.validate_run_paths.assert_not_called()
