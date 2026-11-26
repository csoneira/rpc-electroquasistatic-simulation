#!/usr/bin/env python3
"""Compare joint rate/resistance laws against the saved 63 paint profiles.

This is a descriptive model comparison. It does not make the different initial
conditions or terminal field-change diagnostics disappear.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


PAINT = {
    "resistive_paint_2d_hv_slice": "Resistive paint",
    "paint_silver_frame_2d_hv_slice": "End-pillar rail",
    "paint_silver_frame_cross_2d_hv_slice": "End + center-pillar rail",
}
RATE_MODELS = ("separable_power", "interaction_power", "quadratic_log", "scaled_hill")
ALPHA_MODELS = ("alpha_of_amplitude", "alpha_of_amplitude_and_resistance")


def read_data(analysis_dir: Path) -> tuple[dict, dict]:
    amplitudes = {}
    for rho_dir in sorted(analysis_dir.glob("fits_*_Mohm_per_square")):
        with (rho_dir / "potential_drop_amplitude_vs_rate.csv").open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                setup = row["setup_id"]
                if setup not in PAINT:
                    continue
                key = (setup, float(row["surface_resistivity_ohm_square"]), float(row["rate_Hz_cm2"]))
                amplitudes[key] = {
                    "A": float(row["independent_shape_amplitude_V"]),
                    "alpha": float(row["independent_hyperbolic_alpha"]),
                    "point_id": row["point_id"],
                }
    profile_groups: dict[tuple, list[dict]] = defaultdict(list)
    with (analysis_dir / "hv_electrode_potential_profiles_all_resistivities.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            setup = row["setup_id"]
            if setup not in PAINT:
                continue
            key = (setup, float(row["surface_resistivity_ohm_square"]), float(row["rate_Hz_cm2"]))
            profile_groups[key].append(row)
    profiles = {}
    for key, rows in profile_groups.items():
        rows.sort(key=lambda row: float(row["x_mm"]))
        x = np.asarray([float(row["x_mm"]) for row in rows])
        v = np.asarray([float(row["HV_electrode_potential_V"]) for row in rows])
        profiles[key] = {"u": (x - x[0]) / (x[-1] - x[0]), "x_mm": x, "V": v}
    if len(amplitudes) != 63 or len(profiles) != 63:
        raise ValueError(f"expected 63 profiles, got {len(amplitudes)} amplitudes and {len(profiles)} voltage profiles")
    return amplitudes, profiles


def _xy(keys: list[tuple], data: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rate = np.asarray([key[2] for key in keys], dtype=float)
    rho = np.asarray([key[1] for key in keys], dtype=float)
    amp = np.asarray([data[key]["A"] for key in keys], dtype=float)
    # Dimensionless log coordinates centered near the center of this scan.
    x = np.log10(rate)
    y = np.log10(rho / 5.0e6)
    return x, y, amp, np.log(amp)


def _linear_design(name: str, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    if name == "separable_power":
        return np.column_stack((np.ones_like(x), x, y))
    if name == "interaction_power":
        return np.column_stack((np.ones_like(x), x, y, x * y))
    if name == "quadratic_log":
        return np.column_stack((np.ones_like(x), x, y, x*x, x*y, y*y))
    raise ValueError(name)


def _fit_predict(name: str, train_keys: list[tuple], test_keys: list[tuple], data: dict) -> np.ndarray:
    tx, ty, _, tlog = _xy(train_keys, data)
    vx = np.log10(np.asarray([key[2] for key in test_keys], dtype=float))
    vy = np.log10(np.asarray([key[1] / 5.0e6 for key in test_keys], dtype=float))
    if name != "scaled_hill":
        design = _linear_design(name, tx, ty)
        beta, *_ = np.linalg.lstsq(design, tlog, rcond=None)
        return _linear_design(name, vx, vy) @ beta

    # Amax scales with sheet resistance; the half-response rate also scales
    # with resistance. The rate exponent is common to all resistance levels.
    rate = np.asarray([key[2] for key in train_keys], dtype=float)
    rho_ratio = np.asarray([key[1] / 5.0e6 for key in train_keys], dtype=float)

    p = _fit_hill_parameters(train_keys, data)
    return _log_hill(p, 10.0 ** vx, 10.0 ** vy)


def _log_hill(p: np.ndarray, rr: np.ndarray, rh: np.ndarray) -> np.ndarray:
    log_amax, q_amax, log_r50, q_r50, log_m = p
    m = np.exp(log_m)
    log_ratio = m * (np.log(rr) - (log_r50 + q_r50 * np.log(rh)))
    return log_amax + q_amax * np.log(rh) - np.logaddexp(0.0, -log_ratio)


def _fit_hill_parameters(keys: list[tuple], data: dict) -> np.ndarray:
    rate = np.asarray([key[2] for key in keys], dtype=float)
    rho_ratio = np.asarray([key[1] / 5.0e6 for key in keys], dtype=float)
    log_amp = np.log(np.asarray([data[key]["A"] for key in keys], dtype=float))
    max_log = float(np.max(log_amp))
    starts = [
        np.asarray([max_log + 0.05, 0.0, np.log(10.0), 0.0, 0.0]),
        np.asarray([max_log + 0.5, 1.0, np.log(100.0), 0.5, -0.2]),
        np.asarray([max_log + 1.0, 0.5, np.log(1000.0), -0.5, 0.2]),
    ]
    lower = np.asarray([max_log - 1e-7, -8.0, -14.0, -8.0, -2.0])
    upper = np.asarray([max_log + 12.0, 8.0, 14.0, 8.0, 2.0])
    fits = [least_squares(lambda p: _log_hill(p, rate, rho_ratio) - log_amp,
                          np.clip(start, lower + 1e-8, upper - 1e-8),
                          bounds=(lower, upper), max_nfev=10000)
            for start in starts]
    return min(fits, key=lambda fit: float(fit.fun @ fit.fun)).x


def _alpha_design(name: str, log_a: np.ndarray, logrho: np.ndarray) -> np.ndarray:
    if name == "alpha_of_amplitude":
        return np.column_stack((np.ones_like(log_a), log_a, log_a**2))
    if name == "alpha_of_amplitude_and_resistance":
        return np.column_stack((np.ones_like(log_a), log_a, log_a**2, logrho, log_a * logrho))
    raise ValueError(name)


def _fit_alpha(name: str, train_keys: list[tuple], test_keys: list[tuple], data: dict) -> np.ndarray:
    la = np.log10(np.asarray([data[key]["A"] for key in train_keys], dtype=float))
    lrho = np.log10(np.asarray([key[1] / 5.0e6 for key in train_keys], dtype=float))
    observed = np.asarray([data[key]["alpha"] for key in train_keys], dtype=float)
    beta, *_ = np.linalg.lstsq(_alpha_design(name, la, lrho), observed, rcond=None)
    va = np.log10(np.asarray([data[key]["A"] for key in test_keys], dtype=float))
    vrho = np.log10(np.asarray([key[1] / 5.0e6 for key in test_keys], dtype=float))
    return _alpha_design(name, va, vrho) @ beta


def _shape(setup: str, u: np.ndarray, alpha: float) -> np.ndarray:
    if setup == "resistive_paint_2d_hv_slice":
        return 1.0 - ((1.0 - u) / (1.0 + alpha * u)) ** 2
    if setup == "paint_silver_frame_2d_hv_slice":
        s = 4.0 * u * (1.0 - u)
    else:
        local = np.where(u <= 0.5, 2.0 * u, 2.0 * u - 1.0)
        s = 4.0 * local * (1.0 - local)
    return s * (1.0 + alpha) / (1.0 + alpha * s)


def _metric(row_errors: list[float]) -> tuple[float, float]:
    values = np.asarray(row_errors, dtype=float)
    return float(np.sqrt(np.mean(values**2))), float(np.median(np.abs(values)))


def analyze(analysis_dir: Path, out_dir: Path) -> tuple[Path, Path]:
    amplitude_data, profiles = read_data(analysis_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cv_amplitude = []
    cv_alpha = []
    cv_profile = []
    full_fit = []
    formulas = []
    full_models = {}
    all_rates = sorted({key[2] for key in amplitude_data})

    for setup in PAINT:
        keys = sorted([key for key in amplitude_data if key[0] == setup], key=lambda k: (k[2], k[1]))
        for model in RATE_MODELS:
            held_errors = []
            for held_rate in all_rates:
                train = [key for key in keys if key[2] != held_rate]
                test = [key for key in keys if key[2] == held_rate]
                pred = _fit_predict(model, train, test, amplitude_data)
                actual = np.log(np.asarray([amplitude_data[k]["A"] for k in test]))
                held_errors.extend((pred - actual).tolist())
            rmse, med = _metric(held_errors)
            cv_amplitude.append({"setup_id": setup, "model": model,
                                 "leave_one_rate_out_log_rmse": rmse,
                                 "median_abs_log_error": med, "n": len(keys)})

        for model in ALPHA_MODELS:
            held_errors = []
            for held_rate in all_rates:
                train = [key for key in keys if key[2] != held_rate]
                test = [key for key in keys if key[2] == held_rate]
                pred = _fit_alpha(model, train, test, amplitude_data)
                actual = np.asarray([amplitude_data[k]["alpha"] for k in test])
                held_errors.extend((pred - actual).tolist())
            rmse, med = _metric(held_errors)
            cv_alpha.append({"setup_id": setup, "model": model,
                             "leave_one_rate_out_alpha_rmse": rmse,
                             "median_abs_alpha_error": med, "n": len(keys)})

        best_a = min([row for row in cv_amplitude if row["setup_id"] == setup],
                     key=lambda row: row["leave_one_rate_out_log_rmse"])["model"]
        best_alpha = min([row for row in cv_alpha if row["setup_id"] == setup],
                         key=lambda row: row["leave_one_rate_out_alpha_rmse"])["model"]
        amp_log_pred = _fit_predict(best_a, keys, keys, amplitude_data)
        amp_pred = np.exp(amp_log_pred)
        # Alpha mapping is trained on all points using observed fitted A; at
        # prediction it receives model-estimated A and the known sheet rho.
        la = np.log10(np.asarray([amplitude_data[k]["A"] for k in keys]))
        lr = np.log10(np.asarray([k[1] / 5.0e6 for k in keys]))
        al = np.asarray([amplitude_data[k]["alpha"] for k in keys])
        beta, *_ = np.linalg.lstsq(_alpha_design(best_alpha, la, lr), al, rcond=None)
        alpha_pred = _alpha_design(best_alpha, np.log10(amp_pred), lr) @ beta
        full_models[setup] = (best_a, best_alpha)
        if best_a == "scaled_hill":
            hill = _fit_hill_parameters(keys, amplitude_data)
            formulas.append({
                "setup_id": setup, "amplitude_model": best_a, "shape_model": best_alpha,
                "Amax0_V": float(np.exp(hill[0])), "Amax_resistance_exponent": float(hill[1]),
                "R50_at_5M_Hz_cm2": float(np.exp(hill[2])), "R50_resistance_exponent": float(hill[3]),
                "Hill_exponent": float(np.exp(hill[4])),
                "alpha_c0": float(beta[0]), "alpha_c1_logA": float(beta[1]),
                "alpha_c2_logA2": float(beta[2]),
                "alpha_c3_logrho": float(beta[3]) if len(beta) > 3 else 0.0,
                "alpha_c4_logA_logrho": float(beta[4]) if len(beta) > 4 else 0.0,
            })
        for key, predicted_A, predicted_alpha in zip(keys, amp_pred, alpha_pred):
            item = profiles[key]
            loss = float(np.max(item["V"]) - np.min(item["V"]))
            pred_loss = predicted_A * _shape(setup, item["u"], float(predicted_alpha))
            obs_loss = np.max(item["V"]) - item["V"]
            rmse = float(np.sqrt(np.mean((obs_loss - pred_loss) ** 2)))
            cv_profile.append({
                "setup_id": setup, "rate_Hz_cm2": key[2],
                "surface_resistivity_ohm_square": key[1],
                "amplitude_model": best_a, "alpha_model": best_alpha,
                "predicted_amplitude_V": float(predicted_A),
                "predicted_alpha": float(predicted_alpha),
                "observed_fit_amplitude_V": amplitude_data[key]["A"],
                "observed_fit_alpha": amplitude_data[key]["alpha"],
                "profile_rmse_V": rmse,
                "profile_normalized_rmse": rmse / max(loss, 1e-9),
            })

        # Hold out the seeded 5 MΩ/sq baseline. Fit only the two default-start
        # resistance choices, then predict the middle resistance profiles.
        train = [key for key in keys if key[1] != 5.0e6]
        test = [key for key in keys if key[1] == 5.0e6]
        pred = _fit_predict(best_a, train, test, amplitude_data)
        observed = np.log(np.asarray([amplitude_data[k]["A"] for k in test]))
        rmse, med = _metric((pred - observed).tolist())
        # Also check the joint profile formula at the seeded middle resistance.
        train_la = np.log10(np.asarray([amplitude_data[k]["A"] for k in train]))
        train_lr = np.log10(np.asarray([k[1] / 5.0e6 for k in train]))
        train_alpha = np.asarray([amplitude_data[k]["alpha"] for k in train])
        alpha_beta, *_ = np.linalg.lstsq(
            _alpha_design(best_alpha, train_la, train_lr), train_alpha, rcond=None
        )
        predicted_a = np.exp(pred)
        test_lr = np.log10(np.asarray([k[1] / 5.0e6 for k in test]))
        predicted_alpha = _alpha_design(best_alpha, np.log10(predicted_a), test_lr) @ alpha_beta
        held_profile_errors = []
        held_alpha_errors = []
        for key, a_hat, alpha_hat in zip(test, predicted_a, predicted_alpha):
            item = profiles[key]
            observed_loss = np.max(item["V"]) - item["V"]
            predicted_loss = a_hat * _shape(setup, item["u"], float(alpha_hat))
            error = float(np.sqrt(np.mean((observed_loss - predicted_loss) ** 2)))
            span = float(np.ptp(item["V"]))
            held_profile_errors.append(error / max(span, 1e-9))
            held_alpha_errors.append(float(alpha_hat - amplitude_data[key]["alpha"]))
        full_fit.append({"setup_id": setup, "selected_amplitude_model": best_a,
                         "selected_alpha_model": best_alpha,
                         "held_out_5M_log_amplitude_rmse_from_1M_and_100M": rmse,
                         "held_out_5M_median_abs_log_amplitude_error": med,
                         "held_out_5M_alpha_rmse": float(np.sqrt(np.mean(np.square(held_alpha_errors)))),
                         "held_out_5M_median_profile_normalized_rmse": float(np.median(held_profile_errors))})

    def write_csv(path: Path, rows: list[dict]) -> None:
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    amp_path = out_dir / "joint_amplitude_model_cv.csv"
    alpha_path = out_dir / "joint_shape_model_cv.csv"
    profile_path = out_dir / "joint_profile_predictions.csv"
    held_path = out_dir / "held_out_5M_prediction.csv"
    formula_path = out_dir / "joint_best_formula_coefficients.csv"
    write_csv(amp_path, cv_amplitude)
    write_csv(alpha_path, cv_alpha)
    write_csv(profile_path, cv_profile)
    write_csv(held_path, full_fit)
    write_csv(formula_path, formulas)

    report = [
        "# Joint irradiation-rate and sheet-resistance model comparison",
        "",
        "The analysis uses the independent rational fit (A, alpha) for each saved profile. It tests A laws in log space, then predicts the full profile using the layout-specific rational shape. Cross-validation leaves out all three resistance values at one irradiation rate; it evaluates rate interpolation but does not validate unseen resistivity levels.",
        "",
        "The candidate amplitude laws are: (1) separable power `A = K R^p (rho/5M)^q`; (2) power with a log-rate × log-resistance interaction; (3) a quadratic response in both log variables; and (4) a Hill law with resistance-scaled plateau and half-rate.",
        "",
        "## Leave-one-rate-out amplitude prediction",
        "",
        "| Layout | Model | Log RMSE | Median absolute log error |",
        "|---|---|---:|---:|",
    ]
    for setup in PAINT:
        rows = sorted([r for r in cv_amplitude if r["setup_id"] == setup],
                      key=lambda r: r["leave_one_rate_out_log_rmse"])
        for row in rows:
            report.append(f"| {PAINT[setup]} | {row['model']} | {row['leave_one_rate_out_log_rmse']:.4f} | {row['median_abs_log_error']:.4f} |")
    report.extend([
        "",
        "## Rate held-out prediction of shape parameter",
        "",
        "| Layout | Model | Alpha RMSE | Median absolute alpha error |",
        "|---|---|---:|---:|",
    ])
    for setup in PAINT:
        rows = sorted([r for r in cv_alpha if r["setup_id"] == setup],
                      key=lambda r: r["leave_one_rate_out_alpha_rmse"])
        for row in rows:
            report.append(f"| {PAINT[setup]} | {row['model']} | {row['leave_one_rate_out_alpha_rmse']:.4f} | {row['median_abs_alpha_error']:.4f} |")
    report.extend([
        "",
        "## Full-profile results and middle-resistance check",
        "",
        "The chosen amplitude and alpha forms are the lowest leave-one-rate-out errors per layout. The profile error below is normalized by the measured profile span; it is especially sensitive to near-flat low-rate profiles. The 5 MΩ/sq check trains on the two model-default resistance series and predicts the 5 MΩ/sq seeded series.",
        "",
        "| Layout | Amplitude model | Shape model | Median profile normalized RMSE | 90th percentile | 5 MΩ/sq held-out log-A RMSE | 5 MΩ/sq held-out alpha RMSE | 5 MΩ/sq profile normalized RMSE |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ])
    for setup in PAINT:
        rows = [r for r in cv_profile if r["setup_id"] == setup]
        held = next(r for r in full_fit if r["setup_id"] == setup)
        report.append(
            f"| {PAINT[setup]} | {held['selected_amplitude_model']} | {held['selected_alpha_model']} | "
            f"{np.median([r['profile_normalized_rmse'] for r in rows]):.4f} | "
            f"{np.percentile([r['profile_normalized_rmse'] for r in rows], 90):.4f} | "
            f"{held['held_out_5M_log_amplitude_rmse_from_1M_and_100M']:.4f} | "
            f"{held['held_out_5M_alpha_rmse']:.4f} | "
            f"{held['held_out_5M_median_profile_normalized_rmse']:.4f} |"
        )
    report.extend([
        "",
        "## Lowest-rate-held-out formula coefficients",
        "",
        "For layouts selecting `scaled_hill`, the candidate is `A = Amax0 (rho/5M)^q / [1 + (R50_0 (rho/5M)^s / R)^m]`. The shape relation is `alpha = c0 + c1 z + c2 z² + c3 w + c4 z w`, where `z=log10(A/V)` and `w=log10(rho/5M)`. The fitted coefficients below use all 21 points per layout; the preceding CV scores are the more appropriate model-selection evidence.",
        "",
        "| Layout | Amax0 [V] | q | R50_0 [Hz/cm²] | s | m | c0 | c1 | c2 | c3 | c4 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in formulas:
        report.append(
            f"| {PAINT[row['setup_id']]} | {row['Amax0_V']:.5g} | {row['Amax_resistance_exponent']:.4f} | "
            f"{row['R50_at_5M_Hz_cm2']:.5g} | {row['R50_resistance_exponent']:.4f} | "
            f"{row['Hill_exponent']:.4f} | {row['alpha_c0']:.4f} | {row['alpha_c1_logA']:.4f} | "
            f"{row['alpha_c2_logA2']:.4f} | {row['alpha_c3_logrho']:.4f} | "
            f"{row['alpha_c4_logA_logrho']:.4f} |"
        )
    report.extend([
        "",
        "The 5 MΩ/sq check is not a clean interpolation validation: those points were warm-started from a prior 5 MΩ/sq final state, whereas 1 and 100 MΩ/sq began from the model default. Terminal field-change diagnostics also differ, with the largest observed maximum at 100 MΩ/sq. Thus the selected law is descriptive of these saved runs and should not be called an equilibrium resistivity law.",
        "",
        "Files: `joint_amplitude_model_cv.csv`, `joint_shape_model_cv.csv`, `joint_profile_predictions.csv`, `held_out_5M_prediction.csv`, and `joint_best_formula_coefficients.csv`.",
    ])
    report_path = out_dir / "joint_rate_resistivity_comprehensive_review.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    return report_path, profile_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis_dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    output = args.output_dir or args.analysis_dir
    report, profiles = analyze(args.analysis_dir.resolve(), output.resolve())
    print(report)
    print(profiles)


if __name__ == "__main__":
    main()
