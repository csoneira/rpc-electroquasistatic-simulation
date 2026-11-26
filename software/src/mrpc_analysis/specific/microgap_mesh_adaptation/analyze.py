#!/usr/bin/env python3
"""Compare runtime and material/solution accuracy across the 2D mesh variants."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage0_setup.mesh_adaptation_2d import cell_average_material_properties_2d
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


LABELS = {
    "thin_mesh": "thin",
    "middle_mesh": "middle",
    "thick_mesh": "thick",
    "adapted_mesh": "adapted",
}


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _interp(values: np.ndarray, z: np.ndarray, x: np.ndarray, zq, xq) -> np.ndarray:
    interpolator = RegularGridInterpolator(
        (z, x), values, bounds_error=False, fill_value=None
    )
    return interpolator(np.column_stack((zq.ravel(), xq.ravel()))).reshape(xq.shape)


def _solution_metrics(reference: dict, candidate: dict) -> dict:
    xr, zr = reference["x"], reference["z"]
    xc, zc = candidate["x"], candidate["z"]
    xq, zq = np.meshgrid(xr, zr)
    ref_v = reference["V"].reshape(len(zr), len(xr))
    cand_v = _interp(candidate["V"].reshape(len(zc), len(xc)), zc, xc, zq, xq)
    delta_v = cand_v - ref_v
    norm_v = max(float(np.linalg.norm(ref_v)), 1e-30)

    ref_ez, ref_ex = np.gradient(-ref_v, zr, xr, edge_order=1)
    can_ez, can_ex = np.gradient(-cand_v, zr, xr, edge_order=1)
    ref_e = np.hypot(ref_ex, ref_ez)
    can_e = np.hypot(can_ex, can_ez)
    delta_e = can_e - ref_e
    norm_e = max(float(np.linalg.norm(ref_e)), 1e-30)
    return {
        "potential_rms_difference_V": float(np.sqrt(np.mean(delta_v**2))),
        "potential_max_abs_difference_V": float(np.max(np.abs(delta_v), initial=0.0)),
        "potential_relative_l2_difference": float(np.linalg.norm(delta_v) / norm_v),
        "field_rms_difference_V_m": float(np.sqrt(np.mean(delta_e**2))),
        "field_max_abs_difference_V_m": float(np.max(np.abs(delta_e), initial=0.0)),
        "field_relative_l2_difference": float(np.linalg.norm(delta_e) / norm_e),
    }


def _last_step_residual(model, point_dir: Path) -> float | None:
    history_path = point_dir / "history.npz"
    if not history_path.is_file():
        return None
    with np.load(history_path, allow_pickle=False) as history:
        times = np.asarray(history["time_s"], dtype=float)
        potentials = np.asarray(history["potential_V"], dtype=float)
    if len(times) < 2 or times[-1] <= times[-2]:
        return None
    manifest = _read_json(point_dir / "manifest.json")
    execution = manifest.get("execution", {})
    hv_scale = 0.0
    flux_scale = 0.0
    for event in execution.get("applied_operation_events", []):
        if event.get("hv_scale") is not None:
            hv_scale = float(event["hv_scale"])
        if event.get("flux_scale") is not None:
            flux_scale = float(event["flux_scale"])
    model.apply_operations(hv_scale=hv_scale, flux_scale=flux_scale)
    dt = float(times[-1] - times[-2])
    old = potentials[-2]
    new = potentials[-1]
    free = model.free_idx
    matrix = model.Cff / dt + model.Gff
    capacitive_history = model.Cff @ old[free] / dt
    rhs = capacitive_history - model.Gfb @ model.fixed_V
    residual = matrix @ new[free] - rhs
    scale = max(float(np.linalg.norm(rhs)), float(np.linalg.norm(matrix @ new[free])), 1e-300)
    return float(np.linalg.norm(residual) / scale)


def analyze(run: Path) -> Path:
    run = run.resolve()
    run_manifest = _read_json(run / "region_manifest.json")
    proposal = str(run_manifest["proposal_id"])
    fixed = run_manifest.get("fixed_experiments", {})
    plan = build_proposal_plan(
        ROOT / "configs" / "specific" / "proposals",
        proposal,
        abstract_experiment_ids={str(v["abstract_experiment_id"]) for v in fixed.values()},
    )
    point_by_id = {point.point_id: point for point in plan.region.points}
    timing_path = run.parent / "metadata" / "execution_timing.csv"
    with timing_path.open(newline="", encoding="utf-8") as stream:
        timings = [r for r in csv.DictReader(stream) if r.get("run_id") == run.name]

    records = []
    for point_id, metadata in fixed.items():
        point_dir = run / "points" / point_id
        state_path = point_dir / "final_state.npz"
        manifest_path = point_dir / "manifest.json"
        if not (state_path.is_file() and manifest_path.is_file()):
            continue
        abstract_id = str(metadata.get("abstract_experiment_id", ""))
        label = LABELS.get(abstract_id, abstract_id)
        with np.load(state_path, allow_pickle=False) as saved:
            state = {
                "V": np.asarray(saved["potential_V"], dtype=float),
                "x": np.asarray(saved["x_nodes_m"], dtype=float),
                "z": np.asarray(saved["z_nodes_m"], dtype=float),
                "eps": np.asarray(saved["material_permittivity_F_m"], dtype=float),
                "sigma": np.asarray(saved["material_conductivity_S_m"], dtype=float),
            }
        point_rows = [row for row in timings if row.get("point_id") == point_id]
        elapsed = lambda event: sum(
            float(row["elapsed_s"])
            for row in point_rows
            if row.get("event") == event and row.get("elapsed_s")
        )
        solver_rows = [row for row in point_rows if row.get("event") == "solver_attempt"]
        model = build_model(point_by_id[point_id])
        eps_reference, sigma_reference = cell_average_material_properties_2d(
            model.world, model.materials, state["x"], state["z"], 16
        )
        eps_scale = max(float(np.max(np.abs(eps_reference))), 1e-30)
        sigma_scale = max(float(np.max(np.abs(sigma_reference))), 1e-30)
        eta = np.maximum(
            np.abs(model.epsr_elem - eps_reference) / eps_scale,
            np.abs(model.sigma_elem - sigma_reference) / sigma_scale,
        )
        adaptation = point_by_id[point_id].cfg.get("temporal2d", {}).get("mesh_adaptation", {})
        target_error = (
            float(adaptation["relative_property_tolerance"])
            if adaptation.get("enabled")
            else None
        )
        max_property_error = float(np.max(eta, initial=0.0))
        records.append({
            "point_id": point_id,
            "mesh": label,
            "abstract_experiment_id": abstract_id,
            "x_nodes": len(state["x"]),
            "z_nodes": len(state["z"]),
            "total_nodes": len(state["x"]) * len(state["z"]),
            "free_unknowns": max((int(row["free_unknown_count"] or 0) for row in point_rows), default=0),
            "model_build_s": elapsed("model_build"),
            "transient_s": elapsed("transient_complete"),
            "point_total_s": elapsed("point_total"),
            "accepted_solver_attempts": sum(row.get("status") == "accepted" for row in solver_rows),
            "max_linear_relative_residual": max(
                (float(row["max_linear_relative_residual"]) for row in solver_rows if row.get("max_linear_relative_residual")),
                default=None,
            ),
            "last_step_implicit_residual_relative": _last_step_residual(model, point_dir),
            "target_property_residual": target_error,
            "target_property_residual_met": (
                max_property_error <= target_error if target_error is not None else None
            ),
            "max_cell_property_relative_residual": max_property_error,
            "p95_cell_property_relative_residual": float(np.percentile(eta, 95)),
            "state": state,
        })

    by_label = {row["mesh"]: row for row in records}
    if "thin" not in by_label:
        raise RuntimeError("mesh comparison needs a completed thin-mesh reference point")
    reference = by_label["thin"]["state"]
    for row in records:
        row.update(_solution_metrics(reference, row["state"]))
        row.pop("state")

    out = run / "analysis" / "mesh_adaptation"
    out.mkdir(parents=True, exist_ok=True)
    columns = list(records[0]) if records else []
    with (out / "mesh_comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)
    (out / "summary.json").write_text(
        json.dumps({"proposal_id": proposal, "run_id": run.name, "reference_mesh": "thin", "results": records}, indent=2) + "\n",
        encoding="utf-8",
    )

    ordered = [row for label in ("thin", "middle", "thick", "adapted") for row in records if row["mesh"] == label]
    labels = [r["mesh"] for r in ordered]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    axes[0].bar(labels, [r["point_total_s"] for r in ordered])
    axes[0].set_ylabel("point wall time [s]")
    axes[1].bar(labels, [r["total_nodes"] for r in ordered])
    axes[1].set_ylabel("mesh nodes")
    axes[2].bar(labels, [100.0 * r["field_relative_l2_difference"] for r in ordered])
    axes[2].set_ylabel("relative field difference vs thin [%]")
    for ax in axes:
        ax.grid(axis="y", alpha=0.25)
        ax.tick_params(axis="x", rotation=20)
    fig.suptitle("2D microgap mesh comparison")
    fig.tight_layout()
    fig.savefig(out / "mesh_comparison.png", dpi=180)
    plt.close(fig)

    lines = [
        "# 2D microgap mesh comparison",
        "",
        "All four meshes use 4×4 subcell-averaged ε and σ in the EQS operator. The cell-property residual compares those used maps with a 16×16 subcell estimate; it measures material-map quadrature error, not PDE error. Potential and electric-field maps from the other meshes are interpolated onto the thin mesh grid. The thin mesh is a comparison reference, not a demonstrated converged solution. The last-step implicit residual is reconstructed from the final two saved states and the linear transient EQS equation (incident flux is zero here).",
        "",
        "| Mesh | Nodes | Model build [s] | Transient [s] | Total [s] | Property residual max | Target met? | Potential relative L2 | Field relative L2 | Last-step EQS residual |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in ordered:
        lines.append(
            f"| {r['mesh']} | {r['total_nodes']} | {r['model_build_s']:.4g} | {r['transient_s']:.4g} | {r['point_total_s']:.4g} | {r['max_cell_property_relative_residual']:.4g} | {r['target_property_residual_met']} | {r['potential_relative_l2_difference']:.4g} | {r['field_relative_l2_difference']:.4g} | {r['last_step_implicit_residual_relative']:.3g} |"
        )
    lines += ["", "![Runtime, mesh size, and field error](mesh_comparison.png)", ""]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Mesh comparison report: {out / 'report.md'}")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="proposal run directory")
    args = parser.parse_args()
    analyze(args.run)


if __name__ == "__main__":
    main()
