#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_analysis.general.potential_plotting import plot_saved_potential_npz


def _title_for_point(point_dir: Path) -> str:
    """Build a useful title from canonical or archived point metadata."""

    manifest_path = point_dir / "manifest.json"
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            point = manifest.get("point", {})
            label = str(point.get("label", "")).strip()
            if label:
                return f"Electrostatic potential V(x,z) — {label}"
        except (json.JSONDecodeError, OSError):
            pass

    spec_path = point_dir / "point_spec.json"
    if not spec_path.exists():
        return "Electrostatic potential V(x,z)"
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return "Electrostatic potential V(x,z)"

    parameters = spec.get("parameters", {})
    pieces = []
    if "layout" in parameters:
        pieces.append(str(parameters["layout"]))
    if "spacer_shape" in parameters:
        pieces.append(str(parameters["spacer_shape"]).replace("_", " "))
    if "rate_Hz_cm2" in parameters:
        pieces.append(f"{float(parameters['rate_Hz_cm2']):g} Hz/cm²")
    if "voltage_per_gap_V" in parameters:
        pieces.append(f"{float(parameters['voltage_per_gap_V'])/1000:g} kV/gap")
    suffix = " — " + " / ".join(pieces) if pieces else ""
    return "Electrostatic potential V(x,z)" + suffix


def _potential_files(root: Path) -> list[Path]:
    """Prefer canonical stores while retaining archived result compatibility."""

    canonical = sorted(root.rglob("final_state.npz"))
    archived = sorted(root.rglob("equilibrium_2d.npz"))
    return canonical + archived


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate full-stack nodal-potential maps from saved 2D results."
    )
    parser.add_argument(
        "results_root",
        type=Path,
        help=(
            "Canonical campaign containing points/*/final_state.npz, or any "
            "directory containing canonical/archived 2D potential NPZ files."
        ),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help=(
            "Optional output directory. Canonical campaigns default to "
            "<campaign>/analysis/potential-maps; archived outputs default beside "
            "their source NPZ files."
        ),
    )
    parser.add_argument("--dpi", type=int, default=240)
    parser.add_argument("--contours", type=int, default=13)
    args = parser.parse_args()

    root = args.results_root.resolve()
    files = _potential_files(root)
    if not files:
        raise SystemExit(f"No final_state.npz or equilibrium_2d.npz files found below {root}")

    canonical_points = root / "points"
    canonical_campaign = canonical_points.is_dir()
    output_root = (
        args.output_root.resolve()
        if args.output_root is not None
        else (root / "analysis" / "potential-maps" if canonical_campaign else None)
    )

    written = []
    for npz_path in files:
        point_dir = npz_path.parent
        if canonical_campaign and point_dir.parent == canonical_points:
            output = output_root / f"{point_dir.name}_potential_map.png"
        elif output_root is not None:
            relative = point_dir.relative_to(root)
            output = output_root / relative / "potential_map.png"
        else:
            output = point_dir / "potential_map.png"

        plot_saved_potential_npz(
            npz_path,
            output,
            title=_title_for_point(point_dir),
            contour_levels=args.contours,
            dpi=args.dpi,
        )
        written.append(output)
        print(output)

    print(f"Generated {len(written)} potential map(s).")


if __name__ == "__main__":
    main()
