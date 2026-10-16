#!/usr/bin/env python3
from __future__ import annotations

"""Analyze a completed persisted phase-space region without running physics."""

import argparse
import csv
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from mrpc_analysis.region_summary import summarize_stored_region
from mrpc_analysis.store import load_stored_region


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze a completed raw MRPC phase-space campaign."
    )
    parser.add_argument("campaign", type=Path, help="persisted campaign directory")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="analysis output directory; default: <campaign>/analysis/final-state",
    )
    args = parser.parse_args()

    region = load_stored_region(args.campaign, require_complete=True)
    rows = summarize_stored_region(region)
    out = args.out or (args.campaign / "analysis" / "final-state")
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "summary.json"
    csv_path = out / "summary.csv"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    fieldnames = list(rows[0]) if rows else []
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)

    print(f"Analyzed completed region: {region.manifest.get('region_id', 'unknown')}")
    print(f"Points: {len(rows)}")
    print(f"Summary CSV: {csv_path}")
    print(f"Summary JSON: {json_path}")
    print("No simulation was executed.")


if __name__ == "__main__":
    main()
