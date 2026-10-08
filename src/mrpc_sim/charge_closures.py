from __future__ import annotations

"""Controlled registry for Step-1 deposited-charge closures.

The numerical implementations still live in :mod:`mrpc_sim.rate_loading` for
backward compatibility. This module adds the missing architectural layer:
model identity, provenance, scope and an explicit lookup API. The slow EQS
solver must not need to know where a particular q(E) closure came from.
"""

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
from typing import Any

import numpy as np

from .rate_loading import deposited_charge_and_derivative_C


class ChargeClosureRegistryError(ValueError):
    """Raised when the charge-closure registry is missing or inconsistent."""


@dataclass(frozen=True)
class ChargeClosureSpec:
    """Metadata describing one deposited-charge closure."""

    closure_id: str
    implementation_model: str
    category: str
    status: str
    provenance: str
    quantity: str
    field_coordinate: str
    source: str
    notes: str = ""
    gap_support_mm: tuple[float, ...] = ()
    reference_environment: dict[str, Any] | None = None


def default_charge_closure_registry_path() -> Path:
    cwd_candidate = Path.cwd() / "configs" / "registry" / "charge_closures.json"
    if cwd_candidate.is_file():
        return cwd_candidate
    return Path(__file__).resolve().parents[2] / "configs" / "registry" / "charge_closures.json"


def _load_payload(path: str | Path | None = None) -> dict[str, Any]:
    registry_path = Path(path) if path is not None else default_charge_closure_registry_path()
    if not registry_path.is_file():
        raise ChargeClosureRegistryError(
            f"Missing charge-closure registry: {registry_path}"
        )
    with registry_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    table = payload.get("charge_closures")
    if not isinstance(table, dict) or not table:
        raise ChargeClosureRegistryError(
            f"{registry_path} must contain a non-empty 'charge_closures' object"
        )
    return table


@lru_cache(maxsize=8)
def load_charge_closure_registry(
    path: str | Path | None = None,
) -> dict[str, ChargeClosureSpec]:
    """Load and cache closure metadata.

    Step 1 may be evaluated many times inside a nonlinear solve, so provenance
    lookup must not introduce repeated JSON I/O in the hot path. Callers should
    treat the returned dictionary as read-only.
    """

    table = _load_payload(path)
    out: dict[str, ChargeClosureSpec] = {}
    required = {
        "implementation_model",
        "category",
        "status",
        "provenance",
        "quantity",
        "field_coordinate",
        "source",
    }
    for closure_id, raw in table.items():
        if not isinstance(closure_id, str) or not closure_id.strip():
            raise ChargeClosureRegistryError("charge-closure ids must be non-empty strings")
        if not isinstance(raw, dict):
            raise ChargeClosureRegistryError(
                f"charge closure {closure_id!r} must be an object"
            )
        missing = sorted(required.difference(raw))
        if missing:
            raise ChargeClosureRegistryError(
                f"charge closure {closure_id!r} is missing: {', '.join(missing)}"
            )
        gap_support = raw.get("gap_support_mm", [])
        if not isinstance(gap_support, list):
            raise ChargeClosureRegistryError(
                f"charge closure {closure_id!r}.gap_support_mm must be a list"
            )
        out[closure_id] = ChargeClosureSpec(
            closure_id=closure_id,
            implementation_model=str(raw["implementation_model"]),
            category=str(raw["category"]),
            status=str(raw["status"]),
            provenance=str(raw["provenance"]),
            quantity=str(raw["quantity"]),
            field_coordinate=str(raw["field_coordinate"]),
            source=str(raw["source"]),
            notes=str(raw.get("notes", "")),
            gap_support_mm=tuple(float(v) for v in gap_support),
            reference_environment=raw.get("reference_environment"),
        )
    return out


def get_charge_closure_spec(
    closure_id: str,
    path: str | Path | None = None,
) -> ChargeClosureSpec:
    registry = load_charge_closure_registry(path)
    try:
        return registry[closure_id]
    except KeyError as exc:
        choices = ", ".join(sorted(registry))
        raise ChargeClosureRegistryError(
            f"unknown charge closure {closure_id!r}; choose {choices}"
        ) from exc


def configured_charge_closure_id(cfg: dict) -> str:
    """Return the configured physical closure id.

    During this migration, closure ids intentionally equal the historical
    ``rate_loading.deposited_charge_model`` names, so existing configurations do
    not change meaning.
    """

    return str(
        cfg.get("rate_loading", {}).get(
            "deposited_charge_model",
            "normalized_logistic",
        )
    )


def configured_charge_closure_spec(cfg: dict) -> ChargeClosureSpec:
    """Return controlled metadata for a repository-registered closure."""

    return get_charge_closure_spec(configured_charge_closure_id(cfg))


def evaluate_charge_closure(
    E_over_E0,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate q_dep and dq_dep/d(E/E0) for the configured closure.

    Built-in repository closures are checked against the controlled provenance
    registry. Runtime models registered through ``register_deposited_charge_model``
    remain evaluable for backward compatibility; such a model is intentionally
    *not* promoted to a controlled repository closure merely by existing at
    runtime.
    """

    implementation = configured_charge_closure_id(cfg)
    registry = load_charge_closure_registry()
    spec = registry.get(implementation)
    if spec is not None and implementation != spec.implementation_model:
        raise ChargeClosureRegistryError(
            f"closure {spec.closure_id!r} maps to implementation "
            f"{spec.implementation_model!r}, but configuration requests "
            f"{implementation!r}"
        )
    return deposited_charge_and_derivative_C(E_over_E0, cfg)
