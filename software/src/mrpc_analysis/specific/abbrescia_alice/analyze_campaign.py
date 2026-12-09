from __future__ import annotations

"""Compare persisted Abbrescia campaign states with digitized ALICE data."""

import csv
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from mrpc_analysis.shared.external_data import load_experimental_dataset
from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension, require_ordinary_history


SOURCE = "abbrescia_et_al_2024_epjc_84_300"
ACTIVE_AREA_CM2 = 2500.0
TOTAL_ELECTRODE_RESISTANCE_OHM = 1.0e7
DOSE_FOR_ABS_UGY_H = {"10": 510.2040816326532, "2.2": 2069.515306122449}
SNAPSHOT_TIME_S = 999.0


def _dataset(name: str) -> pd.DataFrame:
    return load_experimental_dataset(SOURCE, name).data.copy()


def _logistic(voltage: np.ndarray, plateau: float, midpoint: float, width: float):
    scaled = np.clip((voltage - midpoint) / width, -80.0, 80.0)
    return plateau / (1.0 + np.exp(-scaled))


def _measured_evidence() -> tuple[dict[str, dict[str, float]], dict[str, dict[str, np.ndarray]]]:
    efficiency = _dataset("fig12_efficiency")
    raw_current = _dataset("fig12_current_raw")
    calibration = _dataset("fig12_current_axis_calibration")
    rates = _dataset("fig14_gamma_rate_vs_dose")

    slope, intercept = np.polyfit(
        calibration["current_axis_raw"].to_numpy(float),
        calibration["current_density_uA_cm2"].to_numpy(float),
        1,
    )
    current = raw_current.copy()
    current["current_density_uA_cm2"] = (
        slope * current["current_axis_raw"].to_numpy(float) + intercept
    )

    points = {}
    response_curves = {}
    for abs_setting, dose in DOSE_FOR_ABS_UGY_H.items():
        curve = efficiency[efficiency.abs_setting == abs_setting].sort_values("HV_gas_V")
        voltage = curve["HV_gas_V"].to_numpy(float)
        observed_efficiency = curve["efficiency_percent"].to_numpy(float)
        initial = [min(100.0, float(np.max(observed_efficiency)) + 1.0), float(np.median(voltage)), 130.0]
        bounds = (
            [80.0, float(np.min(voltage)) - 1000.0, 10.0],
            [101.0, float(np.max(voltage)) + 1000.0, 1200.0],
        )
        parameters, _ = curve_fit(
            _logistic, voltage, observed_efficiency,
            p0=initial, bounds=bounds, maxfev=100_000,
        )
        plateau, midpoint, width = map(float, parameters)
        knee_voltage = midpoint + width * np.log(0.95 / 0.05)

        def current_at(setting: str) -> float:
            subset = current[current.abs_setting == setting].sort_values("HV_gas_V")
            x = subset["HV_gas_V"].to_numpy(float)
            y = subset["current_density_uA_cm2"].to_numpy(float)
            if not x.min() <= knee_voltage <= x.max():
                raise ValueError(
                    f"fitted ABS={abs_setting} knee {knee_voltage:.1f} V is outside "
                    f"the digitized current range for ABS={setting}"
                )
            return float(np.interp(knee_voltage, x, y))

        total_current_density = current_at(abs_setting)
        dark_current_density = current_at("0")
        gamma_current_density = total_current_density - dark_current_density
        rate_index = int(np.argmin(np.abs(rates.dose_uGy_h.to_numpy(float) - dose)))
        rate_row = rates.iloc[rate_index]
        if abs(float(rate_row.dose_uGy_h) - dose) > 5.0:
            raise ValueError(f"no measured Fig. 14 gamma rate near ABS={abs_setting}")
        gamma_rate = float(rate_row.gamma_cluster_rate_Hz_cm2)
        charge_pC = gamma_current_density * 1.0e6 / gamma_rate
        source_voltage = knee_voltage + (
            gamma_current_density * 1.0e-6 * ACTIVE_AREA_CM2
            * TOTAL_ELECTRODE_RESISTANCE_OHM
        )
        points[abs_setting] = {
            "dose_uGy_h": float(dose),
            "gamma_rate_Hz_cm2": gamma_rate,
            "HV_gas_knee_V": float(knee_voltage),
            "gamma_current_density_uA_cm2": float(gamma_current_density),
            "inferred_q_gamma_pC": float(charge_pC),
            "source_voltage_from_gamma_drop_V": float(source_voltage),
            "efficiency_plateau_percent": plateau,
        }

        measured_curve = current[current.abs_setting == abs_setting].sort_values("HV_gas_V")
        irradiated_voltage = measured_curve["HV_gas_V"].to_numpy(float)
        dark = current[current.abs_setting == "0"].sort_values("HV_gas_V")
        dark_voltage = dark["HV_gas_V"].to_numpy(float)
        # Subtract the two interpolants only on their common measured support.
        # Their difference is piecewise linear on the union of both knot sets,
        # not just the irradiated samples. This also preserves the fitted knee
        # reconstruction when interpolating in source-voltage coordinates.
        lower = max(irradiated_voltage[0], dark_voltage[0])
        upper = min(irradiated_voltage[-1], dark_voltage[-1])
        if lower >= upper:
            raise ValueError(f"no common current-curve support for ABS={abs_setting}")
        gas_voltage = np.union1d(irradiated_voltage, dark_voltage)
        gas_voltage = gas_voltage[(gas_voltage >= lower) & (gas_voltage <= upper)]
        total_density = np.interp(
            gas_voltage, irradiated_voltage,
            measured_curve["current_density_uA_cm2"].to_numpy(float),
        )
        dark_density = np.interp(
            gas_voltage, dark_voltage,
            dark["current_density_uA_cm2"].to_numpy(float),
        )
        gamma_density = total_density - dark_density
        source_voltage = gas_voltage + (
            gamma_density * 1.0e-6 * ACTIVE_AREA_CM2 * TOTAL_ELECTRODE_RESISTANCE_OHM
        )
        if np.any(np.diff(source_voltage) <= 0):
            raise ValueError(f"nonmonotone reconstructed source voltage for ABS={abs_setting}")
        response_curves[abs_setting] = {
            "source_voltage_V": source_voltage,
            "HV_gas_V": gas_voltage,
            "gamma_current_density_uA_cm2": gamma_density,
            "inferred_q_gamma_pC": gamma_density * 1.0e6 / points[abs_setting]["gamma_rate_Hz_cm2"],
        }
    return points, response_curves


