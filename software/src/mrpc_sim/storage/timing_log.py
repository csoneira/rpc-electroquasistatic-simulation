"""Append-only timing log for proposal execution profiling."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
import os
import platform
from pathlib import Path
import resource
import tempfile
from typing import Mapping

import numpy as np

from mrpc_sim.backends.serialization import jsonable


TIMING_FIELDS = (
    "timestamp_utc",
    "proposal_id",
    "run_id",
    "point_id",
    "dimension",
    "code_revision",
    "code_digest",
    "event",
    "step_index",
    "attempt_index",
    "simulated_time_s",
    "dt_s",
    "elapsed_s",
    "node_count",
    "free_unknown_count",
    "elapsed_s_per_node",
    "elapsed_s_per_1000_free_unknowns",
    "rss_baseline_mib",
    "peak_rss_mib",
    "peak_rss_delta_mib",
    "accepted_steps",
    "rejected_attempts",
    "newton_iterations",
    "krylov_iterations",
    "direct_fallbacks",
    "max_linear_relative_residual",
    "median_step_s",
    "p95_step_s",
    "median_s_per_1000_free_unknowns",
    "p95_s_per_1000_free_unknowns",
    "status",
    "details_json",
)


def _process_peak_rss_mib() -> float:
    # On Linux, ru_maxrss can inherit a high-water value from the long-lived
    # runner that forked this process. VmHWM reports this process's own peak.
    try:
        for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("VmHWM:"):
                return float(line.split()[1]) / 1024.0
    except OSError:
        pass
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes; other supported Unix systems report KiB.
    return float(value / (1024**2 if platform.system() == "Darwin" else 1024))


class ExecutionTimingLog:
    """Stream timing rows to CSV without loading existing log contents."""

    def __init__(self, path: str | Path, context: Mapping[str, object]):
        self.path = Path(path)
        self.context = dict(context)
        self._handle = None
        self._writer = None
        self._rows_since_flush = 0
        self._node_count = None
        self._free_unknown_count = None
        self._step_elapsed_s: list[float] = []
        self._accepted_steps = 0
        self._rejected_attempts = 0
        self._newton_iterations = 0
        self._krylov_iterations = 0
        self._direct_fallbacks = 0
        self._linear_residuals: list[float] = []
        self._rss_baseline_mib = None

    def __enter__(self) -> "ExecutionTimingLog":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._upgrade_existing_schema()
        needs_header = not self.path.exists() or self.path.stat().st_size == 0
        self._handle = self.path.open("a", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._handle, fieldnames=TIMING_FIELDS)
        if needs_header:
            self._writer.writeheader()
            self._handle.flush()
        self._rss_baseline_mib = _process_peak_rss_mib()
        return self

    def write(self, event: Mapping[str, object]) -> None:
        if self._writer is None or self._handle is None:
            raise RuntimeError("execution timing log is not open")
        row = {key: self.context.get(key, "") for key in TIMING_FIELDS}
        row.update({key: event[key] for key in TIMING_FIELDS if key in event})
        row["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
        details = jsonable(event.get("details", {}))
        if event.get("node_count") not in (None, ""):
            self._node_count = int(event["node_count"])
        elif isinstance(details, Mapping) and details.get("unknowns") is not None:
            self._node_count = int(details["unknowns"])
        if event.get("free_unknown_count") not in (None, ""):
            self._free_unknown_count = int(event["free_unknown_count"])
        elif isinstance(details, Mapping) and details.get("free_unknowns") is not None:
            self._free_unknown_count = int(details["free_unknowns"])
        row["node_count"] = self._node_count or ""
        row["free_unknown_count"] = self._free_unknown_count or ""
        elapsed_s = event.get("elapsed_s")
        row["elapsed_s_per_node"] = (
            float(elapsed_s) / self._node_count
            if elapsed_s is not None and self._node_count
            else ""
        )
        row["elapsed_s_per_1000_free_unknowns"] = (
            float(elapsed_s) * 1000.0 / self._free_unknown_count
            if elapsed_s is not None and self._free_unknown_count
            else ""
        )
        peak_rss_mib = _process_peak_rss_mib()
        row["rss_baseline_mib"] = self._rss_baseline_mib or ""
        row["peak_rss_mib"] = peak_rss_mib
        row["peak_rss_delta_mib"] = (
            max(0.0, peak_rss_mib - self._rss_baseline_mib)
            if self._rss_baseline_mib is not None else ""
        )
        row["details_json"] = json.dumps(details, sort_keys=True, separators=(",", ":"))

        if event.get("event") == "solver_attempt":
            if event.get("status") == "accepted":
                self._accepted_steps += 1
                if elapsed_s is not None:
                    self._step_elapsed_s.append(float(elapsed_s))
            else:
                self._rejected_attempts += 1
            if isinstance(details, Mapping):
                self._newton_iterations += int(details.get(
                    "nonlinear_iterations", details.get("newton_iterations", 0)
                ) or 0)
                self._krylov_iterations += int(details.get(
                    "nonlinear_krylov_iterations", details.get("nonlinear_linear_iterations", 0)
                ) or 0)
                self._direct_fallbacks += int(details.get("nonlinear_direct_fallbacks", 0) or 0)
                residual = details.get("nonlinear_linear_relative_residual")
                solver = str(details.get("linear_solver", "direct")).lower()
                # Historical direct rows may contain placeholder zeros. New
                # split reports explicitly identify measured linear residuals.
                if residual is not None and (
                    details.get("nonlinear_linear_residual_measured") is True or solver != "direct"
                ):
                    self._linear_residuals.append(float(residual))

        self._writer.writerow(row)
        self._rows_since_flush += 1
        if self._rows_since_flush >= 64:
            self._handle.flush()
            self._rows_since_flush = 0

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        if self._handle is not None:
            if self._writer is not None:
                peak_rss_mib = _process_peak_rss_mib()
                step_times = self._step_elapsed_s
                summary = {
                    "event": "point_profile_summary",
                    "elapsed_s": sum(step_times),
                    "node_count": self._node_count or "",
                    "free_unknown_count": self._free_unknown_count or "",
                    "peak_rss_mib": peak_rss_mib,
                    "accepted_steps": self._accepted_steps,
                    "rejected_attempts": self._rejected_attempts,
                    "newton_iterations": self._newton_iterations,
                    "krylov_iterations": self._krylov_iterations,
                    "direct_fallbacks": self._direct_fallbacks,
                    "max_linear_relative_residual": (
                        max(self._linear_residuals) if self._linear_residuals else ""
                    ),
                    "median_step_s": (
                        float(np.median(step_times)) if step_times else ""
                    ),
                    "p95_step_s": (
                        float(np.percentile(step_times, 95))
                        if step_times else ""
                    ),
                    "median_s_per_1000_free_unknowns": (
                        float(np.median(step_times)) * 1000.0 / self._free_unknown_count
                        if step_times and self._free_unknown_count else ""
                    ),
                    "p95_s_per_1000_free_unknowns": (
                        float(np.percentile(step_times, 95)) * 1000.0 / self._free_unknown_count
                        if step_times and self._free_unknown_count else ""
                    ),
                    "status": "exception" if exc_type is not None else "complete",
                    "details": {
                        "rss_measurement": "process high-water mark; run each comparison in a separate process",
                        "work_counter_scope": "reported advances only, including rejected attempts; failed advances may have unreported work",
                    },
                }
                self.write(summary)
            self._handle.flush()
            self._handle.close()
        self._handle = None
        self._writer = None
        self._rows_since_flush = 0
        self._node_count = None
        self._free_unknown_count = None
        self._step_elapsed_s = []
        self._accepted_steps = 0
        self._rejected_attempts = 0
        self._newton_iterations = 0
        self._krylov_iterations = 0
        self._direct_fallbacks = 0
        self._linear_residuals = []
        self._rss_baseline_mib = None

    def _upgrade_existing_schema(self) -> None:
        """Add new columns once when appending to a CSV from an older schema."""
        if not self.path.exists() or self.path.stat().st_size == 0:
            return
        with self.path.open("r", newline="", encoding="utf-8") as source:
            current_header = next(csv.reader(source), [])
        if tuple(current_header) == TIMING_FIELDS:
            return

        temporary_name = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", newline="", encoding="utf-8", dir=self.path.parent,
                prefix=f".{self.path.name}.", suffix=".tmp", delete=False,
            ) as target:
                temporary_name = target.name
                writer = csv.DictWriter(target, fieldnames=TIMING_FIELDS)
                writer.writeheader()
                with self.path.open("r", newline="", encoding="utf-8") as source:
                    reader = csv.DictReader(source)
                    node_count = None
                    for old_row in reader:
                        try:
                            details = json.loads(old_row.get("details_json") or "{}")
                        except (TypeError, ValueError, json.JSONDecodeError):
                            details = {}
                        if details.get("unknowns") is not None:
                            node_count = int(details["unknowns"])
                        row = {field: old_row.get(field, "") for field in TIMING_FIELDS}
                        if not row["proposal_id"]:
                            row["proposal_id"] = (
                                old_row.get("campaign_id")
                                or old_row.get("scan_id", "")
                            )
                        row["node_count"] = node_count or ""
                        elapsed = old_row.get("elapsed_s")
                        row["elapsed_s_per_node"] = (
                            float(elapsed) / node_count
                            if elapsed and node_count else ""
                        )
                        writer.writerow(row)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary_name, self.path)
        except Exception:
            if temporary_name is not None:
                Path(temporary_name).unlink(missing_ok=True)
            raise


def simulation_code_digest(repo_root: str | Path | None = None) -> str:
    """Fingerprint simulation sources and shared inputs, not runtime artifacts.

    The effective per-point configuration is fingerprinted separately. Include
    uncommitted source edits, but exclude bytecode, editor backups and caches.
    """
    if repo_root is None:
        from mrpc_sim.shared.resources import project_configs_root

        configs = project_configs_root()
        package = Path(__file__).resolve().parents[1]
        repo_root = (configs.parent if package.is_relative_to(configs.parent) else package)
        fixed = (configs / "shared/physical/materials.json",)
        if (repo_root / "pyproject.toml").is_file():
            fixed += (repo_root / "pyproject.toml", repo_root / "software/orchestration/run_proposal.py")
    else:
        repo_root = Path(repo_root)
        configs = repo_root / "configs"
        package = repo_root / "software/src/mrpc_sim"
        fixed = (
            repo_root / "software/orchestration/run_proposal.py",
            configs / "shared/physical/materials.json",
            repo_root / "pyproject.toml",
        )
    closures = configs / "shared/charge_closures"
    paths = [
        *package.rglob("*.py"),
        *(path for path in closures.rglob("*") if path.suffix in {".csv", ".json"}),
        *fixed,
    ]
    digest = hashlib.sha256()
    digest.update(b"mrpc-simulation-inputs-v2\0")
    for path in sorted(set(paths)):
        relative = path.relative_to(repo_root)
        if any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
            continue
        if not path.is_file():
            raise FileNotFoundError(f"missing simulation fingerprint input: {path}")
        name = relative.as_posix().encode("utf-8")
        data = path.read_bytes()
        digest.update(len(name).to_bytes(8, "big"))
        digest.update(name)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()
