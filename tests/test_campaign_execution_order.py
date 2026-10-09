from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

from mrpc_sim import campaign as campaign_module
from mrpc_sim.phase_space import NumericalPolicy
from mrpc_sim.scan_region import ScanRegionPlan
from mrpc_sim.simulation import FixedTimeStop, PhaseSpaceRegion, WorldRPCSpec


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


def _plan() -> ScanRegionPlan:
    p1 = _point("p1")
    p2 = _point("p2")
    return ScanRegionPlan(
        scan_id="order-test",
        region=PhaseSpaceRegion("order-test", (p1, p2)),
        physical_coordinates_by_point={"p1": {}, "p2": {}},
        numerical_policy=NumericalPolicy(
            mesh={},
            time_integration={},
            coupling={"mode": "implicit_newton"},
            solver={},
        ),
        base_config_path=Path("configs/default.json"),
        stop_policy=FixedTimeStop(1.0),
    )


def test_campaign_persists_each_point_before_starting_next(monkeypatch, tmp_path):
    plan = _plan()
    events: list[str] = []

    def fake_execute_point(point, stop_policy, *, recording_policy, progress=None):
        events.append(f"run:{point.point_id}")
        return SimpleNamespace(
            spec=point,
            completed=True,
            stop_reason="fixed_time_reached",
        )

    def fake_save_point_result(result, directory):
        events.append(f"save:{result.spec.point_id}")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    monkeypatch.setattr(campaign_module, "execute_point", fake_execute_point)
    monkeypatch.setattr(campaign_module, "save_point_result", fake_save_point_result)

    campaign_module.execute_scan_plan_to_store(plan, tmp_path)

    assert events == ["run:p1", "save:p1", "run:p2", "save:p2"]


def test_campaign_store_reuse_requires_same_revision_numerics_and_stop_policy(tmp_path):
    plan = _plan()
    manifest = {
        "schema_version": 1,
        "scan_id": plan.scan_id,
        "region_id": plan.region.region_id,
        "implementation_revision": "abc123",
        "numerical_policy": {
            "mesh": {},
            "time_integration": {},
            "coupling": {"mode": "implicit_newton"},
            "solver": {},
        },
        "stop_policy": {"type": "FixedTimeStop", "end_time_s": 1.0},
        "point_order": ["p1", "p2"],
        "execution": {"status": "running"},
    }
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )

    assert campaign_module.campaign_store_matches_plan(
        tmp_path, plan, revision="abc123"
    )
    assert not campaign_module.campaign_store_matches_plan(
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
    assert not campaign_module.campaign_store_matches_plan(
        tmp_path, changed_numerics, revision="abc123"
    )

    changed_stop = replace(plan, stop_policy=FixedTimeStop(2.0))
    assert not campaign_module.campaign_store_matches_plan(
        tmp_path, changed_stop, revision="abc123"
    )
