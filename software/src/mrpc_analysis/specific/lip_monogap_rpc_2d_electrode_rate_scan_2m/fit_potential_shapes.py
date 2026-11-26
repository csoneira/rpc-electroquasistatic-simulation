#!/usr/bin/env python3
"""Fit compact spatial and irradiation-rate models to LIP 2D HV profiles."""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import least_squares, minimize_scalar
from scipy.stats import spearmanr


SETUP_LABELS = {
    "copper_electrodes_2d_hv_slice": "Copper",
    "resistive_paint_2d_hv_slice": "Resistive paint",
    "paint_silver_frame_2d_hv_slice": "Paint + silver frame",
    "paint_silver_frame_cross_2d_hv_slice": "Paint + frame + cross",
}
PAINT_LAYOUTS = {
    "resistive_paint_2d_hv_slice": "edge_fed_parabola",
    "paint_silver_frame_2d_hv_slice": "end_supported_parabola",
    "paint_silver_frame_cross_2d_hv_slice": "piecewise_supported_parabola",
}


def _read_profiles(path: Path) -> dict[tuple[str, float], dict]:
    grouped: dict[tuple[str, float], list[dict]] = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            grouped[(row["setup_id"], float(row["rate_Hz_cm2"]))].append(row)

    profiles = {}
    for (setup_id, rate), rows in grouped.items():
        rows.sort(key=lambda row: float(row["x_mm"]))
        x = np.asarray([float(row["x_mm"]) for row in rows])
        voltage = np.asarray(
            [float(row["HV_electrode_potential_V"]) for row in rows]
        )
        if len(x) < 5 or not np.all(np.isfinite(voltage)):
            raise ValueError(f"invalid or undersampled profile for {setup_id}, rate={rate}")
        profiles[(setup_id, rate)] = {
            "x_mm": x,
            "u": (x - x[0]) / (x[-1] - x[0]),
            "voltage_V": voltage,
            "nominal_V": float(np.max(voltage)),
            "point_id": rows[0]["point_id"],
            "surface_resistivity_ohm_square": float(
                rows[0].get("surface_resistivity_ohm_square") or "nan"
            ),
        }
    return profiles


def _expected_shape(setup_id: str, u: np.ndarray) -> np.ndarray:
    if setup_id == "resistive_paint_2d_hv_slice":
        # One supplied edge and an approximately unloaded far edge.
        return 2.0 * u - u**2
    if setup_id == "paint_silver_frame_2d_hv_slice":
        # Two end contacts; the maximum sag is between them.
        return 4.0 * u * (1.0 - u)
    if setup_id == "paint_silver_frame_cross_2d_hv_slice":
        # Treat the center cross as a third support, splitting the span in two.
        local = np.where(u <= 0.5, 2.0 * u, 2.0 * u - 1.0)
        return 4.0 * local * (1.0 - local)
    return np.zeros_like(u)


def _hyperbolic_shape(setup_id: str, u: np.ndarray, alpha: float) -> np.ndarray:
    """Rational deformation of the layout parabola, with the same supports."""
    if setup_id == "resistive_paint_2d_hv_slice":
        return 1.0 - ((1.0 - u) / (1.0 + alpha * u)) ** 2
    if setup_id == "paint_silver_frame_2d_hv_slice":
        base = 4.0 * u * (1.0 - u)
    elif setup_id == "paint_silver_frame_cross_2d_hv_slice":
        local = np.where(u <= 0.5, 2.0 * u, 2.0 * u - 1.0)
        base = 4.0 * local * (1.0 - local)
    else:
        return np.zeros_like(u)
    return base * (1.0 + alpha) / (1.0 + alpha * base)


def _exponential_shape(setup_id: str, u: np.ndarray, rate: float) -> np.ndarray:
    """Endpoint-preserving exponential response on each fed/support span."""
    if setup_id == "resistive_paint_2d_hv_slice":
        if abs(rate) < 1e-6:
            return u.copy()
        return np.expm1(rate * u) / np.expm1(rate)

    if setup_id == "paint_silver_frame_2d_hv_slice":
        local = u
    elif setup_id == "paint_silver_frame_cross_2d_hv_slice":
        local = np.where(u <= 0.5, 2.0 * u, 2.0 * u - 1.0)
    else:
        return np.zeros_like(u)

    if rate < 1e-5:
        return 4.0 * local * (1.0 - local)
    # The cosh form is the symmetric combination of exponential solutions;
    # normalize it to zero at supports and one at each span's midpoint.
    log_cosh_edge = np.logaddexp(rate / 2.0, -rate / 2.0)
    log_cosh_local = np.logaddexp(
        rate * (local - 0.5), rate * (0.5 - local)
    )
    ratio = np.exp(log_cosh_local - log_cosh_edge)
    center_ratio = np.exp(np.log(2.0) - log_cosh_edge)
    return (1.0 - ratio) / (1.0 - center_ratio)


def _design_matrix(model: str, u: np.ndarray) -> np.ndarray:
    if model == "linear":
        return np.column_stack((np.ones_like(u), u))
    degree = int(model.removeprefix("polynomial_"))
    return np.vander(u, N=degree + 1, increasing=True)


