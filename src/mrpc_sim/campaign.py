from __future__ import annotations

"""Point-by-point execution of a planned phase-space region.

Campaign execution is simulation infrastructure, not scientific analysis. Each
point runs to its own stop criterion, is persisted immediately, and can then be
released before the next point starts.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
from typing import Mapping

from .result_store import save_point_result, stored_world_point_is_reusable
from .scan_region import ScanRegionPlan
from .simulation import RecordingPolicy, execute_point


@dataclass(frozen=True)
class CampaignResult:
    region_id: str
    output_directory: Path
    point_directories: tuple[Path, ...]
    completed: bool


def _jsonable_mapping(value):
    if isinstance(value, Mapping):
        return {str(k): _jsonable_mapping(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable_mapping(v) for v in value]
    return value


def implementation_revision() -> str:
    """Return the current Git revision when running from a repository checkout."""

    repo_root = Path(__file__).resolve().parents[2]
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    revision = completed.stdout.strip()
    return revision or "unknown"


def _stop_policy_manifest(plan: ScanRegionPlan) -> dict[str, object]:
    return {
        "type": type(plan.stop_policy).__name__,
        **_jsonable_mapping(asdict(plan.stop_policy)),
    }


def campaign_store_matches_plan(
    output_directory: str | Path,
    plan: ScanRegionPlan,
    *,
    revision: str | None = None,
) -> bool:
    """Return whether an existing campaign store matches execution-level policy.

    This deliberately does not inspect individual point outputs; point-level
    physical identity and recording requirements are validated separately before
    any resume/skip decision. Reuse is conservative: unknown revisions or any
    change to numerical/stop policy invalidate the campaign store.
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
    if manifest.get("schema_version") != 1:
        return False
    if manifest.get("scan_id") != plan.scan_id:
        return False
    if manifest.get("region_id") != plan.region.region_id:
        return False
    if manifest.get("implementation_revision") != current_revision:
        return False
    if manifest.get("numerical_policy") != _jsonable_mapping(asdict(plan.numerical_policy)):
        return False
    if manifest.get("stop_policy") != _stop_policy_manifest(plan):
        return False
    if manifest.get("point_order") != [point.point_id for point in plan.region.points]:
        return False
    return True


def _write_region_manifest(root: Path, manifest: Mapping[str, object]) -> None:
    """Atomically replace the campaign-level manifest."""

    target = root / "region_manifest.json"
    temporary = root / ".region_manifest.json.tmp"
    temporary.write_text(
        json.dumps(manifest, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    temporary.replace(target)


def _region_manifest(
    plan: ScanRegionPlan,
    *,
    revision: str,
    created_utc: str | None = None,
    resumed: bool = False,
) -> dict[str, object]:
    now = datetime.now(timezone.utc).isoformat()
    manifest: dict[str, object] = {
        "schema_version": 1,
        "scan_id": plan.scan_id,
        "region_id": plan.region.region_id,
        "created_utc": created_utc or now,
        "implementation_revision": revision,
        "base_config_path": str(plan.base_config_path),
        "physical_coordinates_by_point": {
            point_id: _jsonable_mapping(coords)
            for point_id, coords in plan.physical_coordinates_by_point.items()
        },
        "numerical_policy": _jsonable_mapping(asdict(plan.numerical_policy)),
        "stop_policy": _stop_policy_manifest(plan),
        "point_order": [point.point_id for point in plan.region.points],
        "execution": {
            "status": "running",
            "completed_point_ids": [],
            "completed_points": 0,
            "total_points": len(plan.region.points),
        },
    }
    if resumed:
        manifest["resumed_utc"] = now
    return manifest


def execute_scan_plan_to_store(
    plan: ScanRegionPlan,
    output_directory: str | Path,
    *,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None = None,
    progress=None,
    fail_on_incomplete: bool = True,
    resume: bool = False,
) -> CampaignResult:
    """Run all planned points sequentially and persist each immediately.

    ``progress`` receives ``(completed_fraction, point_id)``. No analysis is run
    here. If a point reaches a safety horizon without satisfying its stop policy,
    its raw result is still written before an optional failure is raised.

    ``resume=True`` is conservative and opt-in. Existing point outputs are reused
    only when the campaign revision/numerical/stop policy is compatible and the
    point store itself is complete, physically identical and contains exactly the
    requested recording payload. Otherwise that point is recomputed.
    """

    root = Path(output_directory)
    root.mkdir(parents=True, exist_ok=True)
    existing_manifest_path = root / "region_manifest.json"
    revision = implementation_revision()

    existing_manifest = None
    if resume and existing_manifest_path.exists():
        if not campaign_store_matches_plan(root, plan, revision=revision):
            raise RuntimeError(
                "cannot resume campaign: existing store does not match current "
                "revision, numerical policy, stop policy, or point plan"
            )
        existing_manifest = json.loads(existing_manifest_path.read_text(encoding="utf-8"))

    region_manifest = _region_manifest(
        plan,
        revision=revision,
        created_utc=(
            str(existing_manifest.get("created_utc"))
            if existing_manifest is not None and existing_manifest.get("created_utc")
            else None
        ),
        resumed=existing_manifest is not None,
    )
    _write_region_manifest(root, region_manifest)

    point_directories: list[Path] = []
    completed_point_ids: list[str] = []
    all_completed = True
    total = len(plan.region.points)

    for index, point in enumerate(plan.region.points):
        if isinstance(recording_policy, Mapping):
            policy = recording_policy.get(point.point_id, RecordingPolicy.final_only())
        else:
            policy = recording_policy or RecordingPolicy.final_only()

        point_dir = root / "points" / point.point_id
        if (
            resume
            and existing_manifest is not None
            and stored_world_point_is_reusable(point_dir, point, policy)
        ):
            point_directories.append(point_dir)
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

        if resume and point_dir.exists():
            shutil.rmtree(point_dir)

        result = execute_point(
            point,
            plan.stop_policy,
            recording_policy=policy,
            progress=point_progress,
        )
        point_dir = save_point_result(result, point_dir)
        point_directories.append(point_dir)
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

        if not completed and fail_on_incomplete:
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
        progress(1.0, "complete")

    return CampaignResult(
        region_id=plan.region.region_id,
        output_directory=root,
        point_directories=tuple(point_directories),
        completed=all_completed,
    )
