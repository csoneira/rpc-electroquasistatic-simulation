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
import subprocess
from typing import Mapping

from .result_store import save_point_result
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


def _write_region_manifest(root: Path, manifest: Mapping[str, object]) -> None:
    """Atomically replace the campaign-level manifest."""

    target = root / "region_manifest.json"
    temporary = root / ".region_manifest.json.tmp"
    temporary.write_text(
        json.dumps(manifest, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    temporary.replace(target)


def execute_scan_plan_to_store(
    plan: ScanRegionPlan,
    output_directory: str | Path,
    *,
    recording_policy: RecordingPolicy | Mapping[str, RecordingPolicy] | None = None,
    progress=None,
    fail_on_incomplete: bool = True,
) -> CampaignResult:
    """Run all planned points sequentially and persist each immediately.

    ``progress`` receives ``(completed_fraction, point_id)``. No analysis is run
    here. If a point reaches a safety horizon without satisfying its stop policy,
    its raw result is still written before an optional failure is raised.
    """

    root = Path(output_directory)
    root.mkdir(parents=True, exist_ok=True)

    region_manifest = {
        "schema_version": 1,
        "scan_id": plan.scan_id,
        "region_id": plan.region.region_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "implementation_revision": implementation_revision(),
        "base_config_path": str(plan.base_config_path),
        "physical_coordinates_by_point": {
            point_id: _jsonable_mapping(coords)
            for point_id, coords in plan.physical_coordinates_by_point.items()
        },
        "numerical_policy": _jsonable_mapping(asdict(plan.numerical_policy)),
        "stop_policy": {
            "type": type(plan.stop_policy).__name__,
            **_jsonable_mapping(asdict(plan.stop_policy)),
        },
        "point_order": [point.point_id for point in plan.region.points],
        "execution": {
            "status": "running",
            "completed_point_ids": [],
            "completed_points": 0,
            "total_points": len(plan.region.points),
        },
    }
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

        def point_progress(fraction, *, base=index, pid=point.point_id):
            if progress is not None:
                progress((base + fraction) / total, pid)

        result = execute_point(
            point,
            plan.stop_policy,
            recording_policy=policy,
            progress=point_progress,
        )
        point_dir = save_point_result(result, root / "points" / point.point_id)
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