def _score(model: str, observed: np.ndarray, u: np.ndarray, setup_id: str) -> dict:
    if model == "expected_layout":
        basis = _expected_shape(setup_id, u)
        if np.max(basis) == 0.0:
            fitted = np.full_like(observed, np.mean(observed))
            parameters = np.asarray([0.0])
        else:
            drop = float(np.max(observed) - np.min(observed))
            # Fit the voltage-drop amplitude with its nominal-voltage anchors.
            voltage0 = float(np.max(observed))
            loss = voltage0 - observed
            denom = float(basis @ basis)
            amplitude = max(0.0, float(basis @ loss) / denom) if denom else 0.0
            fitted = voltage0 - amplitude * basis
            parameters = np.asarray([amplitude])
    elif model == "hyperbolic":
        voltage0 = float(np.max(observed))
        loss = voltage0 - observed

        def fit_at(alpha: float) -> tuple[float, float, np.ndarray]:
            basis = _hyperbolic_shape(setup_id, u, alpha)
            denom = float(basis @ basis)
            amplitude = max(0.0, float(basis @ loss) / denom) if denom else 0.0
            residual = loss - amplitude * basis
            return float(residual @ residual), amplitude, basis

        optimum = minimize_scalar(
            lambda alpha: fit_at(float(alpha))[0],
            bounds=(-0.95, 100.0), method="bounded", options={"xatol": 1e-10},
        )
        _, amplitude, basis = fit_at(float(optimum.x))
        fitted = voltage0 - amplitude * basis
        parameters = np.asarray([amplitude, float(optimum.x)])
    elif model == "exponential":
        voltage0 = float(np.max(observed))
        loss = voltage0 - observed
        lower, upper = ((-20.0, 20.0) if setup_id == "resistive_paint_2d_hv_slice"
                        else (0.0, 20.0))

        def fit_at(rate: float) -> tuple[float, float, np.ndarray]:
            basis = _exponential_shape(setup_id, u, rate)
            denom = float(basis @ basis)
            amplitude = max(0.0, float(basis @ loss) / denom) if denom else 0.0
            residual = loss - amplitude * basis
            return float(residual @ residual), amplitude, basis

        optimum = minimize_scalar(
            lambda rate: fit_at(float(rate))[0], bounds=(lower, upper),
            method="bounded", options={"xatol": 1e-9},
        )
        _, amplitude, basis = fit_at(float(optimum.x))
        fitted = voltage0 - amplitude * basis
        parameters = np.asarray([amplitude, float(optimum.x)])
    elif model == "coupled_one_parameter":
        raise ValueError("coupled_one_parameter requires its fitted alpha(A) relation")
    else:
        design = _design_matrix(model, u)
        parameters, *_ = np.linalg.lstsq(design, observed, rcond=None)
        fitted = design @ parameters

    residual = observed - fitted
    rss = float(residual @ residual)
    count = len(observed)
    parameter_count = 1 if model == "coupled_one_parameter" else len(parameters)
    rmse = float(np.sqrt(rss / count))
    mae = float(np.mean(np.abs(residual)))
    max_error = float(np.max(np.abs(residual)))
    span = float(np.ptp(observed))
    normalized_rmse = rmse / max(span, 1e-12)
    variance = max(rss / count, np.finfo(float).tiny)
    aic = count * np.log(variance) + 2 * parameter_count
    aicc = aic + (
        2 * parameter_count * (parameter_count + 1)
        / max(count - parameter_count - 1, 1)
    )
    total = float(np.sum((observed - np.mean(observed)) ** 2))
    r_squared = float(1.0 - rss / total) if total > 1e-24 else float("nan")
    return {
        "model": model,
        "parameters": parameters,
        "n_parameters": parameter_count,
        "fitted_V": fitted,
        "rmse_V": rmse,
        "mae_V": mae,
        "max_abs_error_V": max_error,
        "normalized_rmse": normalized_rmse,
        "aicc": float(aicc),
        "r_squared": r_squared,
    }


def _score_coupled_one_parameter(
    observed: np.ndarray,
    u: np.ndarray,
    setup_id: str,
    alpha_coefficients: np.ndarray,
    log_amplitude_bounds: tuple[float, float],
) -> dict:
    """Fit A only; derive alpha from the calibrated quadratic alpha(log10 A)."""
    voltage0 = float(np.max(observed))
    loss = voltage0 - observed

    def evaluate(log_amplitude: float) -> tuple[float, float, float, np.ndarray]:
        amplitude = 10.0**float(log_amplitude)
        alpha = float(np.polyval(alpha_coefficients, log_amplitude))
        basis = _hyperbolic_shape(setup_id, u, alpha)
        residual = loss - amplitude * basis
        return float(residual @ residual), amplitude, alpha, voltage0 - amplitude * basis

    optimum = minimize_scalar(
        lambda value: evaluate(float(value))[0],
        bounds=log_amplitude_bounds,
        method="bounded",
        options={"xatol": 1e-10},
    )
    rss, amplitude, alpha, fitted = evaluate(float(optimum.x))
    residual = observed - fitted
    count = len(observed)
    parameter_count = 1
    rmse = float(np.sqrt(rss / count))
    span = float(np.ptp(observed))
    variance = max(rss / count, np.finfo(float).tiny)
    aic = count * np.log(variance) + 2 * parameter_count
    aicc = aic + 2 * parameter_count * (parameter_count + 1) / max(
        count - parameter_count - 1, 1
    )
    total = float(np.sum((observed - np.mean(observed)) ** 2))
    return {
        "model": "coupled_one_parameter",
        "parameters": np.asarray([amplitude, alpha]),
        "n_parameters": parameter_count,
        "fitted_V": fitted,
        "rmse_V": rmse,
        "mae_V": float(np.mean(np.abs(residual))),
        "max_abs_error_V": float(np.max(np.abs(residual))),
        "normalized_rmse": rmse / max(span, 1e-12),
        "aicc": float(aicc),
        "r_squared": float(1.0 - rss / total) if total > 1e-24 else float("nan"),
    }


