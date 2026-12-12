from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import zipfile

import numpy as np
import pytest

from mrpc_sim.shared.storage_contracts import PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION
from mrpc_analysis.shared.store import load_stored_region
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.shared.phase_space import NumericalPolicy
from mrpc_sim.proposal.plan import ProposalPlan
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.run_contracts import FixedTimeStop, PhaseSpaceRegion

ROOT = Path(__file__).resolve().parents[2]


def _tiny_plan() -> ProposalPlan:
    cfg = deepcopy(load_shared_default_config())
    cfg["geometry"].update(
        {
            "n_gaps": 1,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.7,
            "spacer_width_mm": 0.0,
            "domain_mm": 1.0,
            "aligned_offset_mm": 10.0,
            "stagger_offsets_mm": [10.0],
        }
    )
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    cfg["rate_loading"]["reference_charge"] = {"source": "fixed_pC", "value_pC": 0.0}
    cfg["temporal2d"].setdefault("adaptive_time", {}).update(
        {
            "dt_min_s": 0.001,
            "dt_initial_s": 0.001,
            "dt_max_s": 0.002,
            "growth_factor": 2.0,
            "shrink_factor": 0.5,
            "max_gap_field_change_fraction": 0.05,
            "grow_below_fraction": 0.001,
        }
    )
    point = WorldRPCSpec(
        cfg=cfg,
        point_id="p0001",
        label="tiny/p0001",
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=1.0,
        layout="aligned",
        spacer_shape="disk",
    )
    return ProposalPlan(
        proposal_id="tiny",
        region=PhaseSpaceRegion("tiny", (point,)),
        fixed_experiment_parameters={
            "p0001": {
                "rate_Hz_cm2": 1.0,
                "rho_ohm_cm": 2.1e10,
                "layout": "aligned",
                "spacer_shape": "disk",
                "gap_mm": 0.25,
                "glass_thickness_mm": 0.7,
                "voltage_per_gap_V": 3000.0,
            }
        },
        numerical_policy=NumericalPolicy(
            mesh=cfg["temporal2d"]["mesh"],
            time_integration=cfg["temporal2d"]["adaptive_time"],
            coupling={"mode": "implicit_newton"},
            solver=cfg["temporal2d"]["newton"],
        ),
        stop_policy=FixedTimeStop(0.002),
    )


def test_proposal_persists_final_experiment_then_hands_off_to_analysis(tmp_path):
    run = execute_proposal_to_store(_tiny_plan(), tmp_path)
    assert run.completed
    assert len(run.fixed_experiment_directories) == 1

    point_dir = run.fixed_experiment_directories[0]
    assert (tmp_path / "region_manifest.json").exists()
    assert (point_dir / "manifest.json").exists()
    assert (point_dir / "final_state.npz").exists()
    assert (point_dir / "diagnostics.npz").exists()
    assert not (point_dir / "history.npz").exists()
    assert not (point_dir / "snapshots.npz").exists()

    region_manifest = json.loads(
        (tmp_path / "region_manifest.json").read_text(encoding="utf-8")
    )
    assert region_manifest["stop_policy"]["type"] == "FixedTimeStop"
    assert region_manifest["stop_policy"]["end_time_s"] == 0.002
    assert region_manifest["execution"]["status"] == "completed"
    assert region_manifest["execution"]["completed_point_ids"] == ["p0001"]
    assert region_manifest["execution"]["completed_points"] == 1
    assert region_manifest["execution"]["total_points"] == 1

    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["execution"]["completed"] is True
    assert manifest["execution"]["stop_reason"] == "fixed_time_reached"
    assert manifest["execution"]["step3_status"] == "idle"
    assert manifest["execution"]["initial_state_source"] == "model_default"

    stored_region = load_stored_region(tmp_path)
    assert len(stored_region.points) == 1
    stored = stored_region.points[0]
    assert stored.point_id == "p0001"
    assert stored.completed
    assert stored.history is None
    assert stored.snapshots is None
    assert stored.final_state["potential_V"].ndim == 1
    assert "gap_effective_fields_V_m" not in stored.final_state
    assert "deposition_current_A" not in stored.final_state
    assert not stored.derived_state
    assert not any(key.startswith("final_") for key in stored.diagnostics)

    derive_proposal_run_outputs(tmp_path)
    stored = load_stored_region(tmp_path).points[0]
    assert stored.derived_state["gap_effective_fields_V_m"].shape[0] == 1
    assert (
        stored.derived_state["deposition_current_A"].shape
        == stored.final_state["potential_V"].shape
    )

    element_shape = stored.final_state["region_elem"].shape
    assert "element_E_magnitude_V_m" not in stored.final_state
    assert stored.derived_state["element_E_magnitude_V_m"].shape == element_shape
    assert np.isfinite(stored.derived_state["element_E_magnitude_V_m"]).all()

    expected_final_diagnostics = {
        "final_stationary_residual_inf_A",
        "final_stationary_residual_rel_gap_current",
        "final_net_deposition_current_A",
        "final_bottom_electrode_current_A_per_m_depth",
        "final_top_electrode_current_A_per_m_depth",
        "final_electrode_balance_rel",
        "final_gap_current_spread_rel",
    }
    assert expected_final_diagnostics <= set(stored.diagnostics)
    for name in expected_final_diagnostics:
        assert np.isfinite(stored.diagnostics[name]).all()
    assert abs(float(stored.diagnostics["final_net_deposition_current_A"])) < 1e-18


