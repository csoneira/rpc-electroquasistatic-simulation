from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

from mrpc_sim.shared.storage_contracts import PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION
from mrpc_sim.proposal import run as proposal_run_module
from mrpc_sim.shared.phase_space import NumericalPolicy
from mrpc_sim.proposal.plan import ProposalPlan
from mrpc_sim.shared.run_contracts import FixedTimeStop, PhaseSpaceRegion
from mrpc_sim.shared.phase_space import WorldRPCSpec


def _point(point_id: str) -> WorldRPCSpec:
    return WorldRPCSpec(
        cfg={},
        point_id=point_id,
        label=point_id,
        rho_ohm_cm=1.0,
        rate_hz_cm2=1.0,
        layout="aligned",
        spacer_shape="disk",
    )


def _plan() -> ProposalPlan:
    p1 = _point("p1")
    p2 = _point("p2")
    return ProposalPlan(
        proposal_id="order-test",
        region=PhaseSpaceRegion("order-test", (p1, p2)),
        fixed_experiment_parameters={"p1": {}, "p2": {}},
        numerical_policy=NumericalPolicy(
            mesh={},
            time_integration={},
            coupling={"mode": "implicit_newton"},
            solver={},
        ),
        stop_policy=FixedTimeStop(1.0),
    )


def _compatible_manifest(plan: ProposalPlan, revision: str) -> dict:
    return {
        "schema_version": PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION,
        "proposal_id": plan.proposal_id,
        "dimension": "2D",
        "abstract_experiments": {},
        "created_utc": "2026-01-01T00:00:00+00:00",
        "implementation_revision": revision,
        "simulation_input_digest": proposal_run_module.simulation_code_digest(),
        "numerical_policy": {
            "mesh": {},
            "time_integration": {},
            "coupling": {"mode": "implicit_newton"},
            "solver": {},
        },
        "stop_policy": {"type": "FixedTimeStop", "end_time_s": 1.0},
        "operation_schedule": None,
        "point_order": ["p1", "p2"],
        "execution": {"status": "running"},
    }


def test_proposal_persists_each_fixed_experiment_before_starting_next(monkeypatch, tmp_path):
    plan = _plan()
    events: list[str] = []

    def fake_execute_point(point, stop_policy, *, recording_policy, progress=None, timing_callback=None):
        events.append(f"run:{point.point_id}")
        return SimpleNamespace(
            spec=point,
            completed=True,
            stop_reason="fixed_time_reached",
            end_time_s=0.0,
            supersteps=0,
        )

    def fake_save_point_result(result, directory):
        events.append(f"save:{result.spec.point_id}")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    monkeypatch.setattr(proposal_run_module, "execute_point", fake_execute_point)
    monkeypatch.setattr(proposal_run_module, "save_point_result", fake_save_point_result)

    proposal_run_module.execute_proposal_to_store(plan, tmp_path)

    assert events == ["run:p1", "save:p1", "run:p2", "save:p2"]


def test_proposal_run_reuse_requires_same_revision_numerics_and_stop_policy(tmp_path):
    plan = _plan()
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(_compatible_manifest(plan, "abc123")),
        encoding="utf-8",
    )

    assert proposal_run_module.proposal_run_matches_plan(
        tmp_path, plan, revision="abc123"
    )
    assert not proposal_run_module.proposal_run_matches_plan(
        tmp_path, plan, revision="different"
    )

    changed_numerics = replace(
        plan,
        numerical_policy=NumericalPolicy(
            mesh={"different": True},
            time_integration={},
            coupling={"mode": "implicit_newton"},
            solver={},
        ),
    )
    assert not proposal_run_module.proposal_run_matches_plan(
        tmp_path, changed_numerics, revision="abc123"
    )

    changed_stop = replace(plan, stop_policy=FixedTimeStop(2.0))
    assert not proposal_run_module.proposal_run_matches_plan(
        tmp_path, changed_stop, revision="abc123"
    )


def test_resume_skips_reusable_point_and_runs_only_missing_point(monkeypatch, tmp_path):
    plan = _plan()
    revision = "abc123"
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(_compatible_manifest(plan, revision)),
        encoding="utf-8",
    )
    p1_dir = tmp_path / "points" / "p1"
    p1_dir.mkdir(parents=True)

    events: list[str] = []

    monkeypatch.setattr(proposal_run_module, "implementation_revision", lambda: revision)
    monkeypatch.setattr(
        proposal_run_module,
        "stored_world_point_is_reusable",
        lambda directory, point, policy: point.point_id == "p1",
    )

    def fake_execute_point(point, stop_policy, *, recording_policy, progress=None, timing_callback=None):
        events.append(f"run:{point.point_id}")
        return SimpleNamespace(
            spec=point,
            completed=True,
            stop_reason="fixed_time_reached",
            end_time_s=0.0,
            supersteps=0,
        )

    def fake_save_point_result(result, directory):
        events.append(f"save:{result.spec.point_id}")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    monkeypatch.setattr(proposal_run_module, "execute_point", fake_execute_point)
    monkeypatch.setattr(proposal_run_module, "save_point_result", fake_save_point_result)

    result = proposal_run_module.execute_proposal_to_store(plan, tmp_path, resume=True)

    assert result.completed
    assert events == ["run:p2", "save:p2"]
    assert result.fixed_experiment_directories == (
        tmp_path / "points" / "p1",
        tmp_path / "points" / "p2",
    )
    manifest = json.loads((tmp_path / "region_manifest.json").read_text(encoding="utf-8"))
    assert manifest["execution"]["status"] == "completed"
    assert manifest["execution"]["completed_point_ids"] == ["p1", "p2"]
