"""RPC-115 baseline exception capture; no solver modifications."""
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
            "--stop-after-steps", "1052", "--output", str(artifact / "run"), "--yes"]
try:
    runpy.run_path(str(runner), run_name="__main__")
except Exception as error:
    # Preserve the original exception; diagnostics cannot turn failure into success.
    traceback.print_exc()
    summaries = []
    arrays = {}
    seen_models = set()
    for frame, lineno in traceback.walk_tb(error.__traceback__):
        name = frame.f_code.co_name
        if name not in ("run_transient", "advance", "implicit_step",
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
        {"type": type(error).__name__, "message": str(error), "frames": summaries},
        indent=2, allow_nan=False) + "\n")
    if arrays:
        np.savez_compressed(artifact / "failed_iterate.npz", **arrays)
    raise
