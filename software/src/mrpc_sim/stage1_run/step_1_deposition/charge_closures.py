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
from mrpc_sim.shared.resources import project_configs_root
from mrpc_sim.shared.strict_json import load_strict_json
from typing import Any

import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import (
    CHARGE_MODELS, deposited_charge_and_derivative_C,
    _qeg_table_context, _qeg_field_support, _qeg_axis_outside,
)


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
    return project_configs_root() / "shared/charge_closures/catalog.json"


def _load_payload(path: str | Path | None = None) -> dict[str, Any]:
    registry_path = Path(path) if path is not None else default_charge_closure_registry_path()
    if not registry_path.is_file():
        raise ChargeClosureRegistryError(
            f"Missing charge-closure registry: {registry_path}"
        )
    payload = load_strict_json(registry_path)
    if not isinstance(payload, dict):
        raise ChargeClosureRegistryError(f"{registry_path} must contain an object")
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


def _effective_qeg_parameters(cfg, spec):
    """Resolve the actual prepared table, including an explicit override."""
    parameters = dict(cfg.get("rate_loading", {}).get("tabulated_qEg_lut", {}))
    override = parameters.get("table_file")
    if override is not None and not isinstance(override, str):
        raise ValueError("tabulated_qEg_lut.table_file must be a relative path string")
    if (override is None or not override.strip()) and spec is not None and spec.table_file:
        parameters["table_file"] = spec.table_file
    return parameters


def evaluate_charge_closure(
    E_abs_V_m,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate q_dep and dq_dep/d|E| (C m/V) for the configured closure.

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
            rate_loading[implementation_model] = _effective_qeg_parameters(cfg, spec)
        evaluation_cfg = {**cfg, "rate_loading": rate_loading}
    return deposited_charge_and_derivative_C(E_abs_V_m, evaluation_cfg)


def charge_closure_scope_warnings(cfg: dict) -> tuple[str, ...]:
    """Describe nominal support using the same effective LUT as runtime."""
    closure_id = configured_charge_closure_id(cfg)
    spec = load_charge_closure_registry().get(closure_id)
    if closure_id != "tabulated_qEg_lut" and (
        spec is None or spec.implementation_model != "tabulated_qEg_lut"
    ):
        return ()
    policy = (spec.extrapolation_policy or {}) if spec is not None else {}
    table_config = _effective_qeg_parameters(cfg, spec)
    evaluation_cfg = {**cfg, "rate_loading": {
        **cfg.get("rate_loading", {}), "tabulated_qEg_lut": table_config,
    }}
    context = _qeg_table_context(evaluation_cfg, closure_id)
    gaps, pressures, _, gap_mm, pressure = context
    voltage = float(cfg["electrical"]["voltage_per_gap_V"])
    nominal_field = voltage / gap_mm / 100.
    if not np.isfinite(nominal_field) or nominal_field <= 0.:
        raise ValueError("nominal field must be finite and positive for scope diagnostics")
    messages = []
    if _qeg_axis_outside(gap_mm, gaps):
        mode = policy.get("gap_outside", "clamp")
        if mode == "constant_assumption" and len(gaps) == 1:
            messages.append(
                f"closure {closure_id}: gap {gap_mm:g} mm is outside the single-gap table anchor "
                f"({gaps[0]:g} mm); the catalog declares constant gap extension as a modeling assumption"
            )
        else:
            messages.append(
                f"closure {closure_id}: gap {gap_mm:g} mm is outside table support "
                f"[{gaps[0]:g}, {gaps[-1]:g}] mm; runtime policy is clamp"
            )
    if _qeg_axis_outside(pressure, pressures):
        messages.append(
            f"closure {closure_id}: pressure {pressure:g} mbar is outside table support "
            f"[{pressures[0]:g}, {pressures[-1]:g}] mbar; runtime policy is clamp"
        )

    lower, upper = _qeg_field_support(context)
    if nominal_field < lower:
        messages.append(
            f"closure {closure_id}: nominal field {nominal_field:g} kV/cm is below "
            f"a contributing table curve's lower limit ({lower:g} kV/cm); "
            "runtime policy is zero below that curve (declared turnoff convention)"
        )
    if nominal_field > upper + 1e-10:
        messages.append(
            f"closure {closure_id}: nominal field {nominal_field:g} kV/cm exceeds "
            f"a contributing table curve's upper limit ({upper:g} kV/cm); "
            "runtime policy is clamp"
        )
    return tuple(messages)


def evaluate_active_charge_closure(E_abs_V_m, cfg: dict, blocked_columns):
    """Evaluate the physical closure only at active source locations."""
    field = np.asarray(E_abs_V_m, dtype=float)
    blocked = np.asarray(blocked_columns, dtype=bool)
    if field.shape != blocked.shape:
        raise ValueError("charge-closure field and blocked mask must share shape")
    charge = np.zeros_like(field)
    derivative = np.zeros_like(field)
    active = ~blocked
    if np.any(active):
        charge[active], derivative[active] = evaluate_charge_closure(field[active], cfg)
    return charge, derivative


def clear_charge_closure_caches():
    """Refresh all prepared closure inputs at a model-construction boundary."""
    from .closure_inputs import _load_catalog, _load_numeric_table_cached
    load_charge_closure_registry.cache_clear()
    _load_catalog.cache_clear()
    _load_numeric_table_cached.cache_clear()
