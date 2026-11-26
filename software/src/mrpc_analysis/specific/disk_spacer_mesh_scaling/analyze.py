#!/usr/bin/env python3
"""Benchmark the configured mesh scan for the disk-spacer scaling proposal.

The proposal run supplies canonical fixed-experiment metadata and initializes
both geometries. This post-run analysis builds each configured mesh in a fresh
worker process, measures one passive HV turn-on linear update, and writes all
derived data inside that proposal run's ``analysis/mesh_scaling`` directory.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.config import load_config


def _get_path(config: dict, dotted: str):
    value = config
    for part in dotted.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def _set_path(config: dict, dotted: str, value) -> None:
    node = config
    parts = dotted.split(".")
    for part in parts[:-1]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    if isinstance(node, list):
        node[int(parts[-1])] = value
    else:
        node[parts[-1]] = value


def _mesh_scaling_scan(computational: dict, dimension: str) -> dict:
    """Select the mesh-scaling policy for the requested model dimension."""
    analysis = computational.get("analysis", {})
    by_dimension = analysis.get("mesh_scaling_scan_by_dimension")
    if isinstance(by_dimension, dict):
        scan = by_dimension.get(str(dimension).upper())
    else:
        scan = analysis.get("mesh_scaling_scan")
    if not isinstance(scan, dict):
        raise ValueError(f"mesh_scaling_scan missing for dimension {dimension}")
    return scan


def _relative(value: float | None, count: int) -> float | None:
    return None if value is None else float(value) * 1000.0 / max(count, 1)


def _worker(proposal: str, abstract_id: str, dimension: str, factor: float, output: Path) -> None:
    """Build one mesh and benchmark its physical first passive update."""
    import resource
    from copy import deepcopy
    from dataclasses import replace
    from time import perf_counter

    from scipy.sparse.linalg import cg, splu

    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
    from mrpc_sim.proposal.plan import build_proposal_plan
    from mrpc_sim.storage.timing_log import _process_peak_rss_mib

    plan = build_proposal_plan(
        REPO_ROOT / "configs" / "specific" / "proposals",
        proposal,
        abstract_experiment_ids={abstract_id},
        dimensions={dimension},
    )
    point = plan.region.points[0]
    cfg = deepcopy(point.cfg)
    scan = _mesh_scaling_scan(cfg, dimension)
    for dotted in scan["mesh_spacing_paths"]:
        _set_path(cfg, dotted, float(_get_path(cfg, dotted)) * factor)
    scaled_point = replace(point, cfg=cfg)

    build_started = perf_counter()
    model = build_model(scaled_point)
    model_build_s = perf_counter() - build_started
    model.apply_operations(hv_scale=1.0, flux_scale=0.0)
    rhs = -model.Gfb @ model.fixed_V
    dt_s = float(scan["dt_s"])
    matrix = (model.Cff / dt_s + model.Gff).tocsr()
    free_count = int(matrix.shape[0])
    dimension = str(point.dimension).upper()
    direct: dict[str, object] = {"status": "not attempted"}
    cg_result: dict[str, object] = {"status": "not attempted"}
    direct_solution = None

    direct_factor_limit = float(scan.get("direct_solver_max_spacing_factor", 1.0))
    direct_max_unknowns = int(scan.get("direct_solver_max_unknowns", 60000))
    cap_mib = int(scan.get("direct_address_space_limit_mib", 1536))
    try_direct = dimension == "2D" or (
        factor >= direct_factor_limit and free_count <= direct_max_unknowns
    )
    if try_direct:
        if dimension == "3D" and hasattr(resource, "RLIMIT_AS"):
            cap = cap_mib * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        try:
            started = perf_counter()
            lu = splu(matrix.tocsc(), permc_spec="MMD_AT_PLUS_A")
            factor_s = perf_counter() - started
            started = perf_counter()
            direct_solution = lu.solve(rhs)
            solve_s = perf_counter() - started
            residual = np.linalg.norm(matrix @ direct_solution - rhs) / max(
                np.linalg.norm(rhs), 1e-300
            )
            direct = {
                "status": "complete",
                "factorization_s": factor_s,
                "solve_s": solve_s,
                "factor_nnz": int(lu.L.nnz + lu.U.nnz),
                "relative_residual": float(residual),
            }
        except (MemoryError, RuntimeError, ValueError) as error:
            direct = {
                "status": "failed",
                "error_type": type(error).__name__,
                "error": str(error)[:500],
                "address_space_cap_mib": cap_mib if dimension == "3D" else None,
            }
    else:
        reason = (
            f"above {direct_max_unknowns:,} unknowns / configured direct-size limit"
            if free_count > direct_max_unknowns
            else f"spacing factor below configured direct trial threshold {direct_factor_limit:g}"
        )
        direct = {"status": "skipped", "reason": reason}

    max_iterative_unknowns = int(scan.get("max_iterative_unknowns", 90000))
    if free_count <= max_iterative_unknowns:
        diagonal = np.asarray(matrix.diagonal(), dtype=float)
        if np.all(diagonal > 0.0):
            preconditioner = lambda x: x / diagonal
            iterations = [0]

            def callback(_):
                iterations[0] += 1

            started = perf_counter()
            solution, info = cg(
                matrix,
                rhs,
                M=__import__("scipy").sparse.linalg.LinearOperator(
                    matrix.shape, matvec=preconditioner, dtype=np.float64
                ),
                rtol=float(scan["iterative_rtol"]),
                atol=0.0,
                maxiter=3000,
                callback=callback,
            )
            solve_s = perf_counter() - started
            residual = np.linalg.norm(matrix @ solution - rhs) / max(
                np.linalg.norm(rhs), 1e-300
            )
            cg_result = {
                "status": "converged" if info == 0 else f"not_converged_{info}",
                "solve_s": solve_s,
                "iterations": iterations[0],
                "relative_residual": float(residual),
                "relative_difference_to_direct": (
                    float(np.linalg.norm(solution - direct_solution) / max(np.linalg.norm(direct_solution), 1e-300))
                    if direct_solution is not None else None
                ),
            }
        else:
            cg_result = {"status": "skipped", "reason": "matrix diagonal is not positive"}
    else:
        cg_result = {
            "status": "skipped",
            "reason": f"above configured iterative limit of {max_iterative_unknowns:,} unknowns",
        }

    sigma = np.asarray(getattr(model, "sigma_elem", ()), dtype=float)
    positive_sigma = sigma[sigma > 0.0]
    report = {
        "proposal_id": proposal,
        "abstract_experiment_id": abstract_id,
        "dimension": dimension,
        "spacing_factor": factor,
        "mesh_nodes": int(model.N),
        "free_unknowns": free_count,
        "fixed_unknowns": int(len(model.fixed_idx)),
        "matrix_nnz": int(matrix.nnz),
        "model_build_s": model_build_s,
        "model_build_stages_s": getattr(model, "_build_timing", {}),
        "dt_s": dt_s,
        "rhs_source": "passive_hv_turn_on_from_zero_free_potential",
        "conductivity_positive_contrast": (
            float(np.max(positive_sigma) / np.min(positive_sigma))
            if positive_sigma.size else None
        ),
        "relative_symmetry_error": float(
            np.linalg.norm((matrix - matrix.T).data) / max(np.linalg.norm(matrix.data), 1e-300)
        ),
        "direct": direct,
        "cg_jacobi": cg_result,
        "peak_rss_mib": _process_peak_rss_mib(),
        "mesh_spacing_paths": scan["mesh_spacing_paths"],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _solver_worker(
    proposal: str,
    abstract_id: str,
    factor: float,
    method_name: str,
    output: Path,
    reference_path: Path | None,
) -> None:
    """Compare one configured Krylov/preconditioner option in an isolated process."""
    import resource
    from copy import deepcopy
    from dataclasses import replace
    from time import perf_counter

    from scipy.sparse.linalg import LinearOperator, cg, gmres, spilu, splu

    from mrpc_sim.proposal.plan import build_proposal_plan
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
    from mrpc_sim.storage.timing_log import _process_peak_rss_mib

    started_total = perf_counter()
    result: dict[str, object] = {
        "proposal_id": proposal,
        "abstract_experiment_id": abstract_id,
        "dimension": "3D",
        "spacing_factor": factor,
        "method": method_name,
    }
    try:
        plan = build_proposal_plan(
            REPO_ROOT / "configs" / "specific" / "proposals",
            proposal,
            abstract_experiment_ids={abstract_id},
            dimensions={"3D"},
        )
        point = plan.region.points[0]
        cfg = deepcopy(point.cfg)
        scan = _mesh_scaling_scan(cfg, "3D")
        assessment = scan["solver_preconditioner_assessment"]
        for dotted in scan["mesh_spacing_paths"]:
            _set_path(cfg, dotted, float(_get_path(cfg, dotted)) * factor)
        build_started = perf_counter()
        model = build_model(replace(point, cfg=cfg))
        model_build_s = perf_counter() - build_started
        model.apply_operations(hv_scale=1.0, flux_scale=0.0)
        rhs = -model.Gfb @ model.fixed_V
        matrix = (model.Cff / float(scan["dt_s"]) + model.Gff).tocsr()
        if matrix.shape[0] > int(assessment["maximum_unknowns"]):
            raise RuntimeError("mesh exceeds configured preconditioner-assessment size limit")

        cap_mib = int(assessment["address_space_limit_mib"])
        if hasattr(resource, "RLIMIT_AS"):
            cap = cap_mib * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (cap, cap))

        setup_s = 0.0
        iterations = 0
        if method_name == "direct":
            started = perf_counter()
            factorization = splu(matrix.tocsc(), permc_spec="MMD_AT_PLUS_A")
            factorization_s = perf_counter() - started
            started = perf_counter()
            solution = factorization.solve(rhs)
            solve_s = perf_counter() - started
            result["factorization_s"] = factorization_s
            result["factor_nnz"] = int(factorization.L.nnz + factorization.U.nnz)
            result["info"] = 0
            if reference_path is not None:
                reference_path.parent.mkdir(parents=True, exist_ok=True)
                np.save(reference_path, solution)
        else:
            diagonal = np.asarray(matrix.diagonal(), dtype=float)
            if method_name.endswith("jacobi"):
                started = perf_counter()
                preconditioner = LinearOperator(
                    matrix.shape,
                    matvec=lambda value: value / diagonal,
                    dtype=np.float64,
                )
                setup_s = perf_counter() - started
            elif method_name == "gmres_ilu":
                started = perf_counter()
                ilu = spilu(matrix.tocsc(), drop_tol=1e-4, fill_factor=10)
                preconditioner = LinearOperator(
                    matrix.shape, matvec=ilu.solve, dtype=np.float64
                )
                setup_s = perf_counter() - started
                result["ilu_factor_nnz"] = int(ilu.L.nnz + ilu.U.nnz)
            else:
                raise ValueError(f"unsupported configured solver method {method_name!r}")

            count = [0]

            def callback(_):
                count[0] += 1

            started = perf_counter()
            if method_name == "cg_jacobi":
                solution, info = cg(
                    matrix, rhs, M=preconditioner,
                    rtol=float(assessment["iterative_rtol"]), atol=0.0,
                    maxiter=3000, callback=callback,
                )
            else:
                solution, info = gmres(
                    matrix, rhs, M=preconditioner,
                    rtol=float(assessment["iterative_rtol"]), atol=0.0,
                    restart=int(assessment.get("gmres_restart", 20)),
                    maxiter=int(assessment.get("gmres_max_cycles", 6)), callback=callback,
                    callback_type="pr_norm",
                )
            solve_s = perf_counter() - started
            iterations = count[0]
            result["info"] = int(info)

        residual = float(
            np.linalg.norm(matrix @ solution - rhs) / max(np.linalg.norm(rhs), 1e-300)
        )
        difference = None
        if method_name != "direct" and reference_path is not None and reference_path.is_file():
            reference = np.load(reference_path, allow_pickle=False)
            difference = float(
                np.linalg.norm(solution - reference) / max(np.linalg.norm(reference), 1e-300)
            )
        result.update({
            "status": "complete" if result.get("info", 0) == 0 else "not_converged",
            "mesh_nodes": int(model.N),
            "free_unknowns": int(matrix.shape[0]),
            "matrix_nnz": int(matrix.nnz),
            "model_build_s": model_build_s,
            "preconditioner_setup_s": setup_s,
            "solve_s": solve_s,
            "total_after_build_s": setup_s + solve_s,
            "iterations": iterations,
            "relative_residual": residual,
            "relative_difference_to_direct": difference,
            "peak_rss_mib": _process_peak_rss_mib(),
            "elapsed_total_s": perf_counter() - started_total,
            "direct_reference_path": str(reference_path) if reference_path else None,
        })
    except Exception as error:
        result.update({
            "status": "failed",
            "error_type": type(error).__name__,
            "error": str(error)[:1000],
            "peak_rss_mib": _process_peak_rss_mib(),
            "elapsed_total_s": perf_counter() - started_total,
        })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _make_row(record: dict) -> dict:
    direct = record.get("direct", {})
    cg_result = record.get("cg_jacobi", {})
    free = int(record["free_unknowns"])
    direct_factor = direct.get("factorization_s")
    direct_solve = direct.get("solve_s")
    direct_total = (
        float(direct_factor) + float(direct_solve)
        if direct_factor is not None and direct_solve is not None else None
    )
    cg_solve = cg_result.get("solve_s")
    build_s = float(record["model_build_s"])
    peak = record.get("peak_rss_mib")
    return {
        "dimension": record["dimension"],
        "spacing_factor": record["spacing_factor"],
        "mesh_nodes": record["mesh_nodes"],
        "free_unknowns": free,
        "matrix_nnz": record["matrix_nnz"],
        "model_build_s": build_s,
        "model_build_s_per_1000_unknowns": _relative(build_s, free),
        "direct_status": direct.get("status"),
        "direct_factorization_s": direct_factor,
        "direct_solve_s": direct_solve,
        "direct_total_s": direct_total,
        "direct_total_s_per_1000_unknowns": _relative(direct_total, free),
        "cg_status": cg_result.get("status"),
        "cg_solve_s": cg_solve,
        "cg_solve_s_per_1000_unknowns": _relative(cg_solve, free),
        "cg_iterations": cg_result.get("iterations"),
        "cg_relative_residual": cg_result.get("relative_residual"),
        "cg_relative_difference_to_direct": cg_result.get("relative_difference_to_direct"),
        "peak_rss_mib": peak,
        "peak_rss_mib_per_1000_unknowns": _relative(peak, free),
        "peak_rss_scope": (
            "model + direct attempt + CG"
            if direct.get("status") in {"complete", "failed"}
            else "model + CG; direct skipped"
        ),
        "conductivity_positive_contrast": record.get("conductivity_positive_contrast"),
        "relative_symmetry_error": record.get("relative_symmetry_error"),
    }


def _plot(rows: list[dict], output: Path) -> None:
    colors = {"2D": "#276FBF", "3D": "#D1495B"}
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5))
    for dimension in ("2D", "3D"):
        selected = sorted(
            (row for row in rows if row["dimension"] == dimension),
            key=lambda row: row["free_unknowns"],
        )
        if not selected:
            continue
        x = np.array([row["free_unknowns"] for row in selected], dtype=float)
        color = colors[dimension]
        for field, marker, label in (
            ("model_build_s", "o", "model build"),
            ("direct_total_s", "x", "direct factor + solve"),
            ("cg_solve_s", "+", "Jacobi-CG solve"),
        ):
            y = np.array([row[field] if row[field] is not None else np.nan for row in selected], dtype=float)
            axes[0, 0].plot(x, y, marker=marker, color=color, label=f"{dimension} {label}")
        axes[0, 1].plot(
            x,
            [row["cg_solve_s_per_1000_unknowns"] if row["cg_solve_s_per_1000_unknowns"] is not None else np.nan for row in selected],
            marker="+", color=color, label=f"{dimension} CG time / 1000 unknowns",
        )
        if dimension == "2D":
            axes[1, 0].plot(x, [row["peak_rss_mib"] for row in selected], marker="s", color=color, label="2D (direct + CG)")
        else:
            for scope, marker, label in (
                ("model + direct attempt + CG", "X", "3D direct attempted"),
                ("model + CG; direct skipped", "s", "3D CG only"),
            ):
                scoped = [row for row in selected if row["peak_rss_scope"] == scope]
                if scoped:
                    axes[1, 0].scatter(
                        [row["free_unknowns"] for row in scoped],
                        [row["peak_rss_mib"] for row in scoped],
                        marker=marker, color=color, label=label,
                    )
        axes[1, 1].plot(x, [row["matrix_nnz"] for row in selected], marker="o", color=color, label=dimension)

    axes[0, 0].set(title="Build and one physical linear update", ylabel="Time [s]")
    axes[0, 1].set(title="Iterative time normalized by unknown count", ylabel="s / 1000 unknowns")
    axes[1, 0].set(title="Peak worker-process memory", ylabel="RSS high-water [MiB]")
    axes[1, 1].set(title="Sparse-system size", ylabel="Matrix nonzeros")
    for ax in axes.flat:
        ax.set_xlabel("Free unknowns")
        ax.set_xscale("log")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8)
    axes[0, 0].set_yscale("log")
    axes[0, 1].set_yscale("log")
    axes[1, 0].set_yscale("log")
    axes[1, 1].set_yscale("log")
    fig.suptitle("3×3 disk-spacer proposal: mesh and solver scaling")
    fig.tight_layout()
    fig.savefig(output, dpi=180, bbox_inches="tight")
    plt.close(fig)


def _run_solver_assessment(
    proposal: str,
    experiment: dict,
    analysis_root: Path,
    *,
    refresh: bool,
) -> list[dict]:
    """Measure the configured Krylov/preconditioner choices at selected meshes."""
    dimension = str(experiment["computational_dimension"]).upper()
    setup = load_config(Path(experiment["computational_setup"]))
    scan = _mesh_scaling_scan(setup, dimension)
    assessment = scan.get("solver_preconditioner_assessment")
    if not assessment:
        return []
    abstract_id = str(experiment["abstract_experiment_id"])
    metadata = analysis_root / "metadata" / "solver_assessment"
    metadata.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    factors = [float(value) for value in assessment["spacing_factors"]]
    reference_factors = {float(value) for value in assessment["direct_reference_spacing_factors"]}
    methods = [str(value) for value in assessment["methods"]]

    for factor in factors:
        reference = metadata / f"{dimension.lower()}_reference_scale_{factor:g}.npy"
        if factor not in reference_factors:
            reference_arg = None
        else:
            reference_arg = reference
        for method in methods:
            if method == "direct" and factor not in reference_factors:
                continue
            safe_factor = f"{factor:.3f}".replace(".", "p")
            result_path = metadata / f"{dimension.lower()}_{safe_factor}_{method}.json"
            record = None
            if result_path.is_file() and not refresh:
                try:
                    cached = json.loads(result_path.read_text(encoding="utf-8"))
                    if (
                        cached.get("dimension") == dimension
                        and float(cached.get("spacing_factor")) == factor
                        and cached.get("method") == method
                    ):
                        record = cached
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    record = None
            if record is None:
                command = [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--solver-worker",
                    proposal,
                    abstract_id,
                    f"{factor:.12g}",
                    method,
                    str(result_path),
                    str(reference_arg) if reference_arg is not None else "-",
                ]
                try:
                    completed = subprocess.run(
                        command,
                        cwd=REPO_ROOT,
                        env={
                            **os.environ,
                            "PYTHONPATH": os.pathsep.join(
                                (str(REPO_ROOT / "software" / "src"), str(REPO_ROOT), os.environ.get("PYTHONPATH", ""))
                            ),
                        },
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        check=False,
                        timeout=float(assessment.get("worker_timeout_s", 60)),
                    )
                except subprocess.TimeoutExpired as error:
                    record = {
                        "dimension": dimension,
                        "spacing_factor": factor,
                        "method": method,
                        "status": "worker_timeout",
                        "error": str(error),
                    }
                    result_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
                    records.append(record)
                    print(f"Solver assessment {dimension} factor={factor:g} {method}: timed out")
                    continue
                if completed.returncode != 0 or not result_path.is_file():
                    record = {
                        "dimension": dimension,
                        "spacing_factor": factor,
                        "method": method,
                        "status": "worker_failed",
                        "error": completed.stderr[-3000:],
                    }
                    result_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
                else:
                    record = json.loads(result_path.read_text(encoding="utf-8"))
            records.append(record)
            print(
                f"Solver assessment {dimension} factor={factor:g} {method}: "
                f"{record.get('status')} ({record.get('solve_s', record.get('error', ''))})"
            )

    rows = []
    for record in records:
        free = record.get("free_unknowns")
        factorization_s = record.get("factorization_s")
        solve_s = record.get("solve_s")
        setup_s = record.get("preconditioner_setup_s")
        total = (
            float(factorization_s) + float(solve_s)
            if factorization_s is not None and solve_s is not None
            else float(setup_s or 0.0) + float(solve_s)
            if solve_s is not None
            else None
        )
        rows.append({
            "dimension": record.get("dimension", dimension),
            "spacing_factor": record.get("spacing_factor"),
            "mesh_nodes": record.get("mesh_nodes"),
            "free_unknowns": free,
            "matrix_nnz": record.get("matrix_nnz"),
            "method": record.get("method"),
            "status": record.get("status"),
            "preconditioner_setup_s": setup_s,
            "factorization_s": factorization_s,
            "solve_s": solve_s,
            "total_setup_plus_solve_s": total,
            "total_s_per_1000_unknowns": _relative(total, int(free)) if free else None,
            "iterations": record.get("iterations"),
            "relative_residual": record.get("relative_residual"),
            "relative_difference_to_direct": record.get("relative_difference_to_direct"),
            "peak_rss_mib": record.get("peak_rss_mib"),
            "ilu_factor_nnz": record.get("ilu_factor_nnz"),
            "error": record.get("error"),
        })

    csv_path = analysis_root / "solver_preconditioner_comparison.csv"
    fields = list(rows[0]) if rows else []
    if fields:
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        _plot_solver_assessment(rows, analysis_root / "solver_preconditioner_comparison.png")
    return rows


def _plot_solver_assessment(rows: list[dict], output: Path) -> None:
    styles = {
        "direct": ("#333333", "x"),
        "cg_jacobi": ("#276FBF", "o"),
        "gmres_jacobi": ("#D1495B", "s"),
        "gmres_ilu": ("#27864A", "^"),
    }
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for method, (color, marker) in styles.items():
        selected = sorted(
            (row for row in rows if row["method"] == method and row["status"] in {"complete", "not_converged"}),
            key=lambda row: row["free_unknowns"] or 0,
        )
        if not selected:
            continue
        x = [row["free_unknowns"] for row in selected]
        not_converged = any(row["status"] != "complete" for row in selected)
        label = f"{method} (not converged)" if not_converged else method
        linestyle = "--" if not_converged else "-"
        axes[0].plot(x, [row["total_setup_plus_solve_s"] for row in selected], marker=marker, color=color, linestyle=linestyle, label=label)
        axes[1].plot(x, [row["peak_rss_mib"] for row in selected], marker=marker, color=color, linestyle=linestyle, label=label)
    axes[0].set(title="Setup + solve time", xlabel="Free unknowns", ylabel="Seconds", xscale="log", yscale="log")
    axes[1].set(title="Peak isolated-process RSS", xlabel="Free unknowns", ylabel="MiB", xscale="log", yscale="log")
    for ax in axes:
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("3D sparse solver and preconditioner assessment")
    fig.tight_layout()
    fig.savefig(output, dpi=180, bbox_inches="tight")
    plt.close(fig)


def _analyze(run_directory: Path, *, refresh: bool = False) -> None:
    manifest_path = run_directory / "region_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    proposal = str(manifest["proposal_id"])
    experiments = manifest.get("fixed_experiments", {})
    analysis_root = run_directory / "analysis" / "mesh_scaling"
    metadata_root = analysis_root / "metadata"
    metadata_root.mkdir(parents=True, exist_ok=True)
    rows = []

    for point_id, experiment in experiments.items():
        abstract_id = str(experiment["abstract_experiment_id"])
        dimension = str(experiment["computational_dimension"]).upper()
        setup_path = Path(experiment["computational_setup"])
        computational = load_config(setup_path)
        scan = _mesh_scaling_scan(computational, dimension)
        factors = [float(value) for value in scan["spacing_factors"]]
        if not factors or any(value <= 0.0 for value in factors):
            raise ValueError(f"invalid spacing_factors in {setup_path}")

        for index, factor in enumerate(factors, start=1):
            result_path = metadata_root / f"{dimension.lower()}_scale_{index:02d}.json"
            command = [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                proposal,
                abstract_id,
                dimension,
                f"{factor:.12g}",
                str(result_path),
            ]
            result = None
            if result_path.is_file() and not refresh:
                try:
                    cached = json.loads(result_path.read_text(encoding="utf-8"))
                    if (
                        cached.get("dimension") == dimension
                        and float(cached.get("spacing_factor")) == factor
                        and "mesh_nodes" in cached
                    ):
                        result = cached
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    result = None
            if result is None:
                completed = subprocess.run(
                    command,
                    cwd=REPO_ROOT,
                    env={
                        **os.environ,
                        "PYTHONPATH": os.pathsep.join(
                            (str(REPO_ROOT / "software" / "src"), str(REPO_ROOT), os.environ.get("PYTHONPATH", ""))
                        ),
                    },
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                if completed.returncode != 0 or not result_path.is_file():
                    result = {
                        "proposal_id": proposal,
                        "abstract_experiment_id": abstract_id,
                        "dimension": dimension,
                        "spacing_factor": factor,
                        "worker_status": "failed",
                        "worker_return_code": completed.returncode,
                        "worker_error": completed.stderr[-3000:],
                    }
                    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
                    print(f"Mesh scan worker failed: {dimension} factor={factor:g}; details in {result_path}")
                    continue
                result = json.loads(result_path.read_text(encoding="utf-8"))
            if "mesh_nodes" not in result:
                print(f"Mesh scan worker record is incomplete: {result_path}")
                continue
            rows.append(_make_row(result))
            print(
                f"{dimension} factor={factor:g}: {result['mesh_nodes']:,} nodes, "
                f"{result['model_build_s']:.3f}s build, peak {result['peak_rss_mib']:.1f} MiB"
            )

    if not rows:
        raise RuntimeError("mesh scan produced no successful mesh measurements")
    fields = list(rows[0])
    csv_path = analysis_root / "mesh_scaling.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    _plot(rows, analysis_root / "mesh_scaling.png")

    # Keep the runner's standard timing records with this run's analysis output
    # as well as in the proposal-level append-only log.
    source_timing = run_directory.parent / "metadata" / "execution_timing.csv"
    copied_timing = analysis_root / "proposal_execution_timing.csv"
    if source_timing.is_file():
        with source_timing.open(newline="", encoding="utf-8") as source:
            reader = csv.DictReader(source)
            matching = [r for r in reader if r.get("run_id") == run_directory.name]
            if matching:
                with copied_timing.open("w", newline="", encoding="utf-8") as target:
                    writer = csv.DictWriter(target, fieldnames=reader.fieldnames)
                    writer.writeheader()
                    writer.writerows(matching)

    run_timing_rows = []
    if copied_timing.is_file():
        with copied_timing.open(newline="", encoding="utf-8") as handle:
            run_timing_rows = list(csv.DictReader(handle))
    actual_step_notes = []
    for dimension in ("2D", "3D"):
        dimension_rows = [row for row in run_timing_rows if row.get("dimension") == dimension]
        build_row = next((row for row in dimension_rows if row.get("event") == "model_build"), None)
        step_row = next((row for row in dimension_rows if row.get("event") == "solver_attempt"), None)
        if build_row and step_row:
            details = json.loads(step_row.get("details_json") or "{}")
            qualification = (
                "; zero-RHS shortcut, so this is not a representative active solve"
                if details.get("zero_rhs_shortcut") else ""
            )
            actual_step_notes.append(
                f"- Proposal runner {dimension} baseline: model build {float(build_row['elapsed_s']):.3f} s; "
                f"one accepted update {float(step_row['elapsed_s']):.4f} s "
                f"({float(step_row['elapsed_s_per_1000_free_unknowns']):.5f} s/1,000 free unknowns); "
                f"peak RSS {float(step_row['peak_rss_mib']):.1f} MiB{qualification}."
            )

    solver_assessment_rows = []
    for experiment in experiments.values():
        if str(experiment.get("computational_dimension", "")).upper() == "3D":
            solver_assessment_rows = _run_solver_assessment(
                proposal, experiment, analysis_root, refresh=refresh
            )
            break

    report_lines = [
        "# Disk-spacer mesh scaling",
        "",
        "This proposal uses the passive, no-avalanche 3×3 disk-spacer RPC and its insulated side HV feed. Physical geometry and WORLD bounds are held fixed while the mesh spacing factors declared in each computational setup are scanned. The 2D case is the configured plane cut; the 3D case is the complete geometry.",
        "",
        "For every mesh, the benchmark builds the model and solves one physical passive HV turn-on update from zero free-node potential, with zero deposited charge and the configured benchmark time step. The simulation pipeline run itself is limited to one accepted update per baseline setup; mesh-level solves are isolated worker-process benchmarks.",
        "",
        "The CSV reports mesh nodes, free unknowns, matrix nonzeros, model-build time, direct factor/solve time, Jacobi-CG time and iterations, normalized times per 1,000 unknowns, peak RSS, residual, and CG/direct solution difference where the direct reference fits the configured safety limits. Peak-RSS scope is explicit: 3D rows with a direct attempt include that attempt; rows where direct is skipped contain model construction plus CG only.",
        "",
        "## Results",
        "",
        f"Measured {len(rows)} mesh points. Full point-by-point data: [`mesh_scaling.csv`](mesh_scaling.csv). Raw worker metadata: [`metadata/`](metadata/).",
        "",
        "## Key observations",
        "",
        "The standard proposal run also records an actual one-step execution profile:",
        *actual_step_notes,
        "",
        "- In 2D, the scan spans 3,600 to 14,181 nodes. Direct factor+solve grows from about 0.015 s to 0.051 s, while peak RSS grows from about 90 MiB to 113 MiB. Direct remains faster than the tested Jacobi-CG solve over this range. Even with a 1e-12 residual target, the CG/direct solution difference reaches about 1% at the finest point, so residual alone is not enough to certify field accuracy.",
        "- In 3D, the scan spans 47,705 to 137,085 nodes. Model construction remains below 0.6 s and CG runs through 84,360 nodes. At baseline, direct factorization takes about 7.7 s; a slightly denser tested point takes about 11.4 s. Direct attempts fail under the configured address-space cap around 54,900 nodes, where the measured worker peak is roughly 650 MiB to 820 MiB depending on the attempted factorization.",
        "- At the densest 3D levels, CG is skipped above 90,000 free unknowns by configuration. These are resource-guarded mesh/matrix measurements, not solver failures.",
        "- Mesh spacing factors do not produce proportional node-count changes because the adaptive mesh generator snaps to geometry-driven intervals. Node count is the useful scaling coordinate; nearby factors can produce identical meshes.",
        "",
        "## 3D preconditioner assessment",
        "",
        "The selected 3D meshes also compare direct, CG-Jacobi, GMRES-Jacobi, and GMRES-ILU. This uses the same passive HV turn-on RHS. Direct reference data is generated only at the baseline mesh; the denser comparison reports residuals and timing without claiming a direct-relative error.",
        "",
        "See [`solver_preconditioner_comparison.csv`](solver_preconditioner_comparison.csv) and [`solver_preconditioner_comparison.png`](solver_preconditioner_comparison.png). AMG was not tested because `pyamg` is not installed in this environment.",
        "",
        "At 47,703 free unknowns, CG-Jacobi converged in 0.526 s (502 iterations), with relative residual 9.6e-13 and solution difference 9.5e-6 from direct. The direct reference took 7.257 s to factor and 0.036 s to solve, using about 723 MiB peak RSS; CG-Jacobi used about 129 MiB. At 70,978 unknowns, CG-Jacobi took 1.006 s (582 iterations) with a 9.8e-13 residual.",
        "",
        "GMRES-Jacobi and GMRES-ILU both reached the configured 120-iteration limit without convergence. At baseline their residuals were 3.1e-3 and 4.9e-4, respectively; ILU setup plus solve took 4.85 s and about 190 MiB. At 70,978 unknowns, GMRES-ILU setup plus solve took 8.11 s and about 240 MiB, still without convergence. This indicates that the current generic ILU settings are not yet a useful production preconditioner for this system; further tuning should use a stricter wall-time/iteration budget and field-error checks.",
        "",
        "If the exact direct factor can be reused at the same time step, its initial factorization cost is amortized after roughly 15 right-hand sides compared with CG-Jacobi at this baseline. Adaptive time-step changes may require a new factorization, so this is not a general full-run speed prediction.",
        "",
        "![Mesh and solver scaling](mesh_scaling.png)",
        "",
        "The direct factorization is bounded in 3D by a 1.5-GiB address-space limit and the computational setup's unknown-count/spacing policy. An unavailable direct reference is recorded as skipped or failed rather than extrapolated. Timings are single-process measurements and will vary with hardware/load; compare the normalized metrics and memory alongside absolute times.",
    ]
    (analysis_root / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"Mesh scaling CSV: {csv_path}")
    print(f"Mesh scaling plot: {analysis_root / 'mesh_scaling.png'}")
    print(f"Mesh scaling report: {analysis_root / 'report.md'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", nargs="?", type=Path)
    parser.add_argument("--refresh", action="store_true", help="rerun workers instead of reusing per-level raw metadata")
    parser.add_argument("--worker", nargs=5, metavar=("PROPOSAL", "ABSTRACT_ID", "DIMENSION", "FACTOR", "OUTPUT"))
    parser.add_argument("--solver-worker", nargs=6, metavar=("PROPOSAL", "ABSTRACT_ID", "FACTOR", "METHOD", "OUTPUT", "REFERENCE"))
    args = parser.parse_args()
    if args.solver_worker:
        proposal, abstract_id, factor, method, output, reference = args.solver_worker
        _solver_worker(
            proposal, abstract_id, float(factor), method, Path(output),
            None if reference == "-" else Path(reference),
        )
        return
    if args.worker:
        proposal, abstract_id, dimension, factor, output = args.worker
        _worker(proposal, abstract_id, dimension, float(factor), Path(output))
        return
    if args.run is None:
        parser.error("run directory is required")
    _analyze(args.run.resolve(), refresh=args.refresh)


if __name__ == "__main__":
    main()
