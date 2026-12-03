#!/usr/bin/env python3
"""Active 3D spacer mesh check with controlled nonzero deposition.

This benchmark uses the production geometry, 3D matrix assembly, deposition
operator and stationary solver. It deliberately selects the constant-charge
closure at 45.0917 pC/event so every unblocked patch has a nonzero source,
independent of local field. This is a solver/geometry verification forcing,
not a detector-response prediction.

Use --field-dependent to verify the Lippmann–Riegler lookup against a
planar scalar balance and compare both spacers at 3600 V/gap.

Run from the checkout with PYTHONPATH=software/src. The three mesh levels and
spacer geometries are inherited from spatial_verification.py.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
import scipy

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import solve_stationary_eqs
from spatial_verification import ROOT, FACTORS, build_pilot_model, points
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.storage.timing_log import simulation_code_digest


Q_FIXED_PC = 45.0917
STATIONARY_TOL_V = 1e-6


def weighted_quantile(values: np.ndarray, weights: np.ndarray, quantiles) -> np.ndarray:
    order = np.argsort(values)
    values = np.asarray(values)[order]
    weights = np.asarray(weights)[order]
    cumulative = np.cumsum(weights)
    if cumulative[-1] <= 0.0:
        raise ValueError("weighted quantile requires positive total weight")
    return np.interp(np.asarray(quantiles) * cumulative[-1], cumulative, values)


def build_controlled_model(point, factor, padding=0.0, interior=None, spacing=3.0):
    cfg = deepcopy(point.cfg)
    cfg["rate_loading"].update(
        deposited_charge_model="constant",
        reference_charge={"source": "fixed_pC", "value_pC": Q_FIXED_PC},
    )
    controlled_point = replace(point, cfg=cfg)
    return build_pilot_model(controlled_point, factor, padding, interior=interior,
                             exterior_spacing_mm=spacing)


def build_tabulated_model(point, factor, padding=0.0, interior=None, spacing=3.0, *, planar=False):
    cfg = deepcopy(point.cfg)
    cfg["electrical"]["voltage_per_gap_V"] = 3600.0
    cfg.setdefault("environment", {})["internal_pressure_mbar"] = 1013.0
    if planar:
        cfg["geometry"].update(domain_y_mm=6.0, spacer_width_mm=0.0)
        cfg["geometry3d"]["spacer_geometry"] = "none"
        cfg["world"].update(x_min_mm=0.0, x_max_mm=6.0, z_min_mm=0.0, z_max_mm=2.2)
        cfg["world3d"].update(y_min_mm=-3.0, y_max_mm=3.0)
        cfg["electrical"].update(sigma_gas_S_m=0.0,
                                 plate_resistivity_ohm_cm=[point.rho_ohm_cm] * 2)
    return build_pilot_model(replace(point, cfg=cfg), factor, padding, interior=interior,
                             exterior_spacing_mm=spacing)


def verify_planar(point):
    model = build_tabulated_model(point, FACTORS[0], planar=True)
    model.apply_operations(hv_scale=1.0, flux_scale=1.0)
    solution = solve_stationary_eqs(model, model.initial_state())
    table = np.genfromtxt(
        ROOT / "configs/shared/charge_closures/lippmann_riegler_qEg_lut.csv",
        delimiter=",", skip_header=1,
    )
    curve = table[(table[:, 0] == 0.2) & (table[:, 1] == 1013.0)]
    resistance_area = 2 * 1e-3 * point.rho_ohm_cm / 100
    flux = model._nominal_flux_Hz_cm2 * 1e4
    expected = brentq(
        lambda v: v + resistance_area * flux * 1e-12
        * np.interp(v / 20, curve[:, 2], curve[:, 3]) - 3600.0,
        0.0, 3600.0,
    )
    observed = np.abs(model.gap_effective_fields(solution.potential_V)) * 0.2e-3
    np.testing.assert_allclose(observed, expected, atol=1e-6, rtol=0)
    print(f"Planar voltage {observed.mean():.9f} V, scalar reference {expected:.9f} V",
          flush=True)
    return expected, float(np.max(np.abs(observed - expected)))


def run_case(name, model, factor, padding=0.0, spacing=3.0):
    model.apply_operations(hv_scale=1.0, flux_scale=1.0)
    initial = model.initial_state()
    initial_deposition = model.deposition_result(initial)
    blocked = model._deposition_geometry.blocked_columns.ravel()
    initial_area = np.where(
        blocked, 0.0, initial_deposition.kernel.source_area_m2
    )
    initial_field_kv_cm = np.abs(model.gap_effective_fields(initial)).ravel() / 1e5
    # This is still a microvolt absolute Newton update tolerance. The default
    # 10 nV criterion can stagnate on the weakly conducting exterior nodes
    # even after the free-node current residual has fallen below 1e-22 A.
    solution = solve_stationary_eqs(model, initial, tol_V=STATIONARY_TOL_V)
    final = solution.potential_V
    deposition = model.deposition_result(final)

    area = np.where(blocked, 0.0, deposition.kernel.source_area_m2)
    field_kv_cm = np.abs(model.gap_effective_fields(final)).ravel() / 1e5
    active = area > 0.0
    if not np.any(active):
        raise RuntimeError(f"{name} mesh has no active gas patches")
    if not np.any(blocked & (deposition.kernel.source_area_m2 > 0.0)):
        raise RuntimeError(f"{name} mesh does not resolve its spacer footprint")

    q = np.asarray(deposition.charge_C_per_event).ravel()
    closure = model.cfg["rate_loading"]["deposited_charge_model"]
    if closure == "constant" and not np.allclose(q[active], Q_FIXED_PC * 1e-12, rtol=0.0, atol=1e-25):
        raise RuntimeError("controlled constant-charge source was not applied uniformly")

    if closure != "constant" and (np.ptp(q[active]) <= 0 or np.max(field_kv_cm[active]) > 200):
        raise RuntimeError("expected varying charge within the tabulated field range")

    quantiles = weighted_quantile(field_kv_cm[active], area[active], (0.1, 0.5, 0.9))
    initial_mean_field = float(np.average(initial_field_kv_cm, weights=initial_area))
    stationary_mean_field = float(np.average(field_kv_cm, weights=area))
    model.apply_operations(hv_scale=1.0, flux_scale=0.0)
    passive_initial = model.initial_state()
    passive_solution = solve_stationary_eqs(
        model, passive_initial, tol_V=STATIONARY_TOL_V,
    )
    passive_deposition = model.deposition_result(passive_solution.potential_V)
    passive_field_kv_cm = np.abs(
        model.gap_effective_fields(passive_solution.potential_V)
    ).ravel() / 1e5
    passive_area = np.where(
        blocked, 0.0, passive_deposition.kernel.source_area_m2,
    )
    passive_mean_field = float(np.average(passive_field_kv_cm, weights=passive_area))
    return {
        "geometry": name,
        "mesh_factor": factor,
        "exterior_padding_mm": padding,
        "max_added_spacing_mm": spacing if padding else 0.0,
        "nodes": model.N,
        "charge_closure": "constant_fixed_forcing" if closure == "constant" else closure,
        **({"charge_pC_per_event": Q_FIXED_PC} if closure == "constant" else {}),
        "mean_charge_pC_per_event": float(np.average(q, weights=area) * 1e12),
        "max_active_field_kV_cm": float(np.max(field_kv_cm[active])),
        "rate_Hz_cm2": model._nominal_flux_Hz_cm2,
        "voltage_per_gap_V": float(np.max(model._nominal_fixed_V)),
        "stationary_voltage_tolerance_V": STATIONARY_TOL_V,
        "active_area_mm2": float(area.sum() * 1e6),
        "blocked_area_mm2": float(np.sum(deposition.kernel.source_area_m2[blocked]) * 1e6),
        "initial_deposited_current_A": float(np.abs(initial_deposition.current_A).sum() / 2),
        "stationary_deposited_current_A": float(np.abs(deposition.current_A).sum() / 2),
        "initial_mean_active_field_kV_cm": initial_mean_field,
        "stationary_mean_active_field_kV_cm": stationary_mean_field,
        "passive_stationary_mean_active_field_kV_cm": passive_mean_field,
        "rate_induced_field_sag_kV_cm": passive_mean_field - stationary_mean_field,
        "rate_induced_field_sag_percent": 100.0 * (passive_mean_field - stationary_mean_field) / passive_mean_field,
        "initial_to_active_field_change_kV_cm": stationary_mean_field - initial_mean_field,
        "max_potential_change_V": float(np.max(np.abs(final - initial))),
        "field_p10_kV_cm": float(quantiles[0]),
        "field_p50_kV_cm": float(quantiles[1]),
        "field_p90_kV_cm": float(quantiles[2]),
        "stationary_residual_inf_A": float(solution.residual_inf_A),
        "newton_iterations": int(solution.iterations),
    }


def _mesh_factors(level, *, field_dependent, exterior):
    if level is not None:
        return (dict(zip(("coarse", "medium", "fine"), FACTORS))[level],)
    if exterior:
        return (FACTORS[0],)
    return FACTORS[1:] if field_dependent else FACTORS


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_output(*args):
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), *args], text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _write_evidence(output, metadata, cases, status):
    payload = {
        **metadata,
        "status": status,
        "csv_sha256": _sha256_file(output),
        "cases": cases,
    }
    manifest = output.with_suffix(output.suffix + ".manifest.json")
    temporary = manifest.with_suffix(manifest.suffix + ".tmp")
    temporary.write_text(json.dumps(jsonable(payload), indent=2, sort_keys=True,
                                    allow_nan=False), encoding="utf-8")
    temporary.replace(manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--exterior-mm", type=float, nargs="+",
                        help="extend the selected detector mesh with these exterior paddings in mm")
    parser.add_argument("--mesh-level", choices=("coarse", "medium", "fine"),
                        help="fix the detector mesh level, including during exterior sweeps")
    parser.add_argument("--exterior-spacing-mm", type=float, default=3.0)
    parser.add_argument("--field-dependent", action="store_true")
    args = parser.parse_args()
    if not np.isfinite(args.exterior_spacing_mm) or args.exterior_spacing_mm <= 0:
        parser.error("exterior spacing must be finite and positive")
    if args.exterior_mm and any(not np.isfinite(p) or p <= 0 for p in args.exterior_mm):
        parser.error("exterior padding must be finite and positive")
    rows = []
    evidence_cases = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(args.output.suffix + ".manifest.json").unlink(missing_ok=True)
    metadata = {
        "source_commit": _git_output("rev-parse", "HEAD"),
        "tracked_worktree_status": _git_output("status", "--porcelain", "--untracked-files=no"),
        "simulation_input_digest": simulation_code_digest(ROOT),
        "benchmark_sha256": {
            name: _sha256_file(Path(__file__).with_name(name))
            for name in ("active_spacer_verification.py", "spatial_verification.py")
        },
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "arguments": vars(args),
    }
    planar = None
    build_model_for_case = build_tabulated_model if args.field_dependent else build_controlled_model
    for name, point in points():
        if name == "external_feed":
            continue
        if args.field_dependent and planar is None:
            planar = verify_planar(point)
        factors = _mesh_factors(args.mesh_level, field_dependent=args.field_dependent,
                                exterior=bool(args.exterior_mm))
        if args.exterior_mm:
            factor = factors[0]
            interior = build_model_for_case(point, factor)
            cases = [(factor, p) for p in (0.0, *args.exterior_mm)]
        else:
            interior = None
            cases = [(factor, 0.0) for factor in factors]
        for factor, padding in cases:
            model = (build_model_for_case(point, factor, padding, interior, args.exterior_spacing_mm)
                     if padding or interior is None else interior)
            row = run_case(name, model, factor, padding, args.exterior_spacing_mm)
            if planar is not None:
                row.update(planar_reference_V=planar[0], planar_max_error_V=planar[1])
            rows.append(row)
            evidence_cases.append({
                "geometry": name, "mesh_factor": factor, "padding_mm": padding,
                "rho_ohm_cm": point.rho_ohm_cm, "layout": point.layout,
                "spacer_shape": point.spacer_shape, "dimension": point.dimension,
                "effective_config": model.cfg,
                "mesh_shape_zyx": [model.nz, model.ny, model.nx],
                "axis_sha256": {
                    axis: hashlib.sha256(np.asarray(getattr(model, axis), dtype="<f8").tobytes()).hexdigest()
                    for axis in "xyz"
                },
                "stationary_voltage_tolerance_V": STATIONARY_TOL_V,
            })
            print(row, flush=True)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            _write_evidence(args.output, metadata, evidence_cases, "running")
    _write_evidence(args.output, metadata, evidence_cases, "completed")


if __name__ == "__main__":
    main()
