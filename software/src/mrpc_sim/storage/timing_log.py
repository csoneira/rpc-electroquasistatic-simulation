"""Append-only timing log for proposal execution profiling."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Mapping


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
    "elapsed_s_per_node",
    "status",
    "details_json",
)


class ExecutionTimingLog:
    """Stream timing rows to CSV without loading existing log contents."""

    def __init__(self, path: str | Path, context: Mapping[str, object]):
        self.path = Path(path)
        self.context = dict(context)
        self._handle = None
        self._writer = None
        self._rows_since_flush = 0
        self._node_count = None

    def __enter__(self) -> "ExecutionTimingLog":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._upgrade_existing_schema()
        needs_header = not self.path.exists() or self.path.stat().st_size == 0
        self._handle = self.path.open("a", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._handle, fieldnames=TIMING_FIELDS)
        if needs_header:
            self._writer.writeheader()
            self._handle.flush()
        return self

    def write(self, event: Mapping[str, object]) -> None:
        if self._writer is None or self._handle is None:
            raise RuntimeError("execution timing log is not open")
        row = {key: self.context.get(key, "") for key in TIMING_FIELDS}
        row.update({key: event[key] for key in TIMING_FIELDS if key in event})
        row["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
        details = event.get("details", {})
        if "node_count" in event:
            self._node_count = int(event["node_count"])
        elif isinstance(details, Mapping) and details.get("unknowns") is not None:
            self._node_count = int(details["unknowns"])
        row["node_count"] = self._node_count or ""
        elapsed_s = event.get("elapsed_s")
        row["elapsed_s_per_node"] = (
            float(elapsed_s) / self._node_count
            if elapsed_s is not None and self._node_count
            else ""
        )
        row["details_json"] = json.dumps(details, sort_keys=True, separators=(",", ":"))
        self._writer.writerow(row)
        self._rows_since_flush += 1
        if self._rows_since_flush >= 64:
            self._handle.flush()
            self._rows_since_flush = 0

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        if self._handle is not None:
            self._handle.flush()
            self._handle.close()
        self._handle = None
        self._writer = None
        self._rows_since_flush = 0
        self._node_count = None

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


def simulation_code_digest() -> str:
    """Fingerprint local simulator sources, including uncommitted edits."""
    source_root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    for path in sorted(source_root.rglob("*.py")):
        digest.update(path.relative_to(source_root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()
