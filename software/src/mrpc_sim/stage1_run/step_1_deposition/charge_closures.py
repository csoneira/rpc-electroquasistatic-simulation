from __future__ import annotations

"""Controlled registry for Step-1 deposited-charge closures.

The numerical implementations still live in :mod:`mrpc_sim.stage1_run.step_1_deposition.rate_loading` for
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

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS, deposited_charge_and_derivative_C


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
    table_file: str = ""
    notes: str = ""
    gap_support_mm: tuple[float, ...] = ()
    reference_environment: dict[str, Any] | None = None
    extrapolation_policy: dict[str, str] | None = None


def default_charge_closure_registry_path() -> Path:
    # The catalog and numerical tables must resolve from the same checkout.
    return (
        Path(__file__).resolve().parents[5]
        / "configs"
        / "shared"
        / "charge_closures"
        / "catalog.json"
    )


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
        extrapolation = raw.get("extrapolation_policy") or {}
        if raw["implementation_model"] == "tabulated_qEg_lut":
            required_policy = {
                "field_below", "field_above", "pressure_outside", "gap_outside"
            }
            if not isinstance(extrapolation, dict) or required_policy - set(extrapolation):
                raise ChargeClosureRegistryError(
                    f"q(E,P,g) closure {closure_id!r} needs explicit field, pressure, "
                    "and gap extrapolation policies"
                )
            allowed_policy = {
                "field_below": {"zero"},
                "field_above": {"clamp"},
                "pressure_outside": {"clamp"},
                "gap_outside": {"clamp", "constant_assumption"},
            }
            invalid_policy = [
                key for key, allowed in allowed_policy.items()
                if str(extrapolation[key]) not in allowed
            ]
            if invalid_policy:
                raise ChargeClosureRegistryError(
                    f"q(E,P,g) closure {closure_id!r} has unsupported extrapolation "
                    f"policy for {sorted(invalid_policy)}"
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
            table_file=str(raw.get("table_file", "")),
            notes=str(raw.get("notes", "")),
            gap_support_mm=tuple(float(v) for v in gap_support),
            reference_environment=raw.get("reference_environment"),
            extrapolation_policy={
                str(key): str(value)
                for key, value in raw.get("extrapolation_policy", {}).items()
            },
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
            "constant",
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
    implementation_model = (
        spec.implementation_model if spec is not None else implementation
    )
    if implementation_model not in CHARGE_MODELS:
        raise ChargeClosureRegistryError(
            f"closure {implementation!r} maps to unsupported implementation "
            f"{implementation_model!r}"
        )
    evaluation_cfg = cfg
    if spec is not None:
        rate_loading = {
            **cfg.get("rate_loading", {}),
            "deposited_charge_model": implementation_model,
        }
        if spec.table_file:
            model_parameters = dict(rate_loading.get(implementation_model, {}))
            model_parameters.setdefault("table_file", spec.table_file)
            rate_loading[implementation_model] = model_parameters
        evaluation_cfg = {**cfg, "rate_loading": rate_loading}
    return deposited_charge_and_derivative_C(E_over_E0, evaluation_cfg)


def charge_closure_scope_warnings(cfg: dict) -> tuple[str, ...]:
    """Describe nominal q(E,P,g) coordinates outside the prepared table support."""

    closure_id = configured_charge_closure_id(cfg)
    spec = load_charge_closure_registry().get(closure_id)
    if spec is None or not spec.table_file:
        return ()

    from mrpc_sim.stage1_run.step_1_deposition.closure_inputs import (
        load_numeric_charge_closure_input,
    )

    table = load_numeric_charge_closure_input(
        spec.table_file,
        ("gap_mm", "pressure_mbar", "field_kV_cm", "q_pC_per_gap"),
    )
    policy = spec.extrapolation_policy or {}
    messages = []
    gap_mm = float(cfg["geometry"]["gap_mm"])
    gaps = np.unique(table["gap_mm"])
    if gap_mm < gaps[0] or gap_mm > gaps[-1]:
        mode = policy.get("gap_outside", "clamp")
        if mode == "constant_assumption":
            messages.append(
                f"closure {closure_id}: gap {gap_mm:g} mm is outside the single-gap table anchor "
                f"({gaps[0]:g} mm); the catalog declares constant gap extension as a modeling assumption"
            )
        else:
            messages.append(
                f"closure {closure_id}: gap {gap_mm:g} mm is outside table support "
                f"[{gaps[0]:g}, {gaps[-1]:g}] mm; runtime policy is {mode}"
            )

    environment = cfg.get("environment", {})
    table_config = cfg.get("rate_loading", {}).get("tabulated_qEg_lut", {})
    pressure = environment.get("internal_pressure_mbar")
    if pressure is None:
        pressure = table_config.get("pressure_mbar", 1013.0)
    pressure = float(pressure)
    pressures = np.unique(table["pressure_mbar"])
    if pressure < pressures[0] or pressure > pressures[-1]:
        messages.append(
            f"closure {closure_id}: pressure {pressure:g} mbar is outside table support "
            f"[{pressures[0]:g}, {pressures[-1]:g}] mbar; runtime policy is "
            f"{policy.get('pressure_outside', 'clamp')}"
        )

    nominal_field = float(cfg["electrical"]["voltage_per_gap_V"]) / gap_mm / 100.0
    fields = np.unique(table["field_kV_cm"])
    if nominal_field < fields[0] or nominal_field > fields[-1]:
        mode = "zero" if nominal_field < fields[0] else policy.get("field_above", "clamp")
        messages.append(
            f"closure {closure_id}: nominal field {nominal_field:g} kV/cm is outside table support "
            f"[{fields[0]:g}, {fields[-1]:g}] kV/cm; runtime policy is {mode}"
        )
    return tuple(messages)


def evaluate_active_charge_closure(E_over_E0, cfg: dict, blocked_columns):
    """Evaluate the physical closure only at active source locations."""
    ratio = np.asarray(E_over_E0, dtype=float)
    blocked = np.asarray(blocked_columns, dtype=bool)
    if ratio.shape != blocked.shape:
        raise ValueError("charge-closure field and blocked mask must share shape")
    charge = np.zeros_like(ratio)
    derivative = np.zeros_like(ratio)
    active = ~blocked
    if np.any(active):
        charge[active], derivative[active] = evaluate_charge_closure(ratio[active], cfg)
    return charge, derivative


def clear_charge_closure_caches():
    """Refresh all prepared closure inputs at a model-construction boundary."""
    from .closure_inputs import _load_catalog, _load_numeric_table_cached
    load_charge_closure_registry.cache_clear()
    _load_catalog.cache_clear()
    _load_numeric_table_cached.cache_clear()