def test_uncompressed_history_is_configurable_and_npz_compatible(tmp_path):
    plan = _tiny_plan()
    point = plan.region.points[0]
    cfg = deepcopy(point.cfg)
    cfg["storage"] = {"history_compressed": False}
    point = replace(point, cfg=cfg)
    plan = replace(
        plan,
        region=replace(plan.region, points=(point,)),
        recording_policy=RecordingPolicy.full_state_history(),
    )

    run = execute_proposal_to_store(
        plan,
        tmp_path,
        recording_policy=RecordingPolicy.full_state_history(),
    )
    point_dir = run.fixed_experiment_directories[0]
    history_path = point_dir / "history.npz"

    with zipfile.ZipFile(history_path) as archive:
        assert all(
            item.compress_type == zipfile.ZIP_STORED
            for item in archive.infolist()
        )
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["execution"]["history_compressed"] is False
    stored = load_stored_region(tmp_path).points[0]
    assert stored.history is not None
    assert "potential_V" in stored.history


def test_common_summary_uses_selective_temporal_reads_for_three_points(tmp_path, monkeypatch):
    from mrpc_analysis.shared import store
    from mrpc_analysis.shared.region_summary import summarize_stored_region

    base = _tiny_plan()
    points = tuple(replace(base.region.points[0], point_id=f"p{i:04d}", label=f"tiny/p{i:04d}")
                   for i in range(1, 4))
    parameters = {point.point_id: deepcopy(base.fixed_experiment_parameters["p0001"])
                  for point in points}
    plan = replace(base, region=replace(base.region, points=points),
                   fixed_experiment_parameters=parameters,
                   recording_policy=RecordingPolicy.full_state_history())
    execute_proposal_to_store(plan, tmp_path)
    derive_proposal_run_outputs(tmp_path)
    eager = load_stored_region(tmp_path)
    expected = summarize_stored_region(eager)
    assert all(point.history is not None for point in eager.points)

    loaded_names = []
    original = store._load_npz

    def tracked(path, keys=None):
        loaded_names.append(path.name)
        return original(path, keys)

    monkeypatch.setattr(store, "_load_npz", tracked)
    selective = load_stored_region(tmp_path, load_history=False, load_snapshots=False)
    assert summarize_stored_region(selective) == expected
    assert all(point.history is None and point.snapshots is None for point in selective.points)
    assert "history.npz" not in loaded_names
    assert "derived_history.npz" not in loaded_names
    assert "snapshots.npz" not in loaded_names


def test_rerun_with_lighter_recording_removes_stale_optional_outputs(tmp_path):
    plan = _tiny_plan()
    rich = RecordingPolicy.temporal_analysis(snapshot_times_s=(0.001, 0.002))
    first = execute_proposal_to_store(plan, tmp_path, recording_policy=rich)
    point_dir = first.fixed_experiment_directories[0]
    assert (point_dir / "history.npz").exists()
    assert (point_dir / "snapshots.npz").exists()

    second = execute_proposal_to_store(
        plan,
        tmp_path,
        recording_policy=RecordingPolicy.final_only(),
    )
    assert second.completed
    assert not (point_dir / "history.npz").exists()
    assert not (point_dir / "snapshots.npz").exists()


