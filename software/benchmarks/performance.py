#!/usr/bin/env python3
"""Reproducible sparse-solver and point-store benchmarks on proposal meshes.

Examples (from the repository root)::

    PYTHONPATH=software/src python software/benchmarks/performance.py \
      --proposal dfh_aligned_staggered --point staggered_2d__p0009
    PYTHONPATH=software/src python software/benchmarks/performance.py \
      --proposal carboni_high_rate --point closed_rpc_external_feed_2d__p0010 \
      --storage-steps 512
    PYTHONPATH=software/src python software/benchmarks/performance.py \
      --proposal active_rate_hv_turn_on --point direct_electrodes__p0001
    PYTHONPATH=software/src python software/benchmarks/performance.py \
      --proposal minitrasgo --point reference_geometry_3d__p0010 --model-only

Storage histories are synthetic deterministic arrays with real proposal model
dimensions; they are explicitly not simulation results. No solver time steps
are run. JSON output is printed to stdout unless ``--output`` is specified.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import tempfile
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.sparse.linalg import LinearOperator, cg, gmres, spilu, splu

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.results import SimulationResult
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.storage.result_store import save_point_result
from mrpc_analysis.shared.store import load_stored_point


def _peak_rss_mib() -> float:
    # Avoid Linux ru_maxrss values inherited from the long-lived process that
    # launched this benchmark. VmHWM is the measured process's own high-water.
    try:
        for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("VmHWM:"):
                return float(line.split()[1]) / 1024.0
    except OSError:
        pass
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes; other supported Unix systems report KiB.
    return float(value / (1024**2 if platform.system() == "Darwin" else 1024))


def _relative_residual(matrix, solution, rhs) -> float:
    denominator = float(np.linalg.norm(rhs))
    return float(np.linalg.norm(matrix @ solution - rhs) / max(denominator, 1e-300))


def benchmark_linear(
    model,
    dt: float,
    seed: int,
    methods: tuple[str, ...] = ("direct", "cg_jacobi", "gmres_jacobi", "gmres_ilu"),
    rhs: np.ndarray | None = None,
    rhs_source: str = "seeded_random",
    rtol: float = 1e-8,
) -> dict[str, object]:
    matrix = (model.Cff / dt + model.Gff).tocsr()
    if rhs is None:
        rhs = np.random.default_rng(seed).standard_normal(matrix.shape[0])
    else:
        rhs = np.asarray(rhs, dtype=float)
        if rhs.shape != (matrix.shape[0],):
            raise ValueError("benchmark RHS shape does not match the sparse matrix")
    sigma = np.asarray(getattr(model, "sigma_elem", ()), dtype=float)
    positive_sigma = sigma[sigma > 0.0]
    report: dict[str, object] = {
        "unknowns": int(matrix.shape[0]),
        "C_ff_nnz": int(model.Cff.nnz),
        "G_ff_nnz": int(model.Gff.nnz),
        "A_nnz": int(matrix.nnz),
        "relative_symmetry_error": float(
            np.linalg.norm((matrix - matrix.T).data)
            / max(np.linalg.norm(matrix.data), 1e-300)
        ),
        "A_diagonal_min": float(np.min(matrix.diagonal())),
        "G_zero_diagonal_count": int(np.count_nonzero(model.Gff.diagonal() == 0.0)),
        "conductivity_zero_count": int(np.count_nonzero(sigma == 0.0)),
        "conductivity_min_positive_S_m": (
            float(np.min(positive_sigma)) if positive_sigma.size else None
        ),
        "conductivity_max_S_m": float(np.max(sigma)) if sigma.size else None,
        "conductivity_positive_contrast": (
            float(np.max(positive_sigma) / np.min(positive_sigma))
            if positive_sigma.size else None
        ),
        "rhs_seed": seed,
        "rhs_source": rhs_source,
        "iterative_rtol": rtol,
        "dt_s": dt,
        "reference_solution_included": "direct" in methods,
        "methods": {},
    }

    reference = None
    if "direct" in methods:
        start = time.perf_counter()
        direct_factor = splu(matrix.tocsc(), permc_spec="MMD_AT_PLUS_A")
        factor_s = time.perf_counter() - start
        start = time.perf_counter()
        reference = direct_factor.solve(rhs)
        solve_s = time.perf_counter() - start
        report["methods"]["direct"] = {
            "factorization_s": factor_s,
            "factorization_s_per_unknown": factor_s / max(matrix.shape[0], 1),
            "solve_s": solve_s,
            "solve_s_per_unknown": solve_s / max(matrix.shape[0], 1),
            "relative_residual": _relative_residual(matrix, reference, rhs),
            "factor_nnz": int(direct_factor.L.nnz + direct_factor.U.nnz),
        }

    need_jacobi = bool({"cg_jacobi", "gmres_jacobi"} & set(methods))
    diagonal = np.asarray(matrix.diagonal(), dtype=float)
    if need_jacobi and np.all(diagonal > 0.0):
        jacobi = LinearOperator(
            matrix.shape, matvec=lambda value: value / diagonal, dtype=np.float64
        )
        for key in ("gmres_jacobi", "cg_jacobi"):
            if key not in methods:
                continue
            method = key.split("_", 1)[0]
            count = [0]

            def callback(_):
                count[0] += 1

            start = time.perf_counter()
            if method == "gmres":
                solution, info = gmres(
                    matrix,
                    rhs,
                    M=jacobi,
                    rtol=rtol,
                    atol=0.0,
                    restart=40,
                    maxiter=300,
                    callback=callback,
                    callback_type="pr_norm",
                )
            else:
                # A=C/dt+G is expected SPD when C is positive definite and G
                # positive semidefinite. Keep this explicit and report a
                # residual; a positive diagonal alone is not an SPD proof.
                solution, info = cg(
                    matrix,
                    rhs,
                    M=jacobi,
                    rtol=rtol,
                    atol=0.0,
                    maxiter=3000,
                    callback=callback,
                )
            elapsed = time.perf_counter() - start
            report["methods"][f"{method}_jacobi"] = {
                "solve_s": elapsed,
                "solve_s_per_unknown": elapsed / max(matrix.shape[0], 1),
                "iterations": count[0],
                "info": int(info),
                "relative_residual": _relative_residual(matrix, solution, rhs),
                "relative_difference_to_direct": (
                    float(
                        np.linalg.norm(solution - reference)
                        / max(np.linalg.norm(reference), 1e-300)
                    )
                    if reference is not None else None
                ),
            }
    elif need_jacobi:
        for key in {"cg_jacobi", "gmres_jacobi"} & set(methods):
            report["methods"][key] = {
                "skipped": True,
                "reason": "Jacobi benchmark requires a positive diagonal",
            }

    if "gmres_ilu" in methods:
        start = time.perf_counter()
        ilu = spilu(matrix.tocsc(), drop_tol=1e-4, fill_factor=10)
        ilu_setup_s = time.perf_counter() - start
        preconditioner = LinearOperator(
            matrix.shape, matvec=ilu.solve, dtype=np.float64
        )
        count = [0]

        def gmres_callback(_):
            count[0] += 1

        start = time.perf_counter()
        solution, info = gmres(
            matrix,
            rhs,
            M=preconditioner,
            rtol=rtol,
            atol=0.0,
            restart=40,
            maxiter=300,
            callback=gmres_callback,
            callback_type="pr_norm",
        )
        gmres_s = time.perf_counter() - start
        report["methods"]["gmres_ilu"] = {
            "preconditioner_setup_s": ilu_setup_s,
            "preconditioner_setup_s_per_unknown": ilu_setup_s / max(matrix.shape[0], 1),
            "solve_s": gmres_s,
            "solve_s_per_unknown": gmres_s / max(matrix.shape[0], 1),
            "iterations": count[0],
            "info": int(info),
            "relative_residual": _relative_residual(matrix, solution, rhs),
            "relative_difference_to_direct": (
                float(
                    np.linalg.norm(solution - reference)
                    / max(np.linalg.norm(reference), 1e-300)
                )
                if reference is not None else None
            ),
        }
    return report


def benchmark_storage(spec, model, steps: int, seed: int) -> dict[str, object]:
    rng = np.random.default_rng(seed)
    initial = np.asarray(model.initial_state(), dtype=float)
    # Small smooth variation avoids unrealistic random-noise compression while
    # keeping this benchmark independent of physical time integration.
    phase = rng.standard_normal(initial.size)
    history = initial[None, :] + np.linspace(0.0, 1.0, steps)[:, None] * phase[None, :]
    times = np.linspace(0.0, 1.0, steps)
    result = SimulationResult(
        spec=spec,
        model=model,
        final_potential_V=history[-1].copy(),
        snapshots={},
        times_s=times,
        accepted_dt_s=np.diff(times),
        max_gap_field_change_fraction=np.zeros(max(0, steps - 1)),
        potential_history_V=history,
        end_time_s=float(times[-1]),
        stop_reason="synthetic_benchmark",
        completed=True,
        supersteps=max(0, steps - 1),
        recording_policy=RecordingPolicy.full_state_history(),
    )
    raw_bytes = int(history.nbytes + times.nbytes + result.final_potential_V.nbytes)
    with tempfile.TemporaryDirectory(prefix="mrpc-storage-benchmark-") as temp:
        temp_root = Path(temp)
        point_dir = temp_root / "point"
        started = time.perf_counter()
        save_point_result(result, point_dir)
        write_s = time.perf_counter() - started
        stored_bytes = sum(path.stat().st_size for path in point_dir.iterdir())
        started = time.perf_counter()
        loaded = load_stored_point(point_dir)
        read_s = time.perf_counter() - started
        if not np.array_equal(loaded.history["potential_V"], history):
            raise RuntimeError("storage benchmark round-trip changed potential history")
        comparison: dict[str, object] = {}
        uncompressed_path = temp_root / "history_uncompressed.npz"
        started = time.perf_counter()
        np.savez(uncompressed_path, time_s=times, potential_V=history)
        comparison["npz_uncompressed_write_s"] = time.perf_counter() - started
        started = time.perf_counter()
        with np.load(uncompressed_path, allow_pickle=False) as archive:
            np.asarray(archive["potential_V"])
        comparison["npz_uncompressed_read_s"] = time.perf_counter() - started
        comparison["npz_uncompressed_bytes"] = uncompressed_path.stat().st_size
        compressed_path = temp_root / "history_compressed.npz"
        started = time.perf_counter()
        np.savez_compressed(compressed_path, time_s=times, potential_V=history)
        comparison["npz_compressed_write_s"] = time.perf_counter() - started
        started = time.perf_counter()
        with np.load(compressed_path, allow_pickle=False) as archive:
            compressed_full = np.asarray(archive["potential_V"])
        comparison["npz_compressed_full_read_s"] = time.perf_counter() - started
        if not np.array_equal(compressed_full, history):
            raise RuntimeError("compressed NPZ benchmark round-trip changed history")
        comparison["npz_compressed_bytes"] = compressed_path.stat().st_size
        try:
            import h5py
        except ImportError:
            comparison["hdf5"] = "not measured: h5py is not installed"
        else:
            hdf5_path = temp_root / "history.h5"
            chunk_shape = (min(16, steps), min(1024, initial.size))
            started = time.perf_counter()
            with h5py.File(hdf5_path, "w") as archive:
                archive.create_dataset("time_s", data=times, chunks=True)
                archive.create_dataset(
                    "potential_V",
                    data=history,
                    chunks=chunk_shape,
                    compression="lzf",
                )
            hdf5_write_s = time.perf_counter() - started
            started = time.perf_counter()
            with h5py.File(hdf5_path, "r") as archive:
                h5_full = archive["potential_V"][:]
            hdf5_read_s = time.perf_counter() - started
            if not np.array_equal(h5_full, history):
                raise RuntimeError("HDF5 storage benchmark round-trip changed history")
            started = time.perf_counter()
            with h5py.File(hdf5_path, "r") as archive:
                h5_slice = archive["potential_V"][:: max(1, steps // 16), :]
            hdf5_slice_s = time.perf_counter() - started
            comparison["hdf5"] = {
                "version": h5py.__version__,
                "compression": "lzf",
                "chunk_shape": list(chunk_shape),
                "file_bytes": hdf5_path.stat().st_size,
                "write_s": hdf5_write_s,
                "full_read_s": hdf5_read_s,
                "sampled_history_read_s": hdf5_slice_s,
                "sampled_history_shape": list(h5_slice.shape),
            }
    return {
        "synthetic_history": True,
        "steps": steps,
        "nodes": int(initial.size),
        "raw_numeric_bytes": raw_bytes,
        "point_store_bytes": stored_bytes,
        "write_s": write_s,
        "eager_read_s": read_s,
        "format_comparison": comparison,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--point", required=True, help="resolved fixed-experiment point_id")
    parser.add_argument("--proposal-root", type=Path, default=Path("configs/specific/proposals"))
    parser.add_argument("--dt", type=float, default=0.01)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--storage-steps", type=int, default=0)
    parser.add_argument("--max-solver-unknowns", type=int, default=10000)
    parser.add_argument(
        "--solver-method",
        choices=("all", "direct", "cg-jacobi", "gmres-jacobi", "gmres-ilu"),
        default="all",
        help="run one solver in isolation to measure its peak process memory",
    )
    parser.add_argument(
        "--model-only",
        action="store_true",
        help="build and time the model without solver or storage benchmarks",
    )
    parser.add_argument(
        "--storage-only",
        action="store_true",
        help="skip linear solver comparisons (requires --storage-steps)",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not np.isfinite(args.dt) or args.dt <= 0.0:
        parser.error("--dt must be finite and positive")
    if args.storage_steps < 0:
        parser.error("--storage-steps must be non-negative")
    if args.max_solver_unknowns <= 0:
        parser.error("--max-solver-unknowns must be positive")
    if args.model_only and (args.storage_steps or args.storage_only):
        parser.error("--model-only cannot be combined with storage options")
    if args.storage_only and args.storage_steps <= 0:
        parser.error("--storage-only requires --storage-steps > 0")

    plan = build_proposal_plan(args.proposal_root, args.proposal)
    spec = next((p for p in plan.region.points if p.point_id == args.point), None)
    if spec is None:
        parser.error(f"point {args.point!r} not found in proposal {args.proposal!r}")
    dimension = str(spec.dimension).upper()
    if dimension not in {"2D", "3D"}:
        parser.error(f"unsupported computational dimension {dimension!r}")

    started = time.perf_counter()
    model = build_model(spec)
    model_build_s = time.perf_counter() - started
    report = {
        "proposal": args.proposal,
        "point_id": args.point,
        "dimension": dimension,
        "mesh_nodes": int(model.N),
        "free_unknowns": int(len(model.free_idx)),
        "fixed_unknowns": int(len(model.fixed_idx)),
        "C_ff_nnz": int(model.Cff.nnz),
        "G_ff_nnz": int(model.Gff.nnz),
        "model_build_s": model_build_s,
        "model_build_stages_s": getattr(model, "_build_timing", {}),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
        },
    }
    free_unknowns = int(len(model.free_idx))
    if not args.model_only and not args.storage_only:
        if free_unknowns <= args.max_solver_unknowns:
            method_map = {
                "direct": ("direct",),
                "cg-jacobi": ("cg_jacobi",),
                "gmres-jacobi": ("gmres_jacobi",),
                "gmres-ilu": ("gmres_ilu",),
            }
            methods = (
                ("direct", "cg_jacobi", "gmres_jacobi", "gmres_ilu")
                if args.solver_method == "all"
                else method_map[args.solver_method]
            )
            report["linear_system"] = benchmark_linear(
                model, args.dt, args.seed, methods=methods
            )
        else:
            report["linear_system"] = {
                "skipped": True,
                "reason": "free unknown count exceeds --max-solver-unknowns",
                "free_unknowns": free_unknowns,
                "limit": args.max_solver_unknowns,
            }
    if args.storage_steps and not args.model_only:
        report["storage"] = benchmark_storage(
            spec, model, args.storage_steps, args.seed
        )
    report["peak_rss_mib"] = _peak_rss_mib()
    serialized = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
    print(serialized)


if __name__ == "__main__":
    main()
