#!/usr/bin/env python3
from __future__ import annotations

"""Run shared then proposal-specific analysis without advancing physics."""

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_analysis.shared.region_summary import summarize_stored_region
from mrpc_analysis.shared.store import load_stored_region
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs
from mrpc_analysis.shared.mesh_map import write_region_mesh_maps
from mrpc_analysis.shared.charge_closure_report import write_charge_closure_report


def _proposal_analysis_scripts(entry: object, dimensions: set[str]) -> tuple[Path, ...]:
    """Resolve analysis entry points for dimensions present in this run."""

    if entry is None:
        return ()
    if not isinstance(entry, dict):
        raise TypeError("proposal post_analysis must be an object")
    entries = {"ALL": entry} if "script" in entry else entry
    scripts = []
    for dimension, selected in entries.items():
        if dimension != "ALL" and str(dimension).upper() not in dimensions:
            continue
        if not isinstance(selected, dict):
            raise TypeError(f"post_analysis[{dimension!r}] must be an object")
        script = selected.get("script")
        if not isinstance(script, str) or not script.strip():
            raise ValueError(f"post_analysis[{dimension!r}] needs a non-empty script path")
        resolved = (REPO_ROOT / script).resolve()
        if not resolved.is_relative_to(REPO_ROOT.resolve()):
            raise ValueError("proposal analysis script must be inside the repository")
        if not resolved.is_file():
            raise FileNotFoundError(f"proposal analysis script does not exist: {resolved}")
        if resolved == Path(__file__).resolve():
            raise ValueError("proposal-specific analysis cannot point to the shared analyzer")
        scripts.append(resolved)
    return tuple(dict.fromkeys(scripts))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze a completed proposal run."
    )
    parser.add_argument("run", type=Path, help="persisted proposal run directory")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="analysis output directory; default: <run>/analysis/final-state",
    )
    parser.add_argument(
        "--allow-changed-simulation-inputs", action="store_true",
        help="explicitly reinterpret historical potentials using changed simulation inputs",
    )
    parser.add_argument(
        "--common-only", action="store_true",
        help="write common stored-result analysis without running campaign-specific hooks",
    )
    args = parser.parse_args()

    run_directory = args.run.resolve()
    derived_outputs = derive_proposal_run_outputs(
        run_directory, allow_changed_simulation_inputs=args.allow_changed_simulation_inputs
    )
    charge_closure_pdf, charge_closure_csv = write_charge_closure_report(
        run_directory
    )
    # Common summary and mesh maps use final arrays only. Campaign hooks run
    # separately and can request temporal data through their own readers.
    region = load_stored_region(run_directory, require_complete=True,
                                load_history=False, load_snapshots=False)
    rows = summarize_stored_region(region)
    out = args.out or (run_directory / "analysis" / "final-state")
    out.mkdir(parents=True, exist_ok=True)
    mesh_paths = write_region_mesh_maps(region, run_directory / "analysis" / "mesh")

    json_path = out / "summary.json"
    csv_path = out / "summary.csv"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    fieldnames = list(rows[0]) if rows else []
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)

    print(f"Analyzed proposal: {region.manifest.get('proposal_id', 'unknown')}")
    print(f"Fixed experiments: {len(rows)}")
    print(f"Summary CSV: {csv_path}")
    print(f"Summary JSON: {json_path}")
    print(f"Mesh maps: {len(mesh_paths)} distinct mesh image(s)")
    print(f"Derived fixed-experiment analyses: {len(derived_outputs)}")
    if charge_closure_pdf is not None:
        print(f"First common-analysis plot, charge-closure q(E): {charge_closure_pdf}")
    print(f"Charge-closure extrapolation usage: {charge_closure_csv}")
    print("No simulation was executed.")

    if args.common_only:
        # A selected subset may not contain the reference/control points
        # required by a campaign-level comparison. Do not invent them.
        print("Proposal-specific analysis skipped: common-only requested.")
        return

    stop_policy = region.manifest.get("stop_policy", {})
    if stop_policy.get("type") == "StepCountStop" and stop_policy.get("max_steps") == 0:
        print("Proposal-specific analysis skipped: this run contains only initialized states.")
        return
    dimensions = {
        str(entry.get("computational_dimension", "2D")).upper()
        for entry in region.manifest.get("fixed_experiments", {}).values()
    }
    if not dimensions:
        dimensions = {str(region.manifest.get("dimension", "2D")).upper()}
    specific_scripts = _proposal_analysis_scripts(
        region.manifest.get("post_analysis"), dimensions
    )
    if not specific_scripts:
        print("Proposal-specific analysis: not configured for this proposal.")
        return

    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        part
        for part in (
            str(REPO_ROOT / "software" / "src"),
            environment.get("PYTHONPATH", ""),
        )
        if part
    )
    for script in specific_scripts:
        command = [sys.executable, str(script), str(run_directory)]
        print("Launching proposal-specific analysis: " + " ".join(command))
        subprocess.run(command, cwd=REPO_ROOT, env=environment, check=True)


if __name__ == "__main__":
    main()
