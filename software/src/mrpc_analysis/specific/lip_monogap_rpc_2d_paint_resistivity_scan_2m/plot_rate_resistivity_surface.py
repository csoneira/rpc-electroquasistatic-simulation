#!/usr/bin/env python3
"""Build an interactive V(x, irradiation rate) surface for each paint resistance."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from mrpc_sim.shared.payload_integrity import verify_point_payloads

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
            if point_id.split("__p", 1)[0] not in SETUPS:
                continue
            if not manifest["execution"].get("completed"):
                raise ValueError(f"incomplete point: {manifest_path.parent}")
            rho = float(point["cfg"]["geometry3d"]["electrode_model"][
                "surface_resistivity_ohm_square"
            ])
            rate = float(point.get("rate_hz_cm2", point.get("rate_Hz_cm2")))
            verify_point_payloads(manifest_path.parent, manifest, selected={"diagnostics.npz"})
            with np.load(manifest_path.parent / "diagnostics.npz", allow_pickle=False) as data:
                changes = np.asarray(data["max_gap_field_change_fraction"], dtype=float)
                if "accepted_dt_s" in data:
                    changes = changes[np.asarray(data["accepted_dt_s"]) > 0]
                final_field_change = float(changes[-1]) if changes.size else None
                if final_field_change is not None and not np.isfinite(final_field_change):
                    raise ValueError(f"invalid final field-change diagnostic: {manifest_path.parent}")
            key = (point_id, rho, rate)
            if key in records:
                raise ValueError(f"ambiguous run provenance for {key}")
            records[key] = {
                "nominal_voltage_V": float(point["cfg"]["electrical"]["voltage_per_gap_V"])
                                     * int(point["cfg"]["geometry"]["n_gaps"]),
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
        state = provenance.get((point_id, rho, rate), {})
        csv_nominals = {float(row["nominal_voltage_V"]) for row in rows if row.get("nominal_voltage_V")}
        if len(csv_nominals) > 1:
            raise ValueError(f"inconsistent nominal voltage in profile {point_id}")
        nominal = state.get("nominal_voltage_V", next(iter(csv_nominals), None))
        if (nominal is None or not np.isfinite(nominal) or nominal <= 0
                or (csv_nominals and not np.isclose(nominal, next(iter(csv_nominals)), rtol=0, atol=1e-8))):
            raise ValueError(f"missing or incompatible prescribed nominal voltage for {point_id}; "
                             "provide raw --run-root or an explicit nominal_voltage_V CSV column")
        if np.any(np.diff(x_source) <= 0) or not np.all(np.isfinite(voltage_source)):
            raise ValueError(f"invalid profile coordinates or potentials: {point_id}")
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
        state_rows.append({
            "point_id": point_id,
            "setup_id": setup,
            "surface_resistivity_ohm_square": rho,
            "rate_Hz_cm2": rate,
            "nominal_voltage_V": nominal,
            "initial_state_source": "unknown",
            "end_time_s": None,
            "supersteps": None,
            "final_max_gap_field_change_fraction": None,
            **state,
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    surface_path = output_dir / "potential_voltage_rate_resistivity_surface.html"
    note = (
        "Observed saved final states; no fitted surface is overlaid. "
        "Drop is measured from the prescribed nominal HV, including any contact loss. "
        "Select layout/resistivity and toggle drop or absolute potential. "
        "See the run-state CSV for actual durations and initial conditions. "
        "Treat fixed-time snapshots as such, not as proven equilibrium scaling."
    )
    _write_interactive_surface(surface_path, payload, note, drop_label="Vnom − V (absolute coating drop)")

    states_path = output_dir / "potential_rate_resistivity_run_state.csv"
    with states_path.open("w", newline="", encoding="utf-8") as handle:
        fields = [
            "point_id", "setup_id", "surface_resistivity_ohm_square", "rate_Hz_cm2",
            "nominal_voltage_V", "initial_state_source", "end_time_s", "supersteps",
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
        "Actual durations and initial-state sources are read from the raw manifests. Missing run metadata is marked unknown. A last-step field-change fraction alone is not an equilibrium certificate.",
        "",
        "| Sheet resistance [MΩ/□] | Initial-state source | Saved time(s) [s] | Median final-step field-change fraction | Maximum final-step fraction |",
        "|---:|---|---|---:|---:|",
    ]
    for rho in sorted({row["surface_resistivity_ohm_square"] for row in state_rows}):
        group = [row for row in state_rows
                 if row["surface_resistivity_ohm_square"] == rho]
        values = [row["final_max_gap_field_change_fraction"] for row in group
                  if row["final_max_gap_field_change_fraction"] is not None]
        times = sorted({f"{row['end_time_s']:g}" if row["end_time_s"] is not None
                        and np.isfinite(row["end_time_s"]) else "unknown" for row in group})
        sources = sorted({row["initial_state_source"] for row in group})
        median = f"{np.median(values):.3g}" if values else "unknown"
        maximum = f"{max(values):.3g}" if values else "unknown"
        report_lines.append(
            f"| {rho / 1e6:g} | {', '.join(sources)} | {', '.join(times)} | {median} | {maximum} |"
        )
    report_lines.extend([
        "",
        "Evaluate the separately generated amplitude-fit diagnostics before drawing scaling conclusions. This surface does not certify the quality of that fit or equilibrium across resistivity levels.",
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