def _table_charge_pC(proposal_id: str) -> float:
    root = Path(__file__).resolve().parents[5]
    proposal = json.loads(
        (root / "configs/specific/proposals" / proposal_id / "proposal.json").read_text(encoding="utf-8")
    )
    closure_id = str(proposal["fixed"]["deposited_charge_model"])
    catalog = json.loads((root / "configs/shared/charge_closures/catalog.json").read_text())
    table_name = catalog["charge_closures"][closure_id]["table_file"]
    table = np.genfromtxt(root / "configs/shared/charge_closures" / table_name, delimiter=",", names=True)
    values = np.asarray(table["q_pC_per_gap"], dtype=float)
    if values.size == 0 or not np.allclose(values, values[0], rtol=0.0, atol=1e-12):
        raise ValueError("Abbrescia analysis expects its declared q(E,P,g) table to be constant")
    return float(values[0])


def _gap_voltage_map(
    point_directory: Path, snapshot_time_s: float
) -> tuple[np.ndarray, np.ndarray | None, np.ndarray, float, float]:
    manifest = json.loads((point_directory / "manifest.json").read_text(encoding="utf-8"))
    require_ordinary_history(point_directory, manifest)
    cfg = manifest["point"]["cfg"]
    dimension = str(manifest["point"]["dimension"]).upper()
    with np.load(point_directory / "final_state.npz", allow_pickle=False) as state:
        x = np.asarray(state["x_nodes_m"], dtype=float)
        z = np.asarray(state["z_nodes_m"], dtype=float)
        y = np.asarray(state["y_nodes_m"], dtype=float) if dimension == "3D" else None
    with np.load(point_directory / "snapshots.npz", allow_pickle=False) as snapshots:
        times = np.asarray(snapshots["time_s"], dtype=float)
        index = np.flatnonzero(np.isclose(times, snapshot_time_s, rtol=0.0, atol=1e-12))
        if len(index) != 1:
            raise ValueError(f"{point_directory.name} has no unique snapshot at {snapshot_time_s:g} s")
        potential = np.asarray(snapshots["potential_V"][int(index[0])], dtype=float)

    geometry = cfg["geometry"]
    world = cfg.get("world", {})
    x0 = float(world.get("detector_origin_x_mm", 0.0)) * 1e-3
    x1 = x0 + float(geometry["domain_mm"]) * 1e-3
    z0 = float(world.get("detector_origin_z_mm", 0.0)) * 1e-3
    lower_z = z0 + float(geometry["glass_thickness_mm"]) * 1e-3
    upper_z = lower_z + float(geometry["gap_mm"]) * 1e-3
    lower_index = int(np.argmin(np.abs(z - lower_z)))
    upper_index = int(np.argmin(np.abs(z - upper_z)))
    if abs(z[lower_index] - lower_z) > 1e-10 or abs(z[upper_index] - upper_z) > 1e-10:
        raise ValueError(f"gap interfaces are not represented by mesh nodes for {point_directory.name}")
    x_mask = (x >= x0 - 1e-12) & (x <= x1 + 1e-12)
    if not np.any(x_mask):
        raise ValueError("detector footprint contains no stored x nodes")

    if dimension == "2D":
        grid = potential.reshape(len(z), len(x))
        voltage_map = np.abs(grid[upper_index, x_mask] - grid[lower_index, x_mask])
        detector_y = None
    elif dimension == "3D":
        if y is None:
            raise ValueError("3D stored point has no y mesh")
        grid = potential.reshape(len(z), len(y), len(x))
        y_half = 0.5 * float(geometry.get("domain_y_mm", geometry["domain_mm"])) * 1e-3
        y_mask = (y >= -y_half - 1e-12) & (y <= y_half + 1e-12)
        voltage_map = np.abs(
            grid[upper_index][y_mask][:, x_mask]
            - grid[lower_index][y_mask][:, x_mask]
        )
        detector_y = y[y_mask]
    else:
        raise ValueError(f"unsupported computational dimension {dimension!r}")
    return x[x_mask], detector_y, voltage_map, float(geometry["gap_mm"]) * 1e-3, 0.5 * (x0 + x1)