def test_run_analysis_requires_completed_proposal_run_by_default(tmp_path):
    (tmp_path / "region_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION,
                "execution": {
                    "status": "running",
                    "completed_point_ids": [],
                    "completed_points": 0,
                    "total_points": 1,
                },
                "point_order": ["p0001"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="analysis requires a completed proposal run"):
        load_stored_region(tmp_path)

    partial = load_stored_region(tmp_path, require_complete=False)
    assert partial.points == ()
    assert partial.manifest["execution"]["status"] == "running"


@pytest.mark.parametrize("fail_call", [1, 2])
def test_interrupted_replacement_preserves_previous_point_store(tmp_path, monkeypatch, fail_call):
    from mrpc_sim.storage.result_store import save_point_result
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point

    plan = _tiny_plan()
    run = execute_proposal_to_store(plan, tmp_path)
    directory = run.fixed_experiment_directories[0]
    result = execute_point(plan.region.points[0], plan.stop_policy)
    before = {path.name: path.read_bytes() for path in directory.iterdir() if path.is_file()}
    original = np.savez_compressed
    calls = 0

    def interrupted(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == fail_call:
            raise OSError("injected write failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(np, "savez_compressed", interrupted)
    with pytest.raises(OSError, match="injected write failure"):
        save_point_result(result, directory)
    assert {path.name: path.read_bytes() for path in directory.iterdir() if path.is_file()} == before
    assert not list(directory.parent.glob(".p0001.stage-*"))
    assert load_stored_region(tmp_path).points[0].completed


def test_publication_failure_rolls_back_old_point(tmp_path, monkeypatch):
    from mrpc_sim.storage import result_store
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
    plan = _tiny_plan()
    run = execute_proposal_to_store(plan, tmp_path)
    directory = run.fixed_experiment_directories[0]
    before = {path.name: path.read_bytes() for path in directory.iterdir() if path.is_file()}
    result = execute_point(plan.region.points[0], plan.stop_policy)
    original = result_store.os.replace

    def interrupted(source, target):
        if Path(source).name.startswith(".p0001.stage-") and Path(target) == directory:
            raise OSError("injected publication failure")
        return original(source, target)

    monkeypatch.setattr(result_store.os, "replace", interrupted)
    with pytest.raises(OSError, match="publication failure"):
        result_store.save_point_result(result, directory)
    assert {path.name: path.read_bytes() for path in directory.iterdir() if path.is_file()} == before
    assert not list(directory.parent.glob(".p0001.backup-*"))
    assert not list(directory.parent.glob(".p0001.stage-*"))


def test_interrupted_publication_backup_is_recoverable_on_resume(tmp_path):
    from mrpc_sim.storage.result_store import recover_interrupted_point_publication
    plan = _tiny_plan()
    run = execute_proposal_to_store(plan, tmp_path)
    directory = run.fixed_experiment_directories[0]
    marker = (directory / "manifest.json").read_bytes()
    backup = directory.parent / ".p0001.backup-interrupted"
    directory.rename(backup)
    assert recover_interrupted_point_publication(directory) == directory
    assert (directory / "manifest.json").read_bytes() == marker
    directory.rename(backup)
    assert execute_proposal_to_store(plan, tmp_path, resume=True).completed
    assert (directory / "manifest.json").read_bytes() == marker


def test_fresh_point_publication_failure_leaves_no_committed_store(tmp_path, monkeypatch):
    from mrpc_sim.storage import result_store
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
    plan = _tiny_plan()
    result = execute_point(plan.region.points[0], plan.stop_policy)
    directory = tmp_path / "p0001"
    original = result_store.os.replace

    def interrupted(source, target):
        if Path(source).name.startswith(".p0001.stage-") and Path(target) == directory:
            raise OSError("injected fresh publication failure")
        return original(source, target)

    monkeypatch.setattr(result_store.os, "replace", interrupted)
    with pytest.raises(OSError, match="fresh publication failure"):
        result_store.save_point_result(result, directory)
    assert not directory.exists()
    assert not list(tmp_path.glob(".p0001.stage-*"))


def test_corrupt_point_is_not_deleted_before_resume_recomputation(tmp_path, monkeypatch):
    from mrpc_sim.proposal import run as runner
    plan = _tiny_plan()
    run = execute_proposal_to_store(plan, tmp_path)
    point_dir = run.fixed_experiment_directories[0]
    diagnostics = point_dir / "diagnostics.npz"
    with diagnostics.open("ab") as stream:
        stream.write(b"corrupt")
    original_bytes = diagnostics.read_bytes()
    execute = runner.execute_point

    def interrupted(*args, **kwargs):
        assert diagnostics.read_bytes() == original_bytes
        raise OSError("recomputation interrupted")

    monkeypatch.setattr(runner, "execute_point", interrupted)
    with pytest.raises(OSError, match="recomputation interrupted"):
        execute_proposal_to_store(plan, tmp_path, resume=True)
    assert diagnostics.read_bytes() == original_bytes
    monkeypatch.setattr(runner, "execute_point", execute)
    assert execute_proposal_to_store(plan, tmp_path, resume=True).completed
    assert load_stored_region(tmp_path).points[0].completed


def test_analysis_rejects_checksum_mismatch(tmp_path):
    from mrpc_analysis.shared.store import load_stored_point

    run = execute_proposal_to_store(_tiny_plan(), tmp_path)
    directory = run.fixed_experiment_directories[0]
    manifest = json.loads((directory / "manifest.json").read_text())
    assert {"final_state.npz", "diagnostics.npz"} <= manifest["payload_sha256"].keys()
    with (directory / "final_state.npz").open("ab") as stream:
        stream.write(b"unexpected data")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_stored_point(directory)


def test_execution_environment_records_runtime_versions():
    from mrpc_sim.shared.execution_environment import execution_environment

    environment = execution_environment(revision="fixture-revision")
    assert set(environment) == {"python", "numpy", "scipy", "platform", "git_revision"}
    assert all(environment.values())
    assert environment["git_revision"] == "fixture-revision"


def test_split_common_analysis_does_not_publish_rounded_history(tmp_path):
    """Synthetic split-store fixture using a real ordinary point's mesh.

    The ordinary run provides consistent geometry and fixed values. Mark
    its saved final vector as a split pair with zero correction to exercise
    the analysis contract; this fixture is not a split transient validation.
    """
    from mrpc_analysis.shared.derived_point import derive_point_outputs
    from mrpc_sim.shared.payload_integrity import point_payload_checksums, sha256_file

    run = execute_proposal_to_store(
        _tiny_plan(), tmp_path, recording_policy=RecordingPolicy.full_state_history(),
    )
    point = run.fixed_experiment_directories[0]
    with np.load(point / "final_state.npz", allow_pickle=False) as raw:
        arrays = {key: raw[key] for key in raw.files}
    arrays["potential_reference_V"] = arrays["potential_V"].copy()
    arrays["potential_correction_V"] = np.zeros_like(arrays["potential_V"])
    np.savez_compressed(point / "final_state.npz", **arrays)
    marker = point / "manifest.json"
    manifest = json.loads(marker.read_text())
    manifest["payload_sha256"] = point_payload_checksums(point)
    marker.write_text(json.dumps(manifest))
    raw_hash = sha256_file(marker)

    with pytest.warns(RuntimeWarning, match="electrical history diagnostics omitted"):
        out = derive_point_outputs(point)
    meta = json.loads((out / "manifest.json").read_text())
    assert meta["schema_version"] == 7
    assert meta["history_potential_precision"] == "rounded_split_view"
    assert set(meta["omitted_split_history_diagnostics"]) == {
        "gap_effective_fields_V_m", "gap_current_density_A_cm2",
        "stationary_residual_inf_A",
    }
    assert not (out / "derived_history.npz").exists()
    assert meta["deposition"]["charge_closure"]["accepted_state_coverage_source"] == "final_state_only"
    assert meta["deposition"]["charge_closure"]["potential_precision"] == "split_final"
    stored = load_stored_region(tmp_path).points[0]
    assert stored.history is not None
    assert stored.derived_history is None
    assert "stationary_residual_inf_A" not in stored.diagnostics
    assert np.isfinite(stored.diagnostics["final_stationary_residual_inf_A"])
    assert "deposition_current_A" in stored.derived_state
    assert sha256_file(marker) == raw_hash

    # A partial array load must not accidentally trust an old split product.
    meta["schema_version"] = 5
    (out / "manifest.json").write_text(json.dumps(meta))
    from mrpc_analysis.shared.store import load_stored_point
    with pytest.warns(RuntimeWarning, match="stale or unverified"):
        stale = load_stored_point(point, final_state_fields={"potential_V"})
    assert not stale.derived_state
    assert stale.derived_history is None


def test_in_memory_split_history_summary_rejects_rounded_view():
    from types import SimpleNamespace
    from mrpc_analysis.shared.metrics import temporal_history_dataframe

    result = SimpleNamespace(
        potential_history_V=np.array([[2000., 2000.]]),
        potential_reference_V=np.array([2000., 2000.]),
        potential_correction_V=np.array([0., 1e-18]),
    )
    with pytest.raises(ValueError, match="authoritative historical current"):
        temporal_history_dataframe(result)



@pytest.mark.parametrize("override", [None, {}])
def test_declared_recording_policy_is_effective_by_default(tmp_path, override):
    from dataclasses import asdict
    from mrpc_sim.backends.serialization import jsonable

    rich = RecordingPolicy.full_state_history()
    plan = replace(_tiny_plan(), recording_policy=rich)
    run = execute_proposal_to_store(plan, tmp_path, recording_policy=override)
    point_dir = run.fixed_experiment_directories[0]
    region = json.loads((tmp_path / "region_manifest.json").read_text())
    point = json.loads((point_dir / "manifest.json").read_text())
    expected = jsonable(asdict(rich))
    assert region["requested_outputs"] == expected
    assert region["effective_recording_policy_by_point"]["p0001"] == expected
    assert point["execution"]["recording_policy"] == expected
    assert (point_dir / "history.npz").is_file()


def test_explicit_recording_override_is_distinct_and_resume_must_match(tmp_path):
    from dataclasses import asdict
    from mrpc_sim.backends.serialization import jsonable
    from mrpc_sim.proposal.run import proposal_run_matches_plan

    rich = RecordingPolicy.full_state_history()
    light = RecordingPolicy.final_only()
    plan = replace(_tiny_plan(), recording_policy=rich)
    run = execute_proposal_to_store(plan, tmp_path, recording_policy={"p0001": light})
    point_dir = run.fixed_experiment_directories[0]
    region_path = tmp_path / "region_manifest.json"
    original = region_path.read_bytes()
    region = json.loads(original)
    assert region["requested_outputs"] == jsonable(asdict(rich))
    assert region["effective_recording_policy_by_point"]["p0001"] == jsonable(asdict(light))
    assert not (point_dir / "history.npz").exists()
    assert proposal_run_matches_plan(tmp_path, plan, recording_policy=light)
    assert not proposal_run_matches_plan(tmp_path, plan)
    with pytest.raises(RuntimeError, match="cannot resume"):
        execute_proposal_to_store(plan, tmp_path, resume=True)
    assert region_path.read_bytes() == original
    assert execute_proposal_to_store(plan, tmp_path, resume=True, recording_policy=light).completed


@pytest.mark.parametrize("region_seed,point_seed", [(True, False), (False, True)])
def test_seeded_resume_rejected_before_any_mutation(tmp_path, monkeypatch, region_seed, point_seed):
    plan = _tiny_plan()
    run = execute_proposal_to_store(plan, tmp_path)
    region_path = tmp_path / "region_manifest.json"
    point_path = run.fixed_experiment_directories[0] / "manifest.json"
    if region_seed:
        region = json.loads(region_path.read_text())
        region["initial_state_seed_run"] = "/synthetic/original/seed"
        region_path.write_text(json.dumps(region))
    if point_seed:
        point = json.loads(point_path.read_text())
        point["execution"]["initial_state_source"] = "final_state_seed"
        point_path.write_text(json.dumps(point))
    before = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    from mrpc_sim.proposal import run as runner
    monkeypatch.setattr(runner, "execute_point", lambda *a, **k: pytest.fail("seeded resume executed"))
    with pytest.raises(RuntimeError, match="seeded proposal"):
        execute_proposal_to_store(plan, tmp_path, resume=True)
    after = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert after == before


def test_resume_requires_existing_manifest_without_creating_or_deleting_store(tmp_path, monkeypatch):
    from mrpc_sim.proposal import run as runner
    monkeypatch.setattr(runner, "execute_point", lambda *a, **k: pytest.fail("invalid resume executed"))
    missing = tmp_path / "missing"
    with pytest.raises(RuntimeError, match="existing region manifest"):
        execute_proposal_to_store(_tiny_plan(), missing, resume=True)
    assert not missing.exists()
    orphan = tmp_path / "orphan"
    payload = orphan / "points" / "p0001" / "original-payload.txt"
    payload.parent.mkdir(parents=True)
    payload.write_bytes(b"preserve original")
    with pytest.raises(RuntimeError, match="existing region manifest"):
        execute_proposal_to_store(_tiny_plan(), orphan, resume=True)
    assert payload.read_bytes() == b"preserve original"
    assert not (orphan / "region_manifest.json").exists()


def test_resume_refuses_valid_point_from_different_stop(tmp_path):
    import shutil
    plan = _tiny_plan()
    source = execute_proposal_to_store(replace(plan, stop_policy=FixedTimeStop(0.001)), tmp_path / "source")
    target = execute_proposal_to_store(plan, tmp_path / "target")
    point_dir = target.fixed_experiment_directories[0]
    shutil.copytree(source.fixed_experiment_directories[0], point_dir, dirs_exist_ok=True)
    before = {p.relative_to(target.output_directory): p.read_bytes()
              for p in target.output_directory.rglob("*") if p.is_file()}
    with pytest.raises(RuntimeError, match="execution identity"):
        execute_proposal_to_store(plan, target.output_directory, resume=True)
    assert before == {p.relative_to(target.output_directory): p.read_bytes()
                      for p in target.output_directory.rglob("*") if p.is_file()}


def test_numerical_policy_divergence_refused_before_mutation(tmp_path):
    plan = _tiny_plan()
    target = execute_proposal_to_store(plan, tmp_path / "target")
    point = plan.region.points[0]
    cfg = deepcopy(point.cfg)
    cfg["temporal2d"]["adaptive_time"].update(dt_initial_s=0.0005, dt_min_s=0.0005, dt_max_s=0.0005)
    changed_point = replace(point, cfg=cfg)
    changed = replace(plan, region=replace(plan.region, points=(changed_point,)))
    marker = target.output_directory / "region_manifest.json"
    before = marker.read_bytes()
    with pytest.raises(ValueError, match="declared numerical policy"):
        execute_proposal_to_store(changed, target.output_directory, resume=True)
    assert marker.read_bytes() == before
    missing = tmp_path / "missing"
    with pytest.raises(ValueError, match="declared numerical policy"):
        execute_proposal_to_store(changed, missing)
    assert not missing.exists()


def test_wrong_campaign_member_refused_by_all_analysis_paths(tmp_path):
    import shutil
    from mrpc_analysis.shared.store import iter_stored_region_points, load_stored_point
    plan = _tiny_plan()
    source = execute_proposal_to_store(plan, tmp_path / "source")
    point = replace(plan.region.points[0], rate_hz_cm2=2.0)
    coords = deepcopy(plan.fixed_experiment_parameters)
    coords[point.point_id]["rate_Hz_cm2"] = 2.0
    target_plan = replace(plan, region=replace(plan.region, points=(point,)),
                          fixed_experiment_parameters=coords)
    target = execute_proposal_to_store(target_plan, tmp_path / "target")
    point_dir = target.fixed_experiment_directories[0]
    shutil.copytree(source.fixed_experiment_directories[0], point_dir, dirs_exist_ok=True)
    for read in (lambda: load_stored_point(point_dir),
                 lambda: load_stored_region(target.output_directory),
                 lambda: list(iter_stored_region_points(target.output_directory)),
                 lambda: derive_proposal_run_outputs(target.output_directory)):
        with pytest.raises(RuntimeError, match="execution identity"):
            read()
    assert not (target.output_directory / "analysis").exists()


def test_matching_execution_identity_survives_resume(tmp_path):
    plan = _tiny_plan()
    run = execute_proposal_to_store(plan, tmp_path)
    marker = tmp_path / "region_manifest.json"
    before = json.loads(marker.read_text())
    point_marker = run.fixed_experiment_directories[0] / "manifest.json"
    point_bytes = point_marker.read_bytes()
    assert execute_proposal_to_store(plan, tmp_path, resume=True).completed
    after = json.loads(marker.read_text())
    assert after["proposal_execution_id"] == before["proposal_execution_id"]
    assert after["point_execution_identities"] == before["point_execution_identities"]
    assert point_marker.read_bytes() == point_bytes


@pytest.mark.parametrize("failed_id,completed_ids", [("p0001", []), ("p0002", ["p0001"])])
def test_point_digest_drift_fails_before_publication(tmp_path, monkeypatch, failed_id, completed_ids):
    from mrpc_sim.proposal import run as runner
    from mrpc_sim.shared.payload_integrity import verify_point_payloads
    execute = runner.execute_point
    base = _tiny_plan()
    first = base.region.points[0]
    second = replace(first, point_id="p0002", label="tiny/p0002")
    plan = replace(base, region=replace(base.region, points=(first, second)),
                   fixed_experiment_parameters={
                       first.point_id: deepcopy(base.fixed_experiment_parameters[first.point_id]),
                       second.point_id: deepcopy(base.fixed_experiment_parameters[first.point_id]),
                   })

    def incompatible_result(point, *args, **kwargs):
        result = execute(point, *args, **kwargs)
        if point.point_id == failed_id:
            return replace(result, simulation_input_digest="incompatible-digest")
        return result

    monkeypatch.setattr(runner, "execute_point", incompatible_result)
    with pytest.raises(RuntimeError, match="execution identity"):
        execute_proposal_to_store(plan, tmp_path)
    assert not (tmp_path / "points" / failed_id / "manifest.json").exists()
    region = json.loads((tmp_path / "region_manifest.json").read_text(encoding="utf-8"))
    assert region["execution"]["status"] == "failed"
    assert region["execution"]["completed_point_ids"] == completed_ids
    assert region["execution"]["failed_point_id"] == failed_id
    for point_id in completed_ids:
        directory = tmp_path / "points" / point_id
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["simulation_input_digest"] == region["simulation_input_digest"]
        assert manifest["execution"]["completed"]
        verify_point_payloads(directory, manifest)


@pytest.mark.parametrize("point_id", ["", ".", "..", "../../victim", "/absolute", "a/b", "a" + chr(92) + "b", "C:drive"])
def test_invalid_point_ids_refused(point_id):
    point = replace(_tiny_plan().region.points[0], point_id=point_id)
    with pytest.raises(ValueError, match="single path component"):
        PhaseSpaceRegion("tiny", (point,))


@pytest.mark.parametrize("redirect", ["points", "point", "payload", "timing"])
def test_managed_run_paths_refuse_symlinks_before_mutation(tmp_path, redirect):
    root = tmp_path / "run"
    victim = tmp_path / "victim"
    victim.mkdir()
    sentinel = victim / "sentinel"
    sentinel.write_bytes(b"untouched")
    root.mkdir()
    if redirect == "points":
        (root / "points").symlink_to(victim, target_is_directory=True)
    elif redirect == "point":
        (root / "points").mkdir()
        (root / "points" / "p0001").symlink_to(victim, target_is_directory=True)
    elif redirect == "payload":
        point_dir = root / "points" / "p0001"
        point_dir.mkdir(parents=True)
        (point_dir / "final_state.npz").symlink_to(sentinel)
    else:
        (tmp_path / "metadata").mkdir()
        (tmp_path / "metadata" / "execution_timing.csv").symlink_to(sentinel)
    for resume in (False, True):
        with pytest.raises(ValueError, match="symbolic link"):
            execute_proposal_to_store(_tiny_plan(), root, resume=resume)
        assert sentinel.read_bytes() == b"untouched"
        assert not (root / "region_manifest.json").exists()


def test_region_analysis_refuses_unsafe_point_order(tmp_path):
    from mrpc_analysis.shared.store import iter_stored_region_points
    run = execute_proposal_to_store(_tiny_plan(), tmp_path)
    marker = tmp_path / "region_manifest.json"
    manifest = json.loads(marker.read_text())
    manifest["point_order"] = ["../../victim"]
    marker.write_text(json.dumps(manifest))
    for read in (lambda: load_stored_region(run.output_directory),
                 lambda: list(iter_stored_region_points(run.output_directory)),
                 lambda: derive_proposal_run_outputs(run.output_directory)):
        with pytest.raises(ValueError, match="single path component"):
            read()
    assert not (tmp_path / "analysis").exists()


@pytest.mark.parametrize("sibling", [False, True])
def test_proposal_writer_rejects_interleaved_execution(tmp_path, sibling):
    from mrpc_sim.proposal import run as runner
    from mrpc_sim.shared.writer_lock import proposal_writer_lock

    plan = _tiny_plan()
    root = tmp_path / "run"
    other = tmp_path / "other" if sibling else root
    attempted = []

    def competing_writer(fraction, point_id):
        if attempted:
            return
        before = {p.relative_to(tmp_path): p.read_bytes()
                  for p in tmp_path.rglob("*") if p.is_file()}
        for resume in (False, True):
            with pytest.raises(RuntimeError, match="active writer"):
                runner.execute_proposal_to_store(
                    replace(plan, stop_policy=FixedTimeStop(0.001)), other,
                    resume=resume,
                )
        after = {p.relative_to(tmp_path): p.read_bytes()
                 for p in tmp_path.rglob("*") if p.is_file()}
        assert after == before
        attempted.append(True)

    run = runner.execute_proposal_to_store(plan, root, progress=competing_writer)
    assert attempted and run.completed
    assert load_stored_region(root).points[0].completed
    if sibling:
        assert not other.exists()
    # Sequential writers can proceed again when the first run returns.
    with proposal_writer_lock(tmp_path):
        pass
    assert runner.execute_proposal_to_store(plan, root, resume=True).completed


def test_proposal_writer_lock_released_after_execution_error(tmp_path, monkeypatch):
    from mrpc_sim.proposal import run as runner

    def fail(*args, **kwargs):
        raise RuntimeError("injected execution failure")

    with monkeypatch.context() as patch:
        patch.setattr(runner, "execute_point", fail)
        with pytest.raises(RuntimeError, match="injected execution failure"):
            runner.execute_proposal_to_store(_tiny_plan(), tmp_path / "run")
    # Failure must not leave a stale owner preventing later execution.
    assert runner.execute_proposal_to_store(_tiny_plan(), tmp_path / "new").completed


def test_proposal_writer_lock_excludes_other_process(tmp_path):
    import subprocess
    import sys
    from mrpc_sim.shared.writer_lock import proposal_writer_lock

    code = (
        "import sys; from mrpc_sim.shared.writer_lock import proposal_writer_lock; "
        "lock = proposal_writer_lock(sys.argv[1]); lock.__enter__()"
    )
    with proposal_writer_lock(tmp_path):
        result = subprocess.run([sys.executable, "-c", code, str(tmp_path)],
                                capture_output=True, text=True, timeout=15)
    assert result.returncode != 0
    assert "active writer" in result.stderr
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)],
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr


def test_seed_refuses_point_from_different_bound_run(tmp_path):
    import shutil
    from mrpc_sim.storage.result_store import load_final_state_seed, load_final_state_seed_for_point

    plan = _tiny_plan()
    point = plan.region.points[0]
    source = execute_proposal_to_store(replace(plan, stop_policy=FixedTimeStop(0.001)), tmp_path / "source")
    target = execute_proposal_to_store(plan, tmp_path / "target")
    point_dir = target.fixed_experiment_directories[0]
    assert load_final_state_seed_for_point(target.output_directory, point)["provenance"]["method"] == "exact"
    shutil.copytree(source.fixed_experiment_directories[0], point_dir, dirs_exist_ok=True)
    for read in (lambda: load_final_state_seed(point_dir, point),
                 lambda: load_final_state_seed_for_point(target.output_directory, point)):
        with pytest.raises(RuntimeError, match="execution identity"):
            read()


def test_seed_interpolation_ignores_undeclared_point_directory(tmp_path):
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
    from mrpc_sim.storage.result_store import load_final_state_seed_for_point, save_point_result

    base = _tiny_plan()
    points = tuple(replace(base.region.points[0], point_id=f"scan__p{i}", rate_hz_cm2=rate)
                   for i, rate in enumerate((1., 100.)))
    parameters = {point.point_id: {**base.fixed_experiment_parameters["p0001"],
                                   "rate_Hz_cm2": point.rate_hz_cm2}
                  for point in points}
    plan = replace(base, region=replace(base.region, points=points),
                   fixed_experiment_parameters=parameters)
    run = execute_proposal_to_store(plan, tmp_path / "run")
    target = replace(points[0], point_id="scan__p2", rate_hz_cm2=10.)
    orphan = run.output_directory / "points" / target.point_id
    save_point_result(execute_point(target, base.stop_policy), orphan)
    seed = load_final_state_seed_for_point(run.output_directory, target)
    assert seed["provenance"]["method"] == "log_rate_interpolation"
    assert [row["point_id"] for row in seed["provenance"]["source_points"]] == ["scan__p0", "scan__p1"]
    assert [row["weight"] for row in seed["provenance"]["source_points"]] == pytest.approx([0.5, 0.5])
