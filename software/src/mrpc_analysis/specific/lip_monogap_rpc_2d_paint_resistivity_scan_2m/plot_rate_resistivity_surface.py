#!/usr/bin/env python3
"""Build an interactive V(x, irradiation rate) surface for each paint resistance."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ANALYSIS_DIR = Path(__file__).resolve().parents[1] / "lip_monogap_rpc_2d_electrode_rate_scan_2m"
import sys
sys.path.insert(0, str(ANALYSIS_DIR))
from fit_potential_surface import _write_interactive_surface


SETUPS = {
    "resistive_paint_2d_hv_slice": "Resistive paint",
    "paint_silver_frame_2d_hv_slice": "Paint + silver frame",
    "paint_silver_frame_cross_2d_hv_slice": "Paint + frame + cross",
}


def _run_provenance(run_roots: list[Path]) -> dict[str, dict]:
    records = {}
    for root in run_roots:
        for manifest_path in (root / "points").glob("*/manifest.json"):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            point = manifest["point"]
            point_id = point["point_id"]
            rho = float(point["cfg"]["geometry3d"]["electrode_model"][
                "surface_resistivity_ohm_square"
            ])
            rate = float(point.get("rate_hz_cm2", point.get("rate_Hz_cm2")))
            with np.load(manifest_path.parent / "diagnostics.npz", allow_pickle=False) as data:
                final_field_change = float(data["max_gap_field_change_fraction"][-1])
            records[(point_id, rho, rate)] = {
                "initial_state_source": manifest["execution"].get(
                    "initial_state_source", "unknown"
                ),
                "end_time_s": float(manifest["execution"].get("end_time_s", np.nan)),
                "supersteps": int(manifest["execution"].get("supersteps", 0)),
                "final_max_gap_field_change_fraction": final_field_change,
            }
    return records


def analyze(profiles_csv: Path, output_dir: Path, run_roots: list[Path]) -> tuple[Path, Path, Path]:
    grouped = defaultdict(list)
    with profiles_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            setup = row["setup_id"]
            if setup not in SETUPS:
                continue
            key = (setup, float(row["surface_resistivity_ohm_square"]),
                   float(row["rate_Hz_cm2"]))
            grouped[key].append(row)
    provenance = _run_provenance(run_roots)
    payload = {}
    state_rows = []
    for (setup, rho, rate), rows in sorted(grouped.items()):
        rows.sort(key=lambda row: float(row["x_mm"]))
        point_id = rows[0]["point_id"]
        x_source = np.asarray([float(row["x_mm"]) for row in rows])
        voltage_source = np.asarray([
            float(row["HV_electrode_potential_V"]) for row in rows
        ])
        x = np.linspace(float(x_source[0]), float(x_source[-1]), 81)
        voltage = np.interp(x, x_source, voltage_source)
        nominal = float(np.max(voltage_source))
        label = f"{SETUPS[setup]} · {rho / 1e6:g} MΩ/□"
        key = f"{setup}|rho={rho:g}"
        entry = payload.setdefault(key, {
            "label": label,
            "x_mm": x.tolist(),
            "rates": [],
            "nominal_voltage_V": [],
            "observed_drop_V": [],
            "fitted_drop_V": [],
            "has_fit": False,
        })
        entry["rates"].append(rate)
        entry["nominal_voltage_V"].append(nominal)
        entry["observed_drop_V"].append((nominal - voltage).tolist())
        entry["fitted_drop_V"].append(np.zeros_like(x).tolist())
        state = provenance.get((point_id, rho, rate), {})
        state_rows.append({
            "point_id": point_id,
            "setup_id": setup,
            "surface_resistivity_ohm_square": rho,
            "rate_Hz_cm2": rate,
            **state,
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    surface_path = output_dir / "potential_voltage_rate_resistivity_surface.html"
    note = (
        "Observed profiles at the saved 20 s state; no fitted surface is overlaid. "
        "Drag to rotate and scroll to zoom. Select layout/resistivity and toggle "
        "potential drop or absolute potential. The 5 MΩ/□ cases were initialized "
        "from saved final-state seeds; the 1 and 100 MΩ/□ cases started from the "
        "model default. Some final-step field-change diagnostics remain nonzero, "
        "so treat cross-resistivity comparisons as transient snapshots, not proven "
        "equilibrium scaling."
    )
    _write_interactive_surface(surface_path, payload, note)

    states_path = output_dir / "potential_rate_resistivity_run_state.csv"
    with states_path.open("w", newline="", encoding="utf-8") as handle:
        fields = [
            "point_id", "setup_id", "surface_resistivity_ohm_square", "rate_Hz_cm2",
            "initial_state_source", "end_time_s", "supersteps",
            "final_max_gap_field_change_fraction",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(state_rows)

    report_lines = [
        "# Irradiation-rate and paint-resistivity scan: surface review",
        "",
        "The interactive surface shows the saved HV-electrode profiles as a function of position and irradiation rate, with a selector for electrode layout and paint sheet resistance. It is a visualization of the stored final states, not a fitted equilibrium law.",
        "",
        "## Run-state comparability",
        "",
        "All points end at 20 s. The 5 MΩ/□ points were initialized from final-state seeds from a preceding 5 MΩ/□ run; the 1 and 100 MΩ/□ points started from the model default. Therefore the resistance axis also carries different initial-state histories. Several terminal field-change diagnostics are nonzero, so these data should not yet be used to claim a clean equilibrium dependence on sheet resistance.",
        "",
        "| Sheet resistance [MΩ/□] | Initial-state source | Median final-step field-change fraction | Maximum final-step fraction |",
        "|---:|---|---:|---:|",
    ]
    for rho in sorted({row["surface_resistivity_ohm_square"] for row in state_rows}):
        group = [row for row in state_rows
                 if row["surface_resistivity_ohm_square"] == rho]
        values = [row["final_max_gap_field_change_fraction"] for row in group]
        sources = sorted({row["initial_state_source"] for row in group})
        report_lines.append(
            f"| {rho / 1e6:g} | {', '.join(sources)} | "
            f"{np.median(values):.3g} | {max(values):.3g} |"
        )
    report_lines.extend([
        "",
        "The independent-rate/resistance amplitude power law in `joint_rate_resistivity_amplitude_power_law.csv` has log-space RMSE values above 0.9 for all three layouts. It is not a sufficiently accurate predictive surface. More flexible simultaneous fitting should wait until the resistance cases share a controlled initial condition and comparable convergence criteria.",
        "",
        "## Files",
        "",
        "- `potential_voltage_rate_resistivity_surface.html`: interactive measured surfaces; rotate by dragging and zoom with the scroll wheel.",
        "- `potential_rate_resistivity_run_state.csv`: per-point initial-state source, simulated duration, step count, and last accepted field-change fraction.",
        "- `joint_rate_resistivity_amplitude_power_law.md`: previous exploratory amplitude-law fit and its diagnostics.",
    ])
    report_path = output_dir / "potential_rate_resistivity_surface_review.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return surface_path, states_path, report_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles_csv", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--run-root", type=Path, action="append", default=[])
    args = parser.parse_args()
    output_dir = args.output_dir or args.profiles_csv.resolve().parent
    for path in analyze(args.profiles_csv.resolve(), output_dir.resolve(),
                        [root.resolve() for root in args.run_root]):
        print(path)


if __name__ == "__main__":
    main()
