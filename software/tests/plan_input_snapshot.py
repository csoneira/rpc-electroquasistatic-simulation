"""Print stable fixed-experiment plan inputs for a before/after audit.

Run with explicit PYTHONPATH for the commit being inspected. No model build.
"""
import json
import warnings
from dataclasses import asdict, is_dataclass
from collections.abc import Mapping
from pathlib import Path
import sys

from mrpc_sim.proposal.plan import build_proposal_plan, list_proposal_summaries
from mrpc_sim.backends import backend_for_dimension


def plain(obj):
    if is_dataclass(obj):
        return plain(asdict(obj))
    if isinstance(obj, Mapping):
        return {str(k): plain(v) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [plain(v) for v in obj]
    return obj


def main():
    root = Path(sys.argv[1]).resolve() / "configs/specific/proposals"
    result = {}
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning, message=r"proposal .*")
        for summary in list_proposal_summaries(root):
            plan = build_proposal_plan(root, summary.proposal_id)
            result[summary.proposal_id] = {
                "points": [backend_for_dimension(point.dimension).point_manifest(point)
                           for point in plan.region.points],
                "parameters": plain(plan.fixed_experiment_parameters),
                "stop_policy": plain(plan.stop_policy),
                "recording_policy": plain(plan.recording_policy),
                "operation_schedule": plain(plan.operation_schedule),
            }
    print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
