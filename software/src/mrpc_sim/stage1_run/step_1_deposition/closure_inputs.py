from __future__ import annotations

"""Load prepared numerical tables used by configured charge closures."""

import csv
from functools import lru_cache
import json
from pathlib import Path
from mrpc_sim.shared.resources import project_configs_root
from mrpc_sim.shared.strict_json import load_strict_json

import numpy as np


CHARGE_CLOSURE_ROOT = project_configs_root() / "shared/charge_closures"
CHARGE_CLOSURE_CATALOG = CHARGE_CLOSURE_ROOT / "catalog.json"


def charge_closure_input_path(relative_path: str | Path) -> Path:
    """Resolve a table below the prepared charge-closure configuration area."""

    relative = Path(relative_path)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError("charge-closure table must be a relative path below configs/shared/charge_closures")
    path = (CHARGE_CLOSURE_ROOT / relative).resolve()
    if not path.is_relative_to(CHARGE_CLOSURE_ROOT.resolve()):
        raise ValueError("charge-closure table escapes configs/shared/charge_closures")
    return path


@lru_cache(maxsize=1)
def _load_catalog() -> dict:
    payload = load_strict_json(CHARGE_CLOSURE_CATALOG)
    if not isinstance(payload, dict):
        raise ValueError(f"{CHARGE_CLOSURE_CATALOG} needs an object")
    catalog = payload.get("charge_closures")
    if not isinstance(catalog, dict):
        raise ValueError(f"{CHARGE_CLOSURE_CATALOG} needs a charge_closures object")
    return catalog


def charge_closure_table_file(closure_id: str) -> str:
    """Return a prepared table path declared by the shared closure catalog."""

    try:
        entry = _load_catalog()[closure_id]
    except KeyError as exc:
        raise ValueError(f"no configured charge closure named {closure_id!r}") from exc
    table_file = entry.get("table_file")
    if not isinstance(table_file, str) or not table_file.strip():
        raise ValueError(f"charge closure {closure_id!r} has no table_file")
    return table_file


@lru_cache(maxsize=32)
def _load_numeric_table_cached(
    relative_path: str,
    columns: tuple[str, ...],
) -> tuple[tuple[float, ...], ...]:
    path = charge_closure_input_path(relative_path)
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise ValueError(f"charge-closure table has no header: {path}")
            missing = set(columns) - set(reader.fieldnames)
            if missing:
                raise ValueError(
                    f"charge-closure table {path} is missing columns {sorted(missing)}"
                )
            rows = list(reader)
            values = tuple(
                tuple(float(row[column]) for row in rows)
                for column in columns
            )
    except OSError as exc:
        raise FileNotFoundError(f"cannot read charge-closure table: {path}") from exc
    except (TypeError, ValueError) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("charge-closure table"):
            raise
        raise ValueError(f"charge-closure table {path} contains non-numeric values") from exc

    if not values or not values[0]:
        raise ValueError(f"charge-closure table is empty: {path}")
    if any(len(column) != len(values[0]) for column in values):
        raise ValueError(f"charge-closure table has inconsistent columns: {path}")
    if not np.all(np.isfinite(np.asarray(values, dtype=float))):
        raise ValueError(f"charge-closure table contains non-finite values: {path}")
    return values


def load_numeric_charge_closure_input(
    relative_path: str | Path,
    columns: tuple[str, ...],
) -> dict[str, np.ndarray]:
    """Load selected columns from a prepared charge-closure CSV table."""

    if not columns or len(set(columns)) != len(columns):
        raise ValueError("charge-closure table columns must be non-empty and unique")
    values = _load_numeric_table_cached(str(relative_path), tuple(columns))
    return {
        column: np.asarray(value, dtype=float).copy()
        for column, value in zip(columns, values)
    }