def _weighted_detector_mean(x: np.ndarray, y: np.ndarray | None, values: np.ndarray) -> float:
    """Area-weight a nodal gap-voltage map over the detector footprint."""
    x_weights = np.empty_like(x)
    x_weights[0] = 0.5 * (x[1] - x[0])
    x_weights[-1] = 0.5 * (x[-1] - x[-2])
    x_weights[1:-1] = 0.5 * (x[2:] - x[:-2])
    if values.ndim == 1:
        return float(np.sum(values * x_weights) / np.sum(x_weights))
    if y is None:
        raise ValueError("3D gap-voltage map requires y coordinates")
    y_weights = np.empty_like(y)
    y_weights[0] = 0.5 * (y[1] - y[0])
    y_weights[-1] = 0.5 * (y[-1] - y[-2])
    y_weights[1:-1] = 0.5 * (y[2:] - y[:-2])
    weights = y_weights[:, None] * x_weights[None, :]
    return float(np.sum(values * weights) / np.sum(weights))


def analyze(run_directory: Path, dimension: str) -> Path:
    run_directory = run_directory.resolve()
    region = json.loads((run_directory / "region_manifest.json").read_text(encoding="utf-8"))
    selected = fixed_experiment_ids_for_dimension(run_directory, dimension)
    measured, response_curves = _measured_evidence()
    proposal_id = str(region.get("proposal_id", "abbrescia_alice"))
    q_table = _table_charge_pC(proposal_id)
    data_root = run_directory / "analysis" / "abbrescia_comparison" / dimension.lower()
    data_root.mkdir(parents=True, exist_ok=True)

    rows = []
    for point_id, parameters in region["fixed_experiment_parameters"].items():
        if point_id not in selected:
            continue
        point_directory = run_directory / "points" / point_id
        point_manifest = json.loads((point_directory / "manifest.json").read_text(encoding="utf-8"))
        if not point_manifest["execution"]["completed"]:
            continue
        x, y, gap_voltage, gap_m, center_x = _gap_voltage_map(point_directory, SNAPSHOT_TIME_S)
        flux = float(parameters["rate_Hz_cm2"])
        source_voltage = float(parameters["voltage_per_gap_V"])
        matched_setting = min(
            measured,
            key=lambda setting: abs(measured[setting]["gamma_rate_Hz_cm2"] - flux),
        )
        match = measured[matched_setting]
        if abs(match["gamma_rate_Hz_cm2"] - flux) > max(1e-8, 1e-6 * flux):
            raise ValueError(
                f"no digitized Abbrescia operating point matches proposal rate {flux:g} Hz/cm²"
            )
        response = response_curves[matched_setting]
        supported = response["source_voltage_V"][0] <= source_voltage <= response["source_voltage_V"][-1]
        # A simulation can be valid outside the measured response support.
        # Retain its observables, but leave the measurement comparison blank.
        measured_gas_at_source = measured_current_at_source = measured_q_at_source = None
        if supported:
            measured_gas_at_source = float(np.interp(
                source_voltage, response["source_voltage_V"], response["HV_gas_V"]
            ))
            measured_current_at_source = float(np.interp(
                source_voltage, response["source_voltage_V"], response["gamma_current_density_uA_cm2"]
            ))
            measured_q_at_source = float(np.interp(
                source_voltage, response["source_voltage_V"], response["inferred_q_gamma_pC"]
            ))
        # The footprint average is the detector-scale observable; the center sample
        # is retained to show the local response of the finite geometry.
        mean_gap_voltage = _weighted_detector_mean(x, y, gap_voltage)
        if dimension == "2D":
            center_index = int(np.argmin(np.abs(x - center_x)))
            center_gap_voltage = float(gap_voltage[center_index])
        else:
            center_index = int(np.argmin(np.abs(x - center_x)))
            center_gap_voltage = float(np.mean(gap_voltage[:, center_index]))
        predicted_current_uA_cm2 = flux * q_table * 1e-6
        rows.append({
            "point_id": point_id,
            "dimension": dimension,
            "rate_Hz_cm2": flux,
            "source_voltage_V": source_voltage,
            "snapshot_time_s": SNAPSHOT_TIME_S,
            "elapsed_irradiation_time_s": SNAPSHOT_TIME_S - 100.0,
            "gap_voltage_mean_over_detector_V": mean_gap_voltage,
            "gap_voltage_center_V": center_gap_voltage,
            "mean_gap_field_kV_cm": mean_gap_voltage / gap_m / 1e5,
            "measured_abs_setting": matched_setting,
            "measured_gamma_rate_Hz_cm2": match["gamma_rate_Hz_cm2"],
            "measured_HV_gas_at_source_voltage_V": measured_gas_at_source,
            "gap_voltage_residual_to_measured_curve_V": (
                mean_gap_voltage - measured_gas_at_source if supported else None
            ),
            "model_q_table_pC": q_table,
            "model_gamma_current_density_uA_cm2": predicted_current_uA_cm2,
            "measured_gamma_current_density_uA_cm2": measured_current_at_source,
            "measured_inferred_q_gamma_pC": measured_q_at_source,
            "measurement_comparison_status": "within_support" if supported else "outside_common_current_support",
        })

    if not rows:
        raise RuntimeError(f"no completed {dimension} fixed experiments found in {run_directory}")
    csv_path = data_root / "simulation_measurement_comparison.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    for abs_setting, response in response_curves.items():
        ax.plot(
            response["source_voltage_V"], response["HV_gas_V"],
            color="0.55", linestyle="--", linewidth=1.2,
            label=f"Abbrescia current curve, ABS={abs_setting}",
        )
    for rate in sorted({row["rate_Hz_cm2"] for row in rows}):
        subset = sorted((row for row in rows if row["rate_Hz_cm2"] == rate), key=lambda row: row["source_voltage_V"])
        ax.plot(
            [row["source_voltage_V"] for row in subset],
            [row["gap_voltage_mean_over_detector_V"] for row in subset],
            marker="o", label=f"EQS, {rate:g} Hz/cm²",
        )
    for abs_setting, reference in measured.items():
        ax.scatter(
            [reference["source_voltage_from_gamma_drop_V"]],
            [reference["HV_gas_knee_V"]], marker="*", s=150,
            label=f"Abbrescia ABS={abs_setting}", zorder=5,
        )
    ax.set_xlabel("Applied source voltage [V]")
    ax.set_ylabel("Mean gap voltage at 999 s [V]")
    ax.set_title(f"Abbrescia ALICE STD comparison ({dimension})")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(data_root / "gap_voltage_comparison.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    settings = list(measured)
    ax.scatter(
        [measured[s]["gamma_rate_Hz_cm2"] for s in settings],
        [measured[s]["inferred_q_gamma_pC"] for s in settings],
        s=65, label="Digitized current and Fig. 14 rate",
    )
    ax.axhline(q_table, color="black", linestyle="--", label=f"Configured table q = {q_table:.2f} pC")
    for setting in settings:
        row = measured[setting]
        ax.annotate(f"ABS={setting}", (row["gamma_rate_Hz_cm2"], row["inferred_q_gamma_pC"]), xytext=(5, 5), textcoords="offset points")
    ax.set_xlabel("Gamma-cluster rate [Hz/cm²]")
    ax.set_ylabel("Inferred deposited charge [pC/cluster]")
    ax.set_title("Abbrescia closure: anchor and independent-rate cross-check")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(data_root / "charge_closure_measurement_check.png", dpi=180)
    plt.close(fig)

    summary = {
        "proposal_id": proposal_id,
        "dimension": dimension,
        "snapshot_time_s": SNAPSHOT_TIME_S,
        "elapsed_irradiation_time_s": SNAPSHOT_TIME_S - 100.0,
        "simulation_points": len(rows),
        "measurement_comparison_points": sum(
            row["measurement_comparison_status"] == "within_support" for row in rows
        ),
        "configured_constant_q_pC": q_table,
        "measured_operating_points": measured,
        "interpretation": (
            "The gap-voltage plot compares the persisted EQS state with the digitized "
            "measured knee points and response reconstructed only over common irradiated "
            "and dark-current measurement support. Comparisons outside that interval "
            "are blank in the CSV; simulated observables are retained. The charge plot shows that the configured constant "
            "closure is anchored at ABS=10 and tests its transfer to ABS=2.2. The "
            "simulation point is the finite-time state at 999 s, 899 s after flux "
            "turn-on begins; this analysis does not claim that it has reached equilibrium."
        ),
    }
    if proposal_id == "abbrescia_alice_direct_electrode":
        summary["elapsed_full_flux_time_s"] = SNAPSHOT_TIME_S - 110.0
        summary["interpretation"] += (
            " For the direct-electrode diagnostic, flux ramps from 100 to 110 s; "
            "the snapshot is 889 s after full flux. Switching times are assumed, not measured."
        )
    (data_root / "comparison_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Abbrescia {dimension} comparison: {csv_path}")
    return data_root


def main(dimension: str) -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: analyze_<dimension>.py PROPOSAL_RUN_DIRECTORY")
    analyze(Path(sys.argv[1]), dimension)
