from __future__ import annotations

"""Execution of the fixed experiments defined by a proposal.

Proposal runs are simulation infrastructure, not scientific analysis. Each
fixed experiment runs to its stop criterion, is persisted immediately, and can
then be released before the next one starts.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from time import perf_counter
from typing import Mapping
from uuid import uuid4

from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.storage.result_store import (
    load_wall_clock_resume_state,
    recover_interrupted_point_publication,
    _publication_backups,
    load_final_state_seed_for_point,
    save_point_result,
    stored_world_point_is_reusable,
)
from mrpc_sim.proposal.plan import ProposalPlan, numerical_policy_from_config
from mrpc_sim.shared.execution_identity import point_execution_identity, verify_region_point_identity
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.execution_environment import execution_environment, git_revision
from mrpc_sim.shared.atomic_json import atomic_write_json
from mrpc_sim.shared.store_paths import safe_component, validate_run_paths
from mrpc_sim.shared.writer_lock import proposal_writer_lock
from mrpc_sim.shared.storage_contracts import PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
from mrpc_sim.stage1_run.step_2_eqs_evolution.numerical_policy import resolve_transient_newton_policy
from mrpc_sim.stage1_run.step_2_eqs_evolution.ordinary_linear_policy import resolve_ordinary_linear_policy
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_policy import resolve_capacitance_policy
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest


@dataclass(frozen=True)
class ProposalRunResult:
    proposal_id: str
    output_directory: Path
    fixed_experiment_directories: tuple[Path, ...]
    completed: bool



def implementation_revision() -> str:
    """Return the current Git revision when running from a repository checkout."""

    return git_revision()


def _stop_policy_manifest(plan: ProposalPlan) -> dict[str, object]:
    return {
        "type": type(plan.stop_policy).__name__,
        **jsonable(asdict(plan.stop_policy)),
    }


def _effective_recording_policies(plan: ProposalPlan, override=None) -> dict[str, RecordingPolicy]:
    """Resolve explicit overrides; unspecified points inherit the plan request."""
    if isinstance(override, Mapping):
        unknown = set(override) - {point.point_id for point in plan.region.points}
        if unknown:
            raise ValueError(f"unknown recording-policy point IDs: {sorted(unknown)}")
    elif override is not None and not isinstance(override, RecordingPolicy):
        raise TypeError("recording_policy must be a RecordingPolicy or point mapping")
    policies = {
        point.point_id: (
            override.get(point.point_id, plan.recording_policy)
            if isinstance(override, Mapping)
            else plan.recording_policy if override is None else override
        )
        for point in plan.region.points
    }
    if any(not isinstance(policy, RecordingPolicy) for policy in policies.values()):
        raise TypeError("every effective recording policy must be a RecordingPolicy")
    return policies


def _recording_manifest(policies: Mapping[str, RecordingPolicy]) -> dict:
    return {point_id: jsonable(asdict(policy)) for point_id, policy in policies.items()}


def _validate_declared_numerical_policy(plan: ProposalPlan) -> None:
    declared = plan.numerical_policy
    ids = {point.point_id for point in plan.region.points}
    if isinstance(declared, Mapping) and set(declared) != ids:
        raise ValueError("numerical-policy mapping must cover exactly the planned points")
    for point in plan.region.points:
        policy = declared[point.point_id] if isinstance(declared, Mapping) else declared
        actual = numerical_policy_from_config(point.cfg, dimension=point.dimension)
        if policy != actual:
            raise ValueError(f"declared numerical policy differs from point configuration: {point.point_id}")


def _point_contracts(plan, policies, execution_id, code_digest):
    return {
        point.point_id: point_execution_identity(
            execution_id, _stop_policy_manifest(plan), code_digest,
            backend_for_dimension(point.dimension).point_manifest(point),
            jsonable(asdict(policies[point.point_id])),
            operation.as_dict() if (operation := _point_operation(plan, point.point_id)) is not None else None,
        )
        for point in plan.region.points
    }


def proposal_run_matches_plan(
    output_directory: str | Path,
    plan: ProposalPlan,
    *,
    revision: str | None = None,
    code_digest: str | None = None,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None = None,
) -> bool:
    """Return whether an existing proposal run matches execution-level policy.

    This deliberately does not inspect individual point outputs; point-level
    physical identity and recording requirements are validated separately before
    any resume/skip decision. Reuse is conservative: unknown revisions or any
    change to numerical/stop policy invalidate the proposal run.
    """

    path = Path(output_directory) / "region_manifest.json"
    if not path.exists():
        return False
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError):
        return False

    current_revision = implementation_revision() if revision is None else str(revision)
    if current_revision == "unknown":
        return False
    if manifest.get("schema_version") != PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION:
        return False
    if manifest.get("proposal_id") != plan.proposal_id:
        return False
    expected_dimension = str(
        (plan.region.metadata or {}).get("dimension", "2D")
    ).upper()
    if manifest.get("dimension") != expected_dimension:
        return False
    if manifest.get("implementation_revision") != current_revision:
        return False
    current_code_digest = simulation_code_digest() if code_digest is None else str(code_digest)
    if manifest.get("simulation_input_digest") != current_code_digest:
        return False
    expected_experiments = jsonable(
        (plan.region.metadata or {}).get("abstract_experiments", {})
    )
    if manifest.get("abstract_experiments") != expected_experiments:
        return False
    if manifest.get("numerical_policy") != _numerical_policy_manifest(plan):
        return False
    if manifest.get("stop_policy") != _stop_policy_manifest(plan):
        return False
    expected_operations = _operation_manifest(plan)
    if manifest.get("operation_schedule") != expected_operations:
        return False
    stored_outputs = manifest.get("requested_outputs")
    if stored_outputs is not None and stored_outputs != jsonable(
        asdict(plan.recording_policy)
    ):
        return False
    effective = _recording_manifest(_effective_recording_policies(plan, recording_policy))
    stored_effective = manifest.get("effective_recording_policy_by_point")
    if stored_effective is None:
        # Older manifests have only the declared policy; never infer an override.
        if effective != _recording_manifest(_effective_recording_policies(plan)):
            return False
    elif stored_effective != effective:
        return False
    if manifest.get("point_order") != [point.point_id for point in plan.region.points]:
        return False
    # New runs have an exact execution binding. Older regions remain readable
    # for historical analysis, but cannot establish safe current resume.
    execution_id = manifest.get("proposal_execution_id")
    if not isinstance(execution_id, str) or not execution_id:
        return False
    try:
        _validate_declared_numerical_policy(plan)
        expected = _point_contracts(
            plan, _effective_recording_policies(plan, recording_policy),
            execution_id, current_code_digest,
        )
    except (TypeError, ValueError, KeyError):
        return False
    if manifest.get("point_execution_identities") != expected:
        return False
    if manifest.get("fixed_experiment_parameters") != jsonable(plan.fixed_experiment_parameters):
        return False
    if manifest.get("fixed_experiments") != jsonable((plan.region.metadata or {}).get("fixed_experiments", {})):
        return False
    return True


def _write_region_manifest(root: Path, manifest: Mapping[str, object]) -> None:
    """Atomically replace the proposal-run manifest."""

    atomic_write_json(root / "region_manifest.json", manifest)


def _operation_manifest(plan: ProposalPlan):
    operations = plan.operation_schedule
    if operations is None:
        return None
    if isinstance(operations, Mapping):
        return {key: value.as_dict() for key, value in operations.items()}
    return operations.as_dict()


def _numerical_policy_manifest(plan: ProposalPlan):
    policy = plan.numerical_policy
    if isinstance(policy, Mapping):
        return {
            point_id: jsonable(asdict(point_policy))
            for point_id, point_policy in policy.items()
        }
    return jsonable(asdict(policy))


def _point_operation(plan: ProposalPlan, point_id: str):
    operations = plan.operation_schedule
    if isinstance(operations, Mapping):
        return operations.get(point_id)
    return operations


def _region_manifest(
    plan: ProposalPlan,
    *,
    revision: str,
    code_digest: str,
    created_utc: str | None = None,
    resumed: bool = False,
    initial_state_seed_run: str | None = None,
    effective_recording_policies: Mapping[str, RecordingPolicy] | None = None,
    proposal_execution_id: str | None = None,
) -> dict[str, object]:
    execution_id = proposal_execution_id or uuid4().hex
    policies = (_effective_recording_policies(plan) if effective_recording_policies is None
                else effective_recording_policies)
    now = datetime.now(timezone.utc).isoformat()
    manifest: dict[str, object] = {
        "schema_version": PROPOSAL_RUN_MANIFEST_SCHEMA_VERSION,
        "proposal_execution_id": execution_id,
        "point_execution_identities": _point_contracts(plan, policies, execution_id, code_digest),
        "proposal_id": plan.proposal_id,
        "dimension": str((plan.region.metadata or {}).get("dimension", "2D")).upper(),
        "post_analysis": jsonable(
            (plan.region.metadata or {}).get("post_analysis")
        ),
        "physical_model_scope_warnings": jsonable(
            (plan.region.metadata or {}).get("physical_model_scope_warnings", ())
        ),
        "created_utc": created_utc or now,
        "implementation_revision": revision,
        "execution_environment": execution_environment(revision=revision),
        "simulation_input_digest": code_digest,
        "abstract_experiments": jsonable(
            (plan.region.metadata or {}).get("abstract_experiments", {})
        ),
        "fixed_experiments": jsonable(
            (plan.region.metadata or {}).get("fixed_experiments", {})
        ),
        "fixed_experiment_parameters": {
            point_id: jsonable(coords)
            for point_id, coords in plan.fixed_experiment_parameters.items()
        },
        "numerical_policy": _numerical_policy_manifest(plan),
        "stop_policy": _stop_policy_manifest(plan),
        "operation_schedule": _operation_manifest(plan),
        # The proposal declaration and effective per-point policies are distinct.
        "requested_outputs": jsonable(asdict(plan.recording_policy)),
        "effective_recording_policy_by_point": _recording_manifest(
            _effective_recording_policies(plan)
            if effective_recording_policies is None else effective_recording_policies
        ),
        "point_order": [point.point_id for point in plan.region.points],
        "execution": {
            "status": "running",
            "completed_point_ids": [],
            "completed_points": 0,
            "total_points": len(plan.region.points),
        },
    }
    manifest["effective_transient_newton"] = {}
    manifest["effective_ordinary_linear"] = {}
    manifest["effective_capacitance"] = {}
    for point in plan.region.points:
        temporal_key = f"temporal{str(point.dimension).lower()}"
        representation, controls = resolve_transient_newton_policy(point.cfg, temporal_key)
        manifest["effective_transient_newton"][point.point_id] = {
            "potential_representation": representation,
            **controls,
        }
        manifest["effective_capacitance"][point.point_id] = (
            resolve_capacitance_policy(point.cfg, point.dimension)
        )
        if representation == "absolute":
            manifest["effective_ordinary_linear"][point.point_id] = (
                resolve_ordinary_linear_policy(point.cfg, point.dimension)
            )
    if resumed:
        manifest["resumed_utc"] = now
    if initial_state_seed_run is not None:
        manifest["initial_state_seed_run"] = initial_state_seed_run
    return manifest


def execute_proposal_to_store(
    plan: ProposalPlan,
    output_directory: str | Path,
    *,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None = None,
    progress=None,
    fail_on_incomplete: bool = True,
    resume: bool = False,
    initial_state_from: str | Path | None = None,
) -> ProposalRunResult:
    """Run all planned fixed experiments sequentially and persist each immediately.

    ``progress`` receives ``(completed_fraction, point_id)``. No analysis is run
    here. If a point reaches a safety horizon without satisfying its stop policy,
    its raw result is still written before an optional failure is raised.

    ``resume=True`` is conservative and opt-in. Existing point outputs are reused
    only when the proposal revision/numerical/stop policy is compatible and the
    point store itself is complete, physically identical and contains exactly the
    requested recording payload. Otherwise that point is recomputed. Resume
    requires an existing compatible manifest and is unsupported for seeded runs.
    Recording defaults to the plan; explicit per-point overrides are persisted
    separately from the declared request and must match on resume.
    """

    safe_component(plan.proposal_id, "proposal ID")
    root = Path(output_directory).expanduser().resolve()
    # The shipped teaching result is an analysis input, not a writable run.
    # Protect the reserved run ID and the checkout path even when another
    # proposal is passed with an explicit output directory.
    reference = (Path(__file__).resolve().parents[4] / "results"
                 / "example_01_rpc_irradiation" / "reference").resolve()
    if (root == reference or reference in root.parents or
            (plan.proposal_id == "example_01_rpc_irradiation" and root.name == "reference")):
        raise ValueError("the distributed Example 01 reference is read-only; choose a new run ID")
    validate_run_paths(root, (point.point_id for point in plan.region.points))
    _validate_declared_numerical_policy(plan)
    _effective_recording_policies(plan, recording_policy)
    if resume and not root.parent.is_dir():
        raise RuntimeError("cannot resume proposal run: existing region manifest is required")
    root.parent.mkdir(parents=True, exist_ok=True)
    with proposal_writer_lock(root.parent):
        return _execute_proposal_to_store_locked(
            plan, root, recording_policy=recording_policy, progress=progress,
            fail_on_incomplete=fail_on_incomplete, resume=resume,
            initial_state_from=initial_state_from,
        )


def _execute_proposal_to_store_locked(
    plan: ProposalPlan,
    root: Path,
    *,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None,
    progress,
    fail_on_incomplete: bool,
    resume: bool,
    initial_state_from: str | Path | None,
) -> ProposalRunResult:
    # Validate again under ownership before reading or changing the store.
    validate_run_paths(root, (point.point_id for point in plan.region.points))
    _validate_declared_numerical_policy(plan)
    policies = _effective_recording_policies(plan, recording_policy)
    seed_root = (
        Path(initial_state_from).expanduser().resolve()
        if initial_state_from
        else None
    )
    seed_states = {}
    if seed_root is not None:
        if resume:
            raise ValueError("--resume cannot be combined with a final-state initial seed")
        source_manifest_path = seed_root / "region_manifest.json"
        if not source_manifest_path.is_file():
            raise FileNotFoundError(f"no proposal run manifest in seed run {seed_root}")
        source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
        if source_manifest.get("execution", {}).get("status") != "completed":
            raise ValueError(f"final-state seed run is not complete: {seed_root}")
        if any(
            str(point.dimension).upper() != "2D"
            for point in plan.region.points
        ):
            raise ValueError("final-state seeding currently supports 2D proposal points only")
        for point in plan.region.points:
            seed_states[point.point_id] = load_final_state_seed_for_point(
                seed_root, point, operation_schedule=_point_operation(plan, point.point_id)
            )

    if seed_root is not None and root == seed_root:
        raise ValueError("output directory must differ from the final-state seed run")
    existing_manifest_path = root / "region_manifest.json"
    revision = implementation_revision()
    code_digest = simulation_code_digest()

    existing_manifest = None
    if resume:
        if not existing_manifest_path.is_file():
            raise RuntimeError("cannot resume proposal run: existing region manifest is required")
        if not proposal_run_matches_plan(
            root, plan, revision=revision, code_digest=code_digest,
            recording_policy=recording_policy,
        ):
            raise RuntimeError(
                "cannot resume proposal run: existing store does not match current "
                "revision, numerical policy, stop policy, output request, or point plan"
            )
        existing_manifest = json.loads(existing_manifest_path.read_text(encoding="utf-8"))
        if existing_manifest.get("initial_state_seed_run") is not None:
            raise RuntimeError("cannot resume a final-state seeded proposal run")
        # A previous buggy resume may have lost the region seed marker.
        # Inspect surviving point provenance before replacing any payload.
        for point in plan.region.points:
            point_dir = root / "points" / point.point_id
            backups = _publication_backups(point_dir)
            if backups and not point_dir.exists():
                recover_interrupted_point_publication(point_dir)
            elif backups:
                raise RuntimeError("unresolved point publication backup; inspect before resume")
            point_manifest_path = root / "points" / point.point_id / "manifest.json"
            if point_manifest_path.is_file():
                try:
                    point_manifest = json.loads(point_manifest_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue  # ordinary damaged-point recovery remains supported
                if isinstance(point_manifest, dict):
                    execution = point_manifest.get("execution")
                    if isinstance(execution, dict) and execution.get("initial_state_source") == "final_state_seed":
                        raise RuntimeError("cannot resume a final-state seeded proposal point")
                    # An intact manifest from another run is not an ordinary
                    # missing point. Refuse before modifying either store.
                    verify_region_point_identity(existing_manifest, point_manifest, point.point_id)

    root.mkdir(parents=True, exist_ok=True)
    region_manifest = _region_manifest(
        plan,
        revision=revision,
        code_digest=code_digest,
        created_utc=(
            str(existing_manifest.get("created_utc"))
            if existing_manifest is not None and existing_manifest.get("created_utc")
            else None
        ),
        resumed=existing_manifest is not None,
        initial_state_seed_run=str(seed_root) if seed_root is not None else None,
        effective_recording_policies=policies,
        proposal_execution_id=(existing_manifest.get("proposal_execution_id")
                               if existing_manifest is not None else None),
    )
    _write_region_manifest(root, region_manifest)

    fixed_experiment_directories: list[Path] = []
    completed_point_ids: list[str] = []
    all_completed = True
    total = len(plan.region.points)
    timing_log_path = root.parent / "metadata" / "execution_timing.csv"

    for index, point in enumerate(plan.region.points):
        policy = policies[point.point_id]

        point_dir = root / "points" / point.point_id
        if (
            resume
            and existing_manifest is not None
            and (
                stored_world_point_is_reusable(
                    point_dir,
                    point,
                    policy,
                )
                if _point_operation(plan, point.point_id) is None
                else stored_world_point_is_reusable(
                    point_dir,
                    point,
                    policy,
                    operation_schedule=_point_operation(plan, point.point_id),
                )
            )
        ):
            fixed_experiment_directories.append(point_dir)
            completed_point_ids.append(point.point_id)
            region_manifest["execution"] = {
                "status": "running",
                "completed_point_ids": list(completed_point_ids),
                "completed_points": len(completed_point_ids),
                "total_points": total,
            }
            _write_region_manifest(root, region_manifest)
            if progress is not None:
                progress((index + 1) / total, point.point_id)
            continue

        def point_progress(fraction, *, base=index, pid=point.point_id):
            if progress is not None:
                progress((base + fraction) / total, pid)

        resume_state = None
        if resume and point_dir.exists():
            resume_state = load_wall_clock_resume_state(
                point_dir,
                point,
                policy,
                operation_schedule=_point_operation(plan, point.point_id),
            )
            # Keep the old committed point until a replacement is fully staged.

        timing_context = {
            "proposal_id": plan.proposal_id,
            "run_id": root.name,
            "point_id": point.point_id,
            "dimension": str(point.dimension).upper(),
            "code_revision": revision,
            "code_digest": code_digest,
        }
        point_started = perf_counter()
        with ExecutionTimingLog(timing_log_path, timing_context) as timing_log:
            execution_options = {
                "recording_policy": policy,
                "progress": point_progress,
                "timing_callback": timing_log.write,
            }
            if point.point_id in seed_states:
                seed = seed_states[point.point_id]
                execution_options.update(
                    {
                        "initial_potential_V": seed.get("split_state", seed["potential_V"]),
                        "initial_mesh_nodes": {
                            "x_nodes_m": seed["x_nodes_m"],
                            "z_nodes_m": seed["z_nodes_m"],
                        },
                        "initial_state_source": "final_state_seed",
                        "initial_seed_provenance": seed["provenance"],
                    }
                )
            if resume_state is not None:
                execution_options["resume_state"] = resume_state
            point_operations = _point_operation(plan, point.point_id)
            if point_operations is not None:
                execution_options["operation_schedule"] = point_operations
            try:
                result = execute_point(point, plan.stop_policy, **execution_options)
                persistence_started = perf_counter()
                actual_identity = point_execution_identity(
                    region_manifest["proposal_execution_id"], _stop_policy_manifest(plan),
                    result.simulation_input_digest,
                    backend_for_dimension(result.spec.dimension).point_manifest(result.spec),
                    jsonable(asdict(result.recording_policy)),
                    result.operation_schedule.as_dict() if result.operation_schedule is not None else None,
                )
                if actual_identity != region_manifest["point_execution_identities"][point.point_id]:
                    raise RuntimeError("executed point does not match planned execution identity")
                point_dir = save_point_result(
                    result, point_dir, proposal_execution_identity=actual_identity,
                )
                timing_log.write({
                    "event": "persist_point",
                    "elapsed_s": perf_counter() - persistence_started,
                    "simulated_time_s": float(result.end_time_s),
                    "step_index": int(result.supersteps),
                    "status": "complete" if result.completed else "incomplete",
                })
                timing_log.write({
                    "event": "point_total",
                    "elapsed_s": perf_counter() - point_started,
                    "simulated_time_s": float(result.end_time_s),
                    "step_index": int(result.supersteps),
                    "status": "complete" if result.completed else "incomplete",
                })
            except Exception as error:
                timing_log.write({
                    "event": "point_failed",
                    "elapsed_s": perf_counter() - point_started,
                    "status": type(error).__name__,
                    "details": {"error": str(error)},
                })
                region_manifest["execution"] = {
                    "status": "failed",
                    "completed_point_ids": list(completed_point_ids),
                    "completed_points": len(completed_point_ids),
                    "total_points": total,
                    "failed_point_id": point.point_id,
                    "failure_type": type(error).__name__,
                    "failure_message": str(error),
                }
                _write_region_manifest(root, region_manifest)
                raise
        fixed_experiment_directories.append(point_dir)
        point_completed = bool(result.completed)
        all_completed = all_completed and point_completed
        if point_completed:
            completed_point_ids.append(point.point_id)

        completed = point_completed
        stop_reason = result.stop_reason
        del result

        region_manifest["execution"] = {
            "status": "running" if completed else "incomplete",
            "completed_point_ids": list(completed_point_ids),
            "completed_points": len(completed_point_ids),
            "total_points": total,
            **(
                {}
                if completed
                else {
                    "failed_point_id": point.point_id,
                    "failed_point_stop_reason": stop_reason,
                }
            ),
        }
        _write_region_manifest(root, region_manifest)

        resumable_wall_stop = stop_reason == "wall_clock_limit_reached"
        if not completed and fail_on_incomplete and not resumable_wall_stop:
            raise RuntimeError(
                f"phase-space point {point.point_id!r} did not complete: {stop_reason}; "
                f"raw output was preserved in {point_dir}"
            )

    region_manifest["execution"] = {
        "status": "completed" if all_completed else "incomplete",
        "completed_point_ids": list(completed_point_ids),
        "completed_points": len(completed_point_ids),
        "total_points": total,
    }
    _write_region_manifest(root, region_manifest)

    if progress is not None:
        progress(
            1.0 if all_completed else len(completed_point_ids) / total,
            "complete" if all_completed else "incomplete",
        )

    return ProposalRunResult(
        proposal_id=plan.proposal_id,
        output_directory=root,
        fixed_experiment_directories=tuple(fixed_experiment_directories),
        completed=all_completed,
    )