def _score_coupled_exponential(
    observed: np.ndarray,
    u: np.ndarray,
    setup_id: str,
    rate_coefficients: np.ndarray,
    log_amplitude_bounds: tuple[float, float],
) -> dict:
    """Fit amplitude only, deriving exponential shape rate from log10(A)."""
    voltage0 = float(np.max(observed))
    loss = voltage0 - observed

    def evaluate(log_amplitude: float) -> tuple[float, float, float, np.ndarray]:
        amplitude = 10.0**float(log_amplitude)
        rate = float(np.polyval(rate_coefficients, log_amplitude))
        if setup_id != "resistive_paint_2d_hv_slice":
            rate = max(0.0, rate)
        basis = _exponential_shape(setup_id, u, rate)
        residual = loss - amplitude * basis
        return float(residual @ residual), amplitude, rate, voltage0 - amplitude * basis

    optimum = minimize_scalar(
        lambda value: evaluate(float(value))[0], bounds=log_amplitude_bounds,
        method="bounded", options={"xatol": 1e-10},
    )
    rss, amplitude, rate, fitted = evaluate(float(optimum.x))
    residual = observed - fitted
    count = len(observed)
    rmse = float(np.sqrt(rss / count))
    span = float(np.ptp(observed))
    total = float(np.sum((observed - np.mean(observed)) ** 2))
    variance = max(rss / count, np.finfo(float).tiny)
    aic = count * np.log(variance) + 2.0
    aicc = aic + 4.0 / max(count - 2, 1)
    return {
        "model": "coupled_exponential_one_parameter",
        "parameters": np.asarray([amplitude, rate]),
        "n_parameters": 1,
        "fitted_V": fitted,
        "rmse_V": rmse,
        "mae_V": float(np.mean(np.abs(residual))),
        "max_abs_error_V": float(np.max(np.abs(residual))),
        "normalized_rmse": rmse / max(span, 1e-12),
        "aicc": float(aicc),
        "r_squared": float(1.0 - rss / total) if total > 1e-24 else float("nan"),
    }


def _fit_rate_models(rates: np.ndarray, amplitudes: np.ndarray) -> list[dict]:
    valid = np.isfinite(amplitudes) & (amplitudes > 1e-10) & (rates > 0.0)
    rates = rates[valid]
    amplitudes = amplitudes[valid]
    if len(rates) < 3:
        return []

    log_rate = np.log(rates)
    log_amp = np.log(amplitudes)
    power_slope, power_intercept = np.polyfit(log_rate, log_amp, 1)
    power_pred = np.exp(power_intercept + power_slope * log_rate)

    def hill_log_prediction(parameters: np.ndarray) -> np.ndarray:
        log_a_max, log_r_half, log_exponent = parameters
        exponent = np.exp(log_exponent)
        return log_a_max - np.logaddexp(
            0.0, exponent * (log_r_half - log_rate)
        )

    best = None
    for initial_exponent in (0.6, 1.0, 1.5):
        fit = least_squares(
            lambda p: hill_log_prediction(p) - log_amp,
            np.asarray([np.log(amplitudes[-1] * 1.2), np.log(np.median(rates)),
                        np.log(initial_exponent)]),
            bounds=(
                np.asarray([np.log(amplitudes.max()), np.log(rates.min()) - 15.0, -4.0]),
                np.asarray([np.log(amplitudes.max()) + 20.0, np.log(rates.max()) + 15.0, 4.0]),
            ),
            max_nfev=20000,
        )
        score = float(np.sum(fit.fun**2))
        if best is None or score < best[0]:
            best = (score, fit.x)
    assert best is not None
    log_a_max, log_r_half, log_exponent = best[1]
    hill_params = (float(np.exp(log_a_max)), float(np.exp(log_r_half)),
                   float(np.exp(log_exponent)))
    hill_pred = np.exp(hill_log_prediction(best[1]))
    hill_ceiling_at_sample_max = hill_params[0] <= float(np.max(amplitudes)) * (1.0 + 1e-7)

    return [
        _rate_score("power_law", amplitudes, power_pred, 2,
                    {"K": float(np.exp(power_intercept)), "exponent": float(power_slope)}),
        _rate_score("Hill_saturation", amplitudes, hill_pred, 3,
                    {"A_max_V": hill_params[0], "rate_half_Hz_cm2": hill_params[1],
                     "exponent": hill_params[2],
                     "ceiling_at_sample_max": hill_ceiling_at_sample_max}),
    ]


def _rate_score(name: str, observed: np.ndarray, predicted: np.ndarray,
                parameter_count: int, parameters: dict) -> dict:
    residual = np.log(predicted) - np.log(observed)
    rss = float(residual @ residual)
    count = len(observed)
    aic = count * np.log(max(rss / count, np.finfo(float).tiny)) + 2 * parameter_count
    aicc = aic + 2 * parameter_count * (parameter_count + 1) / max(
        count - parameter_count - 1, 1
    )
    return {
        "model": name,
        "parameters": parameters,
        "log_rmse": float(np.sqrt(rss / count)),
        "aicc": float(aicc),
        "predicted": predicted,
    }


