from __future__ import annotations

"""Load external scientific evidence for analysis and validation.

Experimental measurements and external reference calculations are deliberately
owned by :mod:`mrpc_analysis`.  Production simulation code must not import this
module or depend on either data category.
"""

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd


class DatasetFormatError(ValueError):
    """Raised when an external dataset or its provenance is malformed."""


@dataclass(frozen=True)
class ExternalDataset:
    classification: str
    source: str
    name: str
    path: Path
    data: pd.DataFrame
    metadata: Mapping[str, Any]


def repository_data_root() -> Path:
    """Return the repository's canonical scientific-data directory."""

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
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FileNotFoundError(
            f"missing {classification} dataset metadata: {metadata_path}"
        ) from None
    except json.JSONDecodeError as exc:
        raise DatasetFormatError(f"invalid JSON metadata: {metadata_path}") from exc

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
    if not isinstance(string_columns, list) or not set(string_columns) <= set(columns):
        raise DatasetFormatError(f"dataset {name!r} has invalid string_columns")

    try:
        frame = pd.read_csv(path, dtype={column: str for column in string_columns})
    except (OSError, ValueError) as exc:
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
        values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
        allow_missing = bool(
            isinstance(specification, dict) and specification.get("allow_missing", False)
        )
        if np.any(np.isinf(values)) or (not allow_missing and np.any(np.isnan(values))):
            raise DatasetFormatError(f"dataset {path} has invalid numeric values in {column}")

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
