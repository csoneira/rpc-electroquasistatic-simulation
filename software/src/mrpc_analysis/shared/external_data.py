from __future__ import annotations

"""Load external scientific evidence for analysis and validation.

Experimental measurements and external reference calculations are deliberately
owned by :mod:`mrpc_analysis`.  Production simulation code must not import this
module or depend on either data category.
"""

from dataclasses import dataclass
import csv
import json
import math
import os
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd


class DatasetFormatError(ValueError):
    """Raised when an external dataset or its provenance is malformed."""


def _read_metadata(path: Path) -> Any:
    # Keep external-evidence loading independent of the simulation package.
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON object key: {key!r}")
            result[key] = value
        return result

    def finite_float(token):
        value = float(token)
        if not math.isfinite(value):
            raise ValueError(f"nonfinite JSON number: {token}")
        return value

    def reject_constant(token):
        raise ValueError(f"nonfinite JSON token: {token}")

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs,
                      parse_float=finite_float, parse_constant=reject_constant)


@dataclass(frozen=True)
class ExternalDataset:
    classification: str
    source: str
    name: str
    path: Path
    data: pd.DataFrame
    metadata: Mapping[str, Any]


def repository_data_root() -> Path:
    """Return explicitly configured external data or the checkout data directory."""

    configured = os.environ.get("MRPC_DATA_ROOT")
    if configured is not None:
        root = Path(configured).expanduser().resolve()
        if not root.is_dir():
            raise FileNotFoundError(f"MRPC_DATA_ROOT is not a directory: {root}")
        return root
    return Path(__file__).resolve().parents[4] / "data"


def _safe_component(value: str, label: str) -> str:
    value = str(value)
    if not value or Path(value).name != value or value in {".", ".."}:
        raise ValueError(f"{label} must be one path component")
    return value


def _load_external_dataset(
    classification: str,
    source: str,
    name: str,
    *,
    data_root: str | Path | None = None,
) -> ExternalDataset:
    source = _safe_component(source, "source")
    name = _safe_component(name, "dataset name")
    root = Path(data_root) if data_root is not None else repository_data_root()
    directory = {"experimental": "measurements", "reference": "simulations"}.get(
        classification
    )
    if directory is None:
        raise ValueError(f"unsupported literature-result classification {classification!r}")
    source_dir = root / directory / source
    metadata_path = source_dir / "metadata.json"

    try:
        metadata = _read_metadata(metadata_path)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"missing {classification} dataset metadata: {metadata_path}"
        ) from None
    except (json.JSONDecodeError, ValueError) as exc:
        raise DatasetFormatError(f"invalid JSON metadata: {metadata_path}") from exc

    if not isinstance(metadata, dict):
        raise DatasetFormatError(f"metadata root must be an object: {metadata_path}")

    if metadata.get("classification") != classification:
        raise DatasetFormatError(
            f"{metadata_path} classification must be {classification!r}"
        )
    datasets = metadata.get("datasets")
    if not isinstance(datasets, dict) or name not in datasets:
        raise DatasetFormatError(f"dataset {name!r} is not declared by {metadata_path}")
    dataset_metadata = datasets[name]
    if not isinstance(dataset_metadata, dict):
        raise DatasetFormatError(f"metadata for dataset {name!r} must be an object")

    filename = _safe_component(dataset_metadata.get("file", ""), "dataset file")
    if not filename.endswith(".csv"):
        raise DatasetFormatError("external tabular datasets must be CSV files")
    path = source_dir / filename

    columns = dataset_metadata.get("columns")
    if not isinstance(columns, dict) or not columns:
        raise DatasetFormatError(f"dataset {name!r} must declare its columns")
    string_columns = dataset_metadata.get("string_columns", [])
    if (not isinstance(string_columns, list)
            or any(not isinstance(column, str) for column in string_columns)
            or not set(string_columns) <= set(columns)):
        raise DatasetFormatError(f"dataset {name!r} has invalid string_columns")

    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.reader(handle, strict=True)
            header = next(reader)
            if not header or any(not name.strip() for name in header):
                raise DatasetFormatError(f"dataset {path} has empty column names")
            if len(header) != len(set(header)):
                raise DatasetFormatError(f"dataset {path} has duplicate columns")
            # Pandas can silently infer an index from excess fields, or pad
            # short rows with missing values. Neither is a declared CSV cell.
            for row in reader:
                if not row:
                    continue
                if len(row) != len(header):
                    raise DatasetFormatError(
                        f"dataset {path} has invalid row width at line {reader.line_num}"
                    )
            handle.seek(0)
            frame = pd.read_csv(handle, dtype={column: str for column in string_columns},
                                keep_default_na=False, na_values=[""])
    except DatasetFormatError:
        raise
    except (OSError, ValueError, StopIteration, csv.Error) as exc:
        raise DatasetFormatError(f"cannot read dataset {path}") from exc
    if frame.empty:
        raise DatasetFormatError(f"dataset {path} is empty")
    if frame.columns.has_duplicates:
        raise DatasetFormatError(f"dataset {path} has duplicate columns")
    missing = set(columns) - set(frame.columns)
    if missing:
        raise DatasetFormatError(f"dataset {path} is missing columns {sorted(missing)}")

    for column, specification in columns.items():
        if column in string_columns:
            continue
        declared_missing = specification.get("allow_missing", False) if isinstance(specification, dict) else False
        if not isinstance(declared_missing, bool):
            raise DatasetFormatError(f"dataset {name!r} has invalid allow_missing for {column}")
        if pd.api.types.is_bool_dtype(frame[column]):
            raise DatasetFormatError(f"dataset {path} has invalid numeric values in {column}")
        original_missing = frame[column].isna().to_numpy()
        values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
        if (np.any(np.isinf(values)) or np.any(np.isnan(values) & ~original_missing)
                or (not declared_missing and np.any(original_missing))):
            raise DatasetFormatError(f"dataset {path} has invalid numeric values in {column}")
        frame[column] = values

    provenance = {key: value for key, value in metadata.items() if key != "datasets"}
    provenance.update(dataset_metadata)
    return ExternalDataset(
        classification=classification,
        source=source,
        name=name,
        path=path,
        data=frame,
        metadata=provenance,
    )


def load_experimental_dataset(
    source: str,
    name: str,
    *,
    data_root: str | Path | None = None,
) -> ExternalDataset:
    """Load measured external evidence and its provenance metadata."""

    return _load_external_dataset(
        "experimental", source, name, data_root=data_root
    )


def load_reference_dataset(
    source: str,
    name: str,
    *,
    data_root: str | Path | None = None,
) -> ExternalDataset:
    """Load an external theoretical/reference dataset and its provenance."""

    return _load_external_dataset("reference", source, name, data_root=data_root)