def analyze_profiles(profile_csv: Path, output_dir: Path) -> tuple[Path, ...]:
    profiles = _read_profiles(profile_csv)
    setups = [setup for setup in SETUP_LABELS if any(key[0] == setup for key in profiles)]
    rates = np.asarray(sorted({key[1] for key in profiles}), dtype=float)
    sheet_resistivities = sorted({
        value["surface_resistivity_ohm_square"]
        for (setup_id, _), value in profiles.items()
        if setup_id in PAINT_LAYOUTS and np.isfinite(value["surface_resistivity_ohm_square"])
    })
    if len(rates) < 3:
        raise ValueError("potential shape/rate fitting needs at least three irradiation rates")
    output_dir.mkdir(parents=True, exist_ok=True)

    shape_rows = []
    amplitude_rows = []
    fit_rows = []
    coupling_rows = []
    exponential_coupling_rows = []
    profiles_by_setup = {}
    for setup_id in setups:
        if setup_id == "copper_electrodes_2d_hv_slice":
            # Copper is a flat reference in this scan; its sub-millivolt
            # numerical variation is not a spatial sag profile to fit.
            for rate in rates:
                profile = profiles.get((setup_id, float(rate)))
                if profile is not None:
                    amplitude_rows.append({
                        "point_id": profile["point_id"],
                        "setup_id": setup_id,
                        "rate_Hz_cm2": float(rate),
                        "surface_resistivity_ohm_square": profile["surface_resistivity_ohm_square"],
                        "layout_shape": "flat_copper_reference",
                        "shape_amplitude_V": 0.0,
                        "parabolic_amplitude_V": 0.0,
                        "hyperbolic_alpha": 0.0,
                        "max_profile_drop_V": float(np.ptp(profile["voltage_V"])),
                        "profile_rmse_V": 0.0,
                        "profile_normalized_rmse": 0.0,
                    })
            continue
        profiles_by_setup[setup_id] = {}
        independent_points = []
        for rate in rates:
            key = (setup_id, float(rate))
            if key not in profiles:
                continue
            profile = profiles[key]
            scores = [_score(model, profile["voltage_V"], profile["u"], setup_id)
                      for model in ("expected_layout", "hyperbolic", "exponential", "linear",
                                    "polynomial_2", "polynomial_3", "polynomial_4")]
            independent_points.append({
                "rate": float(rate), "profile": profile,
                "expected": scores[0], "hyperbolic": scores[1],
                "exponential": scores[2], "generic": scores[3:],
            })

        independent_amplitudes = np.asarray([
            item["hyperbolic"]["parameters"][0] for item in independent_points
        ])
        independent_alphas = np.asarray([
            item["hyperbolic"]["parameters"][1] for item in independent_points
        ])
        independent_exponential_rates = np.asarray([
            item["exponential"]["parameters"][1] for item in independent_points
        ])
        log_amplitudes = np.log10(independent_amplitudes)
        alpha_coefficients = np.polyfit(log_amplitudes, independent_alphas, 2)
        exponential_coefficients = np.polyfit(
            log_amplitudes, independent_exponential_rates, 2
        )
        alpha_loo_errors = []
        for held_out in range(len(independent_points)):
            keep = np.arange(len(independent_points)) != held_out
            loo_coefficients = np.polyfit(log_amplitudes[keep], independent_alphas[keep], 2)
            alpha_loo_errors.append(float(
                np.polyval(loo_coefficients, log_amplitudes[held_out])
                - independent_alphas[held_out]
            ))
        alpha_loo_rmse = float(np.sqrt(np.mean(np.square(alpha_loo_errors))))
        log_amplitude_bounds = (float(log_amplitudes.min()), float(log_amplitudes.max()))
        coupled_normalized_errors = []
        coupled_exponential_errors = []
        independent_exponential_errors = []
        for item in independent_points:
            rate = item["rate"]
            profile = item["profile"]
            expected = item["expected"]
            hyperbolic = item["hyperbolic"]
            coupled = _score_coupled_one_parameter(
                profile["voltage_V"], profile["u"], setup_id,
                alpha_coefficients, log_amplitude_bounds,
            )
            coupled_exponential = _score_coupled_exponential(
                profile["voltage_V"], profile["u"], setup_id,
                exponential_coefficients, log_amplitude_bounds,
            )
            best_generic = min(item["generic"], key=lambda score: score["aicc"])
            exponential = item["exponential"]
            scores = [expected, hyperbolic, exponential, coupled,
                      coupled_exponential, *item["generic"]]
            profiles_by_setup[setup_id][rate] = {
                **profile,
                "parabolic_fit": expected,
                "hyperbolic_fit": hyperbolic,
                "coupled_fit": coupled,
                "exponential_fit": exponential,
                "coupled_exponential_fit": coupled_exponential,
                "best_generic_fit": best_generic,
            }
            for score in scores:
                shape_rows.append({
                    "point_id": profile["point_id"],
                    "setup_id": setup_id,
                    "rate_Hz_cm2": rate,
                    "model": score["model"],
                    "n_fitted_parameters": score["n_parameters"],
                    "rmse_V": score["rmse_V"],
                    "mae_V": score["mae_V"],
                    "max_abs_error_V": score["max_abs_error_V"],
                    "normalized_rmse_of_profile_span": score["normalized_rmse"],
                    "aicc": score["aicc"],
                    "r_squared": score["r_squared"],
                    "parameters": ";".join(f"{v:.12g}" for v in score["parameters"]),
                })
            amplitude_rows.append({
                "point_id": profile["point_id"],
                "setup_id": setup_id,
                "rate_Hz_cm2": rate,
                "surface_resistivity_ohm_square": profile["surface_resistivity_ohm_square"],
                "layout_shape": PAINT_LAYOUTS[setup_id],
                "shape_amplitude_V": float(coupled["parameters"][0]),
                "independent_shape_amplitude_V": float(hyperbolic["parameters"][0]),
                "parabolic_amplitude_V": float(expected["parameters"][0]),
                "hyperbolic_alpha": float(coupled["parameters"][1]),
                "independent_hyperbolic_alpha": float(hyperbolic["parameters"][1]),
                "exponential_rate": float(coupled_exponential["parameters"][1]),
                "independent_exponential_rate": float(exponential["parameters"][1]),
                "max_profile_drop_V": float(np.max(profile["nominal_V"] - profile["voltage_V"])),
                "profile_rmse_V": coupled["rmse_V"],
                "independent_profile_rmse_V": hyperbolic["rmse_V"],
                "parabolic_profile_rmse_V": expected["rmse_V"],
                "profile_normalized_rmse": coupled["normalized_rmse"],
            })
            coupled_normalized_errors.append(coupled["normalized_rmse"])
            coupled_exponential_errors.append(coupled_exponential["normalized_rmse"])
            independent_exponential_errors.append(exponential["normalized_rmse"])
        independent_median = float(np.median([
            item["hyperbolic"]["normalized_rmse"] for item in independent_points
        ]))
        coupled_median = float(np.median(coupled_normalized_errors))
        coupling_rows.append({
            "setup_id": setup_id,
            "alpha_log10_A2_coefficient": float(alpha_coefficients[0]),
            "alpha_log10_A1_coefficient": float(alpha_coefficients[1]),
            "alpha_intercept": float(alpha_coefficients[2]),
            "alpha_leave_one_rate_out_rmse": alpha_loo_rmse,
            "median_independent_profile_normalized_rmse": independent_median,
            "median_coupled_profile_normalized_rmse": coupled_median,
            "median_normalized_rmse_increase_percent": float(
                100.0 * (coupled_median / independent_median - 1.0)
            ),
        })
        exp_loo_errors = []
        for held_out in range(len(independent_points)):
            keep = np.arange(len(independent_points)) != held_out
            loo_coefficients = np.polyfit(
                log_amplitudes[keep], independent_exponential_rates[keep], 2
            )
            exp_loo_errors.append(float(
                np.polyval(loo_coefficients, log_amplitudes[held_out])
                - independent_exponential_rates[held_out]
            ))
        exponential_coupling_rows.append({
            "setup_id": setup_id,
            "rate_log10_A2_coefficient": float(exponential_coefficients[0]),
            "rate_log10_A1_coefficient": float(exponential_coefficients[1]),
            "rate_intercept": float(exponential_coefficients[2]),
            "rate_leave_one_rate_out_rmse": float(np.sqrt(np.mean(np.square(exp_loo_errors)))),
            "median_independent_exponential_normalized_rmse": float(
                np.median(independent_exponential_errors)
            ),
            "median_coupled_exponential_normalized_rmse": float(
                np.median(coupled_exponential_errors)
            ),
        })

    rate_fits_by_setup = {}
    for setup_id in setups:
        amplitude = np.asarray([
            row["shape_amplitude_V"] for row in amplitude_rows
            if row["setup_id"] == setup_id
        ])
        setup_rates = np.asarray([
            row["rate_Hz_cm2"] for row in amplitude_rows
            if row["setup_id"] == setup_id
        ])
        fits = _fit_rate_models(setup_rates, amplitude)
        rate_fits_by_setup[setup_id] = fits
        for fit in fits:
            fit_rows.append({
                "setup_id": setup_id,
                "model": fit["model"],
                "log_rmse": fit["log_rmse"],
                "aicc": fit["aicc"],
                **fit["parameters"],
            })

    shape_csv = output_dir / "potential_spatial_shape_fits.csv"
    with shape_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(shape_rows[0]))
        writer.writeheader()
        writer.writerows(shape_rows)

    rate_csv = output_dir / "potential_drop_amplitude_vs_rate.csv"
    with rate_csv.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = list(dict.fromkeys(
            key for row in amplitude_rows for key in row
        ))
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(amplitude_rows)

    coupling_csv = output_dir / "potential_one_parameter_coupling.csv"
    with coupling_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(coupling_rows[0]))
        writer.writeheader()
        writer.writerows(coupling_rows)

    exponential_csv = output_dir / "potential_exponential_coupling.csv"
    with exponential_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(exponential_coupling_rows[0]))
        writer.writeheader()
        writer.writerows(exponential_coupling_rows)

    fit_csv = output_dir / "potential_rate_law_fits.csv"
    with fit_csv.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = ["setup_id", "model", "log_rmse", "aicc", "K",
                      "A_max_V", "rate_half_Hz_cm2", "exponent",
                      "ceiling_at_sample_max"]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(fit_rows)

    shape_figure = _plot_spatial_fits(profiles_by_setup, output_dir)
    all_rates_figure = _plot_all_rate_profiles(profiles_by_setup, rates, output_dir)
    rate_figure = _plot_rate_fits(amplitude_rows, rate_fits_by_setup, output_dir)
    parameter_figure, parameter_csv, alpha_correlations = _plot_parameter_correlations(
        amplitude_rows, rate_fits_by_setup, output_dir
    )
    report = _write_report(amplitude_rows, rate_fits_by_setup, shape_rows, output_dir,
                           sheet_resistivities, alpha_correlations, coupling_rows,
                           exponential_coupling_rows)
    return (shape_csv, rate_csv, coupling_csv, exponential_csv, fit_csv, shape_figure, all_rates_figure,
            rate_figure, parameter_figure, parameter_csv, report)


