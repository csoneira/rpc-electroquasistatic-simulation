#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from mrpc_sim.potential_plotting import plot_equilibrium_potential_npz


def _title_for_point(point_dir: Path) -> str:
    spec_path = point_dir / "point_spec.json"
    if not spec_path.exists():
        return "Equilibrium electrostatic potential V(x,z)"

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return "Equilibrium electrostatic potential V(x,z)"

    p = spec.get("parameters", {})
    pieces = []
    if "layout" in p:
        pieces.append(str(p["layout"]))
    if "spacer_shape" in p:
        pieces.append(str(p["spacer_shape"]).replace("_", " "))
    if "rate_Hz_cm2" in p:
        pieces.append(f"{float(p['rate_Hz_cm2']):g} Hz/cm²")
    if "voltage_per_gap_V" in p:
        pieces.append(f"{float(p['voltage_per_gap_V'])/1000:g} kV/gap")

    suffix = " — " + " / ".join(pieces) if pieces else ""
    return "Equilibrium electrostatic potential V(x,z)" + suffix


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Generate full-stack maps of the primary nodal potential solution "
            "for saved 2D scan points."
        )
    )
    parser.add_argument(
        "results_root",
        type=Path,
        help=(
            "Scan result directory containing data/points/*/equilibrium_2d.npz, "
            "or any directory below which equilibrium_2d.npz files exist."
        ),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help=(
            "Optional output directory. For canonical scan layout, defaults to "
            "<results_root>/figures/points. Otherwise maps are written beside "
            "their source NPZ files."
        ),
    )
    parser.add_argument("--dpi", type=int, default=240)
    parser.add_argument("--contours", type=int, default=13)
    args = parser.parse_args()

    root = args.results_root.resolve()
    files = sorted(root.rglob("equilibrium_2d.npz"))
    if not files:
        raise SystemExit(f"No equilibrium_2d.npz files found below {root}")

    canonical_points = root / "data" / "points"
    canonical = canonical_points.is_dir()
    output_root = (
        args.output_root.resolve()
        if args.output_root is not None
        else (root / "figures" / "points" if canonical else None)
    )

    written = []
    for npz_path in files:
        point_dir = npz_path.parent
        if canonical and point_dir.parent == canonical_points:
            point_id = point_dir.name
            output = output_root / f"{point_id}_potential_map.png"
        elif output_root is not None:
            relative = point_dir.relative_to(root)
            output = output_root / relative / "potential_map.png"
        else:
            output = point_dir / "potential_map.png"

        plot_equilibrium_potential_npz(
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
