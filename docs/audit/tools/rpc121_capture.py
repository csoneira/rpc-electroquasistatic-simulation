"""RPC-121 candidate exception capture; no solver modifications."""
import json
from pathlib import Path
import runpy
import sys
import traceback
import numpy as np
from scipy import sparse

root, artifact = map(Path, sys.argv[1:3])
runner = root / "software/orchestration/run_proposal.py"
sys.argv = [str(runner), "--proposal", "disk_spacer_active_solver_assessment",
            "--abstract-experiment", "disk_spacers_direct", "--dimension", "2D",
            "--stop-after-wall-seconds", "180", "--output", str(artifact / "run"), "--yes"]
try:
    runpy.run_path(str(runner), run_name="__main__")
except Exception as error:
    # Preserve the original exception; diagnostics cannot turn failure into success.
    traceback.print_exc()
    summaries = []
    arrays = {}
    seen_models = set()
    # The outer error wraps the original implementation failure.
    chain = []
    pending = [error]
    seen_errors = set()
    while pending:
        exc = pending.pop()
        if exc is None or id(exc) in seen_errors:
            continue
        seen_errors.add(id(exc))
        chain.append(exc)
        pending.extend([exc.__context__, exc.__cause__])
    frames = [(frame, lineno) for exc in chain
              for frame, lineno in traceback.walk_tb(exc.__traceback__)]
    for frame, lineno in frames:
        name = frame.f_code.co_name
        if name not in ("run_transient", "advance", "implicit_step", "_implicit_step",
                        "apply_split_capacitive_jump", "_certify_balance"):
            continue
        i = len(summaries)
        item = {"function": name, "file": frame.f_code.co_filename,
                "line": lineno, "scalars": {}, "arrays": {}}
        for key, value in frame.f_locals.items():
            if isinstance(value, (str, bool, int, float, np.integer, np.floating)):
                item["scalars"][key] = str(value)
            elif isinstance(value, np.ndarray) and value.dtype.kind in "biufc" and value.size <= 1000000:
                label = f"frame{i}_{key}"
                arrays[label] = value.copy()
                item["arrays"][key] = {"key": label, "shape": list(value.shape), "dtype": str(value.dtype)}
            elif sparse.issparse(value):
                label = f"frame{i}_{key}"
                sparse.save_npz(artifact / (label + ".npz"), value)
                item["arrays"][key] = {"file": label + ".npz", "shape": list(value.shape)}
        if name == "_implicit_step":
            loc = frame.f_locals
            if all(k in loc for k in ("F", "delta", "base", "vf", "rhs_const", "I", "self")):
                from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
                    NEWTON_CURRENT_ATOL_A, NEWTON_CURRENT_RTOL,
                    NEWTON_CURRENT_ROUNDOFF_EPS_MULTIPLIER,
                )
                model = loc["self"]
                F, delta, vf, rhs = (loc[k] for k in ("F", "delta", "vf", "rhs_const"))
                current = loc["I"][model.free_idx]
                scale = (NEWTON_CURRENT_ATOL_A + NEWTON_CURRENT_RTOL * np.abs(current)
                         + NEWTON_CURRENT_ROUNDOFF_EPS_MULTIPLIER * np.finfo(float).eps
                         * (abs(loc["base"]) @ np.abs(vf) + np.abs(rhs) + np.abs(current)))
                normalized = np.abs(F) / scale
                worst = np.argsort(normalized)[-10:][::-1]
                item["newton_balance"] = {
                    "raw_residual_inf_A": float(np.max(np.abs(F))),
                    "undamped_update_inf_V": float(np.max(np.abs(delta))),
                    "failed_rows": int(np.count_nonzero(normalized > 1)),
                    "worst_normalized_rows": [
                        {"node": int(model.free_idx[j]), "residual_A": float(F[j]),
                         "limit_A": float(scale[j]), "ratio": float(normalized[j]),
                         "delta_V": float(delta[j])} for j in worst],
                }
        summaries.append(item)
        for objname in ("self", "model"):
            model = frame.f_locals.get(objname)
            if model is None or id(model) in seen_models:
                continue
            seen_models.add(id(model))
            for attr in ("C", "G", "free_idx", "fixed_idx", "fixed_V"):
                value = getattr(model, attr, None)
                label = f"frame{i}_{objname}_{attr}"
                if sparse.issparse(value):
                    sparse.save_npz(artifact / (label + ".npz"), value)
                elif isinstance(value, np.ndarray) and value.dtype.kind in "biufc":
                    arrays[label] = value.copy()
    (artifact / "exception.json").write_text(json.dumps(
        {"type": type(error).__name__, "message": str(error), "chain": [{"type": type(e).__name__, "message": str(e)} for e in chain], "frames": summaries},
        indent=2, allow_nan=False) + "\n")
    if arrays:
        np.savez_compressed(artifact / "failed_iterate.npz", **arrays)
    raise