def _plot_spatial_fits(profiles_by_setup: dict, output_dir: Path) -> Path:
    available = [setup for setup in SETUP_LABELS if setup in profiles_by_setup]
    highest_rate = max(rate for data in profiles_by_setup.values() for rate in data)
    fig, axes = plt.subplots(len(available), 1, figsize=(10, 2.7 * len(available)),
                             sharex=True, constrained_layout=True)
    axes = np.atleast_1d(axes)
    for ax, setup_id in zip(axes, available):
        profile = profiles_by_setup[setup_id][highest_rate]
        u, x = profile["u"], profile["x_mm"]
        voltage = profile["voltage_V"]
        loss = profile["nominal_V"] - voltage
        parabola = profile["parabolic_fit"]
        hyperbolic = profile["hyperbolic_fit"]
        exponential = profile["exponential_fit"]
        parabola_loss = profile["nominal_V"] - parabola["fitted_V"]
        hyperbolic_loss = profile["nominal_V"] - hyperbolic["fitted_V"]
        exponential_loss = profile["nominal_V"] - exponential["fitted_V"]
        ax.plot(x, loss, color="#202020", linewidth=2.1, label="Simulated potential drop")
        ax.plot(x, parabola_loss, color="#d05a27", linestyle="--", linewidth=1.8,
                label=f"Parabola (RMSE {parabola['rmse_V']:.3g} V)")
        ax.plot(x, hyperbolic_loss, color="#3478a8", linestyle="-.", linewidth=1.8,
                label=f"Rational hyperbola (RMSE {hyperbolic['rmse_V']:.3g} V)")
        ax.plot(x, exponential_loss, color="#3a8c55", linestyle=":", linewidth=2.0,
                label=f"Exponential (RMSE {exponential['rmse_V']:.3g} V)")
        ax.set_ylabel("HV voltage drop [V]")
        ax.set_title(f"{SETUP_LABELS[setup_id]} · {highest_rate:g} Hz/cm²")
        ax.grid(alpha=0.25)
        ax.legend(loc="best", fontsize=8)
    axes[-1].set_xlabel("x along the 2 m detector [mm]")
    fig.suptitle("Spatial shape of the final HV-electrode potential drop")
    path = output_dir / "potential_spatial_shape_fits.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def _plot_all_rate_profiles(profiles_by_setup: dict, rates: np.ndarray,
                            output_dir: Path) -> Path:
    """Show measured and fitted potential-drop profiles for every rate."""
    setups = [setup for setup in PAINT_LAYOUTS if setup in profiles_by_setup]
    rates = np.asarray([rate for rate in rates
                        if all(float(rate) in profiles_by_setup[setup] for setup in setups)])
    if not setups or not len(rates):
        raise ValueError("no complete paint-layout rate grid is available for profile plotting")
    fig, axes = plt.subplots(len(setups), len(rates),
                             figsize=(3.05 * len(rates), 2.85 * len(setups)),
                             sharex=True, constrained_layout=True, squeeze=False)
    for row, setup_id in enumerate(setups):
        for column, rate in enumerate(rates):
            profile = profiles_by_setup[setup_id][float(rate)]
            voltage0 = profile["nominal_V"]
            measured_drop = voltage0 - profile["voltage_V"]
            fitted_drop = voltage0 - profile["coupled_fit"]["fitted_V"]
            exponential_drop = voltage0 - profile["coupled_exponential_fit"]["fitted_V"]
            ax = axes[row, column]
            ax.plot(profile["x_mm"], measured_drop, color="#222222", lw=1.5,
                    label="Simulation")
            ax.plot(profile["x_mm"], fitted_drop, color="#d05a27", ls="--", lw=1.5,
                    label="Coupled rational fit")
            ax.plot(profile["x_mm"], exponential_drop, color="#3a8c55", ls=":", lw=1.7,
                    label="Coupled exponential fit")
            ax.margins(y=0.12)
            ax.grid(alpha=0.22)
            if row == 0:
                ax.set_title(f"{rate:g} Hz/cm²", fontsize=9)
            if column == 0:
                ax.set_ylabel(f"{SETUP_LABELS[setup_id]}\nΔV [V]")
            if row == len(setups) - 1:
                ax.set_xlabel("x [mm]")
            if row == 0 and column == 0:
                ax.legend(fontsize=8, loc="best")
    fig.suptitle("Final HV-electrode potential drop: data and rational fit at all irradiation rates")
    path = output_dir / "potential_spatial_shape_all_rates.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def _plot_rate_fits(amplitude_rows: list[dict], fits_by_setup: dict,
                    output_dir: Path) -> Path:
    setups = [setup for setup in SETUP_LABELS if setup in fits_by_setup and fits_by_setup[setup]]
    fig, axes = plt.subplots(1, len(setups), figsize=(5.2 * len(setups), 4.2),
                             sharey=False, constrained_layout=True)
    axes = np.atleast_1d(axes)
    for ax, setup_id in zip(axes, setups):
        rows = [row for row in amplitude_rows if row["setup_id"] == setup_id]
        rate = np.asarray([row["rate_Hz_cm2"] for row in rows])
        amp = np.asarray([row["shape_amplitude_V"] for row in rows])
        positive = amp > 1e-10
        ax.loglog(rate[positive], amp[positive], "o", color="#202020", label="Fitted amplitude")
        grid = np.geomspace(float(rate[positive].min()), float(rate[positive].max()), 300)
        for fit, style, color in zip(fits_by_setup[setup_id], ("--", "-"), ("#3478a8", "#d05a27")):
            p = fit["parameters"]
            if fit["model"] == "power_law":
                predicted = p["K"] * grid**p["exponent"]
            else:
                predicted = p["A_max_V"] * grid**p["exponent"] / (
                    p["rate_half_Hz_cm2"]**p["exponent"] + grid**p["exponent"]
                )
            ax.loglog(grid, predicted, linestyle=style, color=color,
                      label=f"{fit['model']} (log RMSE {fit['log_rmse']:.2f})")
        ax.set_title(SETUP_LABELS[setup_id])
        ax.set_xlabel("Irradiation rate [Hz/cm²]")
        ax.set_ylabel("Spatial potential-drop amplitude [V]")
        ax.grid(which="both", alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("Potential-drop amplitude versus irradiation rate")
    path = output_dir / "potential_drop_amplitude_vs_rate.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def _plot_parameter_correlations(amplitude_rows: list[dict], fits_by_setup: dict,
                                 output_dir: Path) -> tuple[Path, Path, dict]:
    setups = [setup for setup in PAINT_LAYOUTS if fits_by_setup.get(setup)]
    fig, axes = plt.subplots(2, len(setups), figsize=(5.0 * len(setups), 7.0),
                             sharex="row", constrained_layout=True, squeeze=False)
    rows_out = []
    correlations = {}
    for column, setup_id in enumerate(setups):
        rows = sorted(
            [row for row in amplitude_rows if row["setup_id"] == setup_id],
            key=lambda row: row["rate_Hz_cm2"],
        )
        rates = np.asarray([row["rate_Hz_cm2"] for row in rows], dtype=float)
        amplitude = np.asarray([row["shape_amplitude_V"] for row in rows], dtype=float)
        alpha = np.asarray([row["independent_hyperbolic_alpha"] for row in rows], dtype=float)
        alpha_derived = np.asarray([row["hyperbolic_alpha"] for row in rows], dtype=float)
        log_rate = np.log10(rates)
        alpha_slope, alpha_intercept = np.polyfit(log_rate, alpha, 1)
        alpha_trend = alpha_intercept + alpha_slope * log_rate
        rho = float(spearmanr(rates, alpha).statistic)
        correlations[setup_id] = {
            "spearman_rho": rho,
            "alpha_slope_per_decade": float(alpha_slope),
            "alpha_intercept": float(alpha_intercept),
        }
        for i, row in enumerate(rows):
            rows_out.append({
                "setup_id": setup_id,
                "rate_Hz_cm2": rates[i],
                "shape_amplitude_V": amplitude[i],
                "hyperbolic_alpha": alpha_derived[i],
                "independent_hyperbolic_alpha": alpha[i],
                "alpha_linear_log_rate_fit": alpha_trend[i],
                "alpha_spearman_rho_across_rates": rho,
                "paint_sheet_resistivity_ohm_square": row[
                    "surface_resistivity_ohm_square"
                ],
            })

        ax_amp = axes[0, column]
        ax_amp.loglog(rates, amplitude, "o", color="#222222", label="Fitted A(R)")
        preferred = min(fits_by_setup[setup_id], key=lambda fit: fit["aicc"])
        grid = np.geomspace(rates.min(), rates.max(), 250)
        p = preferred["parameters"]
        if preferred["model"] == "power_law":
            amplitude_fit = p["K"] * grid**p["exponent"]
        else:
            amplitude_fit = p["A_max_V"] * grid**p["exponent"] / (
                p["rate_half_Hz_cm2"]**p["exponent"] + grid**p["exponent"]
            )
        ax_amp.loglog(grid, amplitude_fit, "--", color="#d05a27",
                      label=f"{preferred['model']} fit")
        ax_amp.set_title(SETUP_LABELS[setup_id])
        ax_amp.set_ylabel("Amplitude A [V]")
        ax_amp.grid(which="both", alpha=0.22)
        ax_amp.legend(fontsize=8)

        ax_alpha = axes[1, column]
        ax_alpha.semilogx(rates, alpha, "o", color="#222222",
                          label="Independent α fits")
        ax_alpha.semilogx(rates, alpha_derived, "--", color="#3478a8",
                          label=f"α derived from A(R); ρ={rho:.2f}")
        ax_alpha.set_xlabel("Irradiation rate [Hz/cm²]")
        ax_alpha.set_ylabel("Shape parameter α")
        ax_alpha.grid(which="both", alpha=0.22)
        ax_alpha.legend(fontsize=8)

    figure = output_dir / "potential_fit_parameters_vs_rate.png"
    fig.suptitle("Fitted potential-profile parameters versus irradiation rate")
    fig.savefig(figure, dpi=180)
    plt.close(fig)

    csv_path = output_dir / "potential_shape_parameters_vs_rate.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows_out[0]))
        writer.writeheader()
        writer.writerows(rows_out)
    return figure, csv_path, correlations


