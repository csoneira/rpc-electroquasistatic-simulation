from __future__ import annotations

"""Load numerical tables explicitly adopted as production physics inputs."""

import csv
from functools import lru_cache
from pathlib import Path

import numpy as np


PHYSICS_INPUT_ROOT = (
    Path(__file__).resolve().parents[4]
    / "data"
    / "measurements"
)


def physics_input_path(relative_path: str | Path) -> Path:
    """Resolve one repository physics-input file without permitting traversal."""

    relative = Path(relative_path)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError(
            "digitized measurement must be a relative path below "
            "data/measurements"
        )
    path = (PHYSICS_INPUT_ROOT / relative).resolve()
    if not path.is_relative_to(PHYSICS_INPUT_ROOT.resolve()):
        raise ValueError("digitized measurement escapes data/measurements")
    return path


@lru_cache(maxsize=32)
def _load_numeric_table_cached(
    relative_path: str,
    columns: tuple[str, ...],
) -> tuple[tuple[float, ...], ...]:
    path = physics_input_path(relative_path)
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise ValueError(f"physics-input table has no header: {path}")
            missing = set(columns) - set(reader.fieldnames)
            if missing:
                raise ValueError(
                    f"physics-input table {path} is missing columns {sorted(missing)}"
                )
            rows = list(reader)
            values = tuple(
                tuple(float(row[column]) for row in rows)
                for column in columns
            )
    except OSError as exc:
        raise FileNotFoundError(f"cannot read physics-input table: {path}") from exc
    except (TypeError, ValueError) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("physics-input table"):
            raise
        raise ValueError(f"physics-input table {path} contains non-numeric values") from exc

    if not values or not values[0]:
        raise ValueError(f"physics-input table is empty: {path}")
    if any(len(column) != len(values[0]) for column in values):
        raise ValueError(f"physics-input table has inconsistent column lengths: {path}")
    if not np.all(np.isfinite(np.asarray(values, dtype=float))):
        raise ValueError(f"physics-input table contains non-finite values: {path}")
    return values


def load_numeric_physics_input(
    relative_path: str | Path,
    columns: tuple[str, ...],
) -> dict[str, np.ndarray]:
    """Return selected numeric CSV columns as independent float arrays."""

    if not columns or len(set(columns)) != len(columns):
        raise ValueError("physics-input columns must be non-empty and unique")
    values = _load_numeric_table_cached(str(relative_path), tuple(columns))
    return {
        column: np.asarray(value, dtype=float).copy()
        for column, value in zip(columns, values)
    }
