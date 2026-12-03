"""Re-evaluate the 2 m RPC paint scan at the corrected HADES reference rate.

This is a bracketed saved-state interpolation, not a new simulation or the
original nonlinear sheet fit. It uses absolute prescribed nominal voltage,
not the maximum sampled coating potential, so contact drops are retained.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from mrpc_analysis.shared.hv_coating_profile import top_hv_coating_profile
from mrpc_sim.shared.operations import final_operation_scales
from mrpc_sim.shared.payload_integrity import sha256_file, verify_point_payloads

HADES_RATE_HZ_CM2 = 70.0
SETUPS = {
    "resistive_paint_2d_hv_slice": "Bare paint",
    "paint_silver_frame_2d_hv_slice": "Silver rail, end pillars",
    "paint_silver_frame_cross_2d_hv_slice": "Silver rail, end and center pillars",
}
PROPOSAL_IDS = (
    "lip_monogap_rpc_2d_electrode_rate_scan_2m",
    "lip_monogap_rpc_2d_paint_resistivity_extension_2m",
)


def load_paint_profiles(run_dir):
    """Read physical coating profiles from completed, nominal-HV raw points."""
    profiles = []
    for path in sorted((Path(run_dir) / "points").glob("*/manifest.json")):
        manifest_digest = sha256_file(path)
        manifest = json.loads(path.read_text(encoding="utf-8"))
        point, execution = manifest["point"], manifest["execution"]
        setup = point["point_id"].split("__p", 1)[0]
        if setup not in SETUPS:
            continue
        if not execution.get("completed"):
            raise ValueError(f"incomplete point: {path.parent}")
        if point.get("dimension", "2D") != "2D":
            raise ValueError(f"expected a 2D point: {path.parent}")
        cfg = point["cfg"]
        hv, flux = final_operation_scales(
            execution.get("operation_schedule"), execution.get("applied_operation_events", ())
        )
        if (hv, flux) != (1.0, 1.0):
            raise ValueError(f"reference analysis requires nominal HV and flux: {path.parent}")
        verify_point_payloads(path.parent, manifest, selected={"final_state.npz"})
        with np.load(path.parent / "final_state.npz", allow_pickle=False) as state:
            x, z = state["x_nodes_m"], state["z_nodes_m"]
            values = state["potential_V"].reshape(len(z), len(x))
            x_mm, profile = top_hv_coating_profile(cfg, x, z, values)
        if sha256_file(path) != manifest_digest:
            raise RuntimeError(f"raw point changed during profile extraction: {path.parent}")
        profiles.append({
            "point_id": point["point_id"],
            "setup_id": setup,
            "rate_Hz_cm2": float(point.get("rate_hz_cm2", point.get("rate_Hz_cm2"))),
            "surface_resistivity_ohm_square": float(
                cfg["geometry3d"]["electrode_model"]["surface_resistivity_ohm_square"]
            ),
            "x_mm": x_mm, "voltage_V": profile,
            "nominal_voltage_V": float(cfg["electrical"]["voltage_per_gap_V"]) * int(cfg["geometry"]["n_gaps"]),
            "end_time_s": float(execution["end_time_s"]),
            "initial_state_source": execution.get("initial_state_source", "unknown"),
            "source_manifest": str(path.resolve()),
            "source_manifest_sha256": manifest_digest,
        })
    if not profiles:
        raise ValueError(f"no completed paint profiles found in {run_dir}")
    return profiles


def reference_rows(profiles, target_rate=HADES_RATE_HZ_CM2):
    """Interpolate coating voltage at a common x and target rate without extrapolation.

    Use linear interpolation in physical rate as a local estimate. Also report
    log-rate interpolation to expose model sensitivity, not a confidence bound.
    """
    target = float(target_rate)
    if not np.isfinite(target) or target <= 0:
        raise ValueError("reference rate must be finite and positive")
    groups = {}
    for p in profiles:
        setup, rho, rate = p["setup_id"], float(p["surface_resistivity_ohm_square"]), float(p["rate_Hz_cm2"])
        if not np.isfinite(rho) or rho <= 0 or not np.isfinite(rate) or rate < 0:
            raise ValueError("invalid rate or paint sheet resistance")
        rates = groups.setdefault((setup, rho), {})
        if rate in rates:
            raise ValueError(f"duplicate profile for {setup}, rho={rho:g}, rate={rate:g}")
        x, v = np.asarray(p["x_mm"]), np.asarray(p["voltage_V"])
        nominal = float(p["nominal_voltage_V"])
        if (x.ndim != 1 or x.size < 2 or v.shape != x.shape or np.any(np.diff(x) <= 0)
                or not np.all(np.isfinite(x)) or not np.all(np.isfinite(v))
                or not np.isfinite(nominal) or nominal <= 0):
            raise ValueError("invalid coating profile or nominal voltage")
        rates[rate] = p
    if not groups:
        raise ValueError("no profiles for reference-rate analysis")
    rows = []
    profile_rows = []
    for (setup, rho), rates in sorted(groups.items()):
        exact = target in rates
        lower = [r for r in rates if r < target]
        upper = [r for r in rates if r > target]
        if not exact and (not lower or not upper):
            raise ValueError(f"no bracket for {target:g} Hz/cm²: {setup}, rho={rho:g}")
        lo, hi = (target, target) if exact else (max(lower), min(upper))
        a, b = rates[lo], rates[hi]
        va, vb = float(a["nominal_voltage_V"]), float(b["nominal_voltage_V"])
        if va != vb:
            raise ValueError("interpolation endpoints have different nominal voltages")
        xa, xb = np.asarray(a["x_mm"]), np.asarray(b["x_mm"])
        if not np.allclose(xa[[0,-1]], xb[[0,-1]], rtol=0, atol=1e-7):
            raise ValueError("interpolation endpoints cover different detector spans")
        # A union of knots exactly preserves extrema of the piecewise-linear
        # interpolant, rather than hiding a peak on a coarser plotting grid.
        x = np.unique(np.r_[xa, xb])
        v0 = np.interp(x, xa, a["voltage_V"])
        v1 = np.interp(x, xb, b["voltage_V"])
        f = 0.0 if exact else (target-lo)/(hi-lo)
        v = (1-f)*v0 + f*v1
        log_f = (0.0 if exact else np.log(target/lo)/np.log(hi/lo)) if lo > 0 else None
        log_v = None if log_f is None else (1-log_f)*v0 + log_f*v1
        drop = va-v
        rows.append({
            "setup_id": setup, "surface_resistivity_ohm_square": rho,
            "reference_rate_Hz_cm2": target,
            "method": "direct_saved_state" if exact else "linear_rate_interpolation",
            "lower_rate_Hz_cm2": lo, "upper_rate_Hz_cm2": hi,
            "nominal_voltage_V": va,
            "peak_drop_V": float(np.max(drop)),
            "peak_drop_percent": float(100*np.max(drop)/va),
            "spatial_voltage_span_V": float(np.ptp(v)),
            "minimum_coating_voltage_V": float(np.min(v)),
            "lower_peak_drop_V": float(va-np.min(v0)),
            "upper_peak_drop_V": float(va-np.min(v1)),
            "log_rate_peak_drop_V": None if log_v is None else float(va-np.min(log_v)),
            "lower_point_id": a["point_id"], "upper_point_id": b["point_id"],
            "lower_end_time_s": a.get("end_time_s"), "upper_end_time_s": b.get("end_time_s"),
            "lower_initial_state_source": a.get("initial_state_source"),
            "upper_initial_state_source": b.get("initial_state_source"),
            "lower_source_manifest": a.get("source_manifest"),
            "upper_source_manifest": b.get("source_manifest"),
            "lower_source_manifest_sha256": a.get("source_manifest_sha256"),
            "upper_source_manifest_sha256": b.get("source_manifest_sha256"),
        })
        profile_rows.extend({
            "setup_id": setup, "surface_resistivity_ohm_square": rho,
            "reference_rate_Hz_cm2": target, "x_mm": float(xx),
            "coating_voltage_V": float(vv), "absolute_drop_V": float(va-vv),
        } for xx, vv in zip(x, v))
    return rows, profile_rows


def write_reference_analysis(profiles, output_dir, target_rate=HADES_RATE_HZ_CM2):
    rows, profile_rows = reference_rows(profiles, target_rate)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [("reference_rate_summary.csv", rows), ("reference_rate_profiles.csv", profile_rows)]:
        with (output/name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    lines = [
        f"# RPC coating voltage drop at {target_rate:g} Hz/cm²", "",
        "HADES comparison reference: approximately 70 Hz/cm² (project-supplied correction).",
        "Absolute coating drop uses the prescribed nominal HV, including contact loss; it is not the gas-gap field sag.",
        "Values are direct saved states or linear-rate interpolations of bracketing saved profiles, not new simulations or a refit of the December 2 nonlinear sheet model.",
        "Log-rate interpolation is supplied in the CSV as a sensitivity check, not an uncertainty interval.",
        "Stored endpoints and initial conditions are recorded; equilibrium is not established by completion at a fixed time.", "",
        "| Layout | Sheet resistance (MΩ/□) | Bracket (Hz/cm²) | Peak drop (V) | Peak drop (%) | Spatial span (V) |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {SETUPS.get(row['setup_id'], row['setup_id'])} | "
            f"{row['surface_resistivity_ohm_square']/1e6:g} | "
            f"{row['lower_rate_Hz_cm2']:g}–{row['upper_rate_Hz_cm2']:g} | "
            f"{row['peak_drop_V']:.6g} | {row['peak_drop_percent']:.6g} | "
            f"{row['spatial_voltage_span_V']:.6g} |"
        )
    (output/"reference_rate_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    return output/"reference_rate_report.md"


def _has_reference_coverage(run, proposal, target):
    """Exclude completed smoke runs or partial layout/resistance scans."""
    expected_rhos = (5e6,) if proposal == PROPOSAL_IDS[0] else (1e6, 1e8)
    coverage = {(setup, rho): set() for setup in SETUPS for rho in expected_rhos}
    for path in (run/"points").glob("*/manifest.json"):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        point, execution = manifest["point"], manifest["execution"]
        setup = point["point_id"].split("__p", 1)[0]
        if setup not in SETUPS or not execution.get("completed"):
            continue
        rho = float(point["cfg"]["geometry3d"]["electrode_model"]["surface_resistivity_ohm_square"])
        key = setup, rho
        if key in coverage:
            rate = float(point.get("rate_hz_cm2", point.get("rate_Hz_cm2")))
            coverage[key].add(rate)
    return all(target in rates or (any(r < target for r in rates) and any(r > target for r in rates))
               for rates in coverage.values())


def latest_completed_runs(results_root, target_rate=HADES_RATE_HZ_CM2):
    """Select the latest completed campaigns with every required rate bracket."""
    target = float(target_rate)
    if not np.isfinite(target) or target <= 0:
        raise ValueError("reference rate must be finite and positive")
    found = {name: [] for name in PROPOSAL_IDS}
    for path in Path(results_root).glob("*/*/region_manifest.json"):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        proposal = manifest.get("proposal_id")
        if proposal in found and manifest.get("execution", {}).get("status") == "completed":
            found[proposal].append((manifest.get("created_utc", ""), str(path.parent), path.parent))
    selected = []
    for proposal in PROPOSAL_IDS:
        for _, _, run in sorted(found[proposal], reverse=True):
            if _has_reference_coverage(run, proposal, target):
                selected.append(run)
                break
        else:
            raise ValueError(f"no completed local campaign with reference-rate coverage for {proposal}; "
                             "pass explicit run directories")
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="*", help="baseline and extension raw run directories")
    parser.add_argument("--results-root", type=Path, default=Path("results"))
    parser.add_argument("--rate", type=float, default=HADES_RATE_HZ_CM2)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    runs = args.runs or latest_completed_runs(args.results_root, args.rate)
    profiles = []
    for run in runs:
        print(f"Reading raw profiles: {run}")
        profiles.extend(load_paint_profiles(run))
    output = args.output_dir or (runs[-1]/"analysis"/f"reference_rate_{args.rate:g}_Hz_cm2")
    print(write_reference_analysis(profiles, output, args.rate))


if __name__ == "__main__":
    main()