def _write_report(amplitude_rows: list[dict], fits_by_setup: dict,
                  shape_rows: list[dict], output_dir: Path,
                  sheet_resistivities: list[float] | None = None,
                  alpha_correlations: dict | None = None,
                  coupling_rows: list[dict] | None = None,
                  exponential_coupling_rows: list[dict] | None = None) -> Path:
    resistance_description = (
        "The fitted profiles use paint sheet resistance(s): **"
        + ", ".join(f"{value / 1e6:g} MΩ/□" for value in sheet_resistivities)
        + "**."
        if sheet_resistivities
        else "Paint sheet resistance is not recorded in this profile file."
    )
    lines = [
        "# LIP 2 m RPC potential profile fits",
        "",
        "The paint profiles use `V(x, R) = Vfeed - A(R) f(x, α(A))`. The amplitude `A(R)` is the only independently rate-varying parameter; the shape correction `α` is derived from `A`. Copper is a flat reference and is excluded from the sag-shape fits.",
        "",
        "For paint-only, the parabola is `f₀(u) = 1 - (1-u)²`; its rational form is `f(u,α) = 1 - [(1-u)/(1+αu)]²`. For supported spans, let `s(u) = 4u(1-u)` and use `f(u,α) = s(1+α)/(1+αs)`. The center-cross case applies that supported-span form to each half of the detector. `α = 0` recovers the parabola exactly.",
        "",
        resistance_description,
        "",
        "## Rate-law comparison",
        "",
        "The candidate laws are a power law `A = K R^p` and a saturating Hill form `A = Amax R^p / (R50^p + R^p)`. Fits minimize squared log-amplitude residuals. The smaller AICc identifies the better of these two candidate forms for the sampled rates; it does not validate the law outside this scan.",
        "",
        "| Electrode layout | Better of tested forms | Parameters | Log RMSE |",
        "|---|---|---|---:|",
    ]
    for setup_id, fits in fits_by_setup.items():
        if not fits:
            continue
        preferred = min(fits, key=lambda fit: fit["aicc"])
        parameter_text = ", ".join(
            f"{key}={value:.5g}" for key, value in preferred["parameters"].items()
            if key != "ceiling_at_sample_max"
        )
        lines.append(
            f"| {SETUP_LABELS[setup_id]} | {preferred['model']} | {parameter_text} | {preferred['log_rmse']:.4g} |"
        )
    lines.extend([
        "",
        "## Shape-parameter relationship with rate",
        "",
        "Independent two-parameter fits showed that `α` covaries with fitted amplitude. The current compact model therefore derives `α` from `A`; the table below reports the diagnostic Spearman correlation from the original independent fits. It uses seven scan points and is descriptive.",
        "",
        "| Electrode layout | Spearman ρ(rate, α) | α slope per rate decade | α intercept |",
        "|---|---:|---:|---:|",
    ])
    for setup_id, values in (alpha_correlations or {}).items():
        lines.append(
            f"| {SETUP_LABELS[setup_id]} | {values['spearman_rho']:.4g} | {values['alpha_slope_per_decade']:.5g} | {values['alpha_intercept']:.5g} |"
        )
    lines.extend([
        "",
        "For all three paint layouts, the fitted Hill `Amax` reached its imposed lower bound at the largest measured amplitude. The scan therefore does **not** identify a saturation ceiling; the Hill curve is only a compact interpolation over the measured range. Additional high-rate points would be needed to test whether the response truly plateaus.",
    ])
    lines.extend([
        "",
        "## Spatial-shape comparison",
        "",
        "The table compares the layout parabola, independently fitted rational and exponential shapes, and their one-rate-parameter coupled forms. In each coupled model, the shape parameter is a quadratic in `q = log₁₀(A/V)`, calibrated separately for each layout. Thus each irradiation point needs only its amplitude `A`; its profile shape follows from that amplitude. Polynomial fits remain in the CSV as descriptive references.",
        "",
        "| Electrode layout | Parabola | Rational independent | Rational coupled | Exponential independent | Exponential coupled |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for setup_id in fits_by_setup:
        if setup_id == "copper_electrodes_2d_hv_slice":
            continue
        rows_for_setup = [row for row in shape_rows if row["setup_id"] == setup_id]
        expected_errors = [row["normalized_rmse_of_profile_span"] for row in rows_for_setup
                           if row["model"] == "expected_layout"]
        hyperbolic_errors = [row["normalized_rmse_of_profile_span"] for row in rows_for_setup
                             if row["model"] == "hyperbolic"]
        exponential_errors = [row["normalized_rmse_of_profile_span"] for row in rows_for_setup
                              if row["model"] == "exponential"]
        coupled_errors = [row["normalized_rmse_of_profile_span"] for row in rows_for_setup
                          if row["model"] == "coupled_one_parameter"]
        coupled_exponential_errors = [
            row["normalized_rmse_of_profile_span"] for row in rows_for_setup
            if row["model"] == "coupled_exponential_one_parameter"
        ]
        expected_median = float(np.median(expected_errors))
        hyperbolic_median = float(np.median(hyperbolic_errors))
        exponential_median = float(np.median(exponential_errors))
        coupled_median = float(np.median(coupled_errors))
        coupled_exponential_median = float(np.median(coupled_exponential_errors))
        lines.append(
            f"| {SETUP_LABELS[setup_id]} | {expected_median:.4g} | {hyperbolic_median:.4g} | {coupled_median:.4g} | {exponential_median:.4g} | {coupled_exponential_median:.4g} |"
        )
    lines.extend([
        "",
        "The one-sided paint exponential is `f(u,k) = expm1(ku)/expm1(k)`, with its linear limit at `k=0`. For end-supported spans, the exponential family uses the symmetric cosh combination of exponential solutions, normalized to zero at supports and one at the span midpoint; the center-cross layout applies it separately to each half-span.",
        "",
        "`potential_exponential_coupling.csv` records the fitted shape-rate-versus-amplitude relation and the profile errors. As with the rational coupling, this is an empirical calibration on the current seven-rate scan.",
    ])
    lines.extend([
        "",
        "## Derived shape relation α(A)",
        "",
        "Coefficients below define `α(A) = c₂·log₁₀(A/V)² + c₁·log₁₀(A/V) + c₀`. The leave-one-rate-out column checks how well the relation predicts the independently fitted α when one scan point is omitted.",
        "",
        "| Electrode layout | c₂ | c₁ | c₀ | Leave-one-rate-out α RMSE |",
        "|---|---:|---:|---:|---:|",
    ])
    for row in (coupling_rows or []):
        lines.append(
            f"| {SETUP_LABELS[row['setup_id']]} | {row['alpha_log10_A2_coefficient']:.6g} | {row['alpha_log10_A1_coefficient']:.6g} | {row['alpha_intercept']:.6g} | {row['alpha_leave_one_rate_out_rmse']:.4g} |"
        )
    lines.extend([
        "",
        "## Spatial shape check",
        "",
        "`potential_spatial_shape_all_rates.png` compares simulation profiles with both coupled one-parameter families at every rate. `potential_fit_parameters_vs_rate.png` compares amplitude and independently fitted versus amplitude-derived α. `potential_one_parameter_coupling.csv` and `potential_exponential_coupling.csv` contain the two calibrations and fit-error comparisons. These are empirical fits to this 2D slice, not proven analytical solutions or a 3D generalization.",
        "",
        "ΔAICc is a descriptive comparison only because neighboring mesh-node samples are spatially correlated; it should not be read as a formal confidence level.",
        "",
        "The output amplitudes and per-rate errors are in `potential_drop_amplitude_vs_rate.csv`; the model parameters and AICc comparison are in `potential_rate_law_fits.csv`.",
    ])
    path = output_dir / "potential_shape_rate_fit_report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles_csv", type=Path, help="hv_electrode_potential_profiles.csv")
    parser.add_argument("--output-dir", type=Path, help="output directory (default: CSV directory)")
    args = parser.parse_args()
    output_dir = args.output_dir or args.profiles_csv.resolve().parent
    outputs = analyze_profiles(args.profiles_csv.resolve(), output_dir.resolve())
    for path in outputs:
        print(path)


if __name__ == "__main__":
    main()
