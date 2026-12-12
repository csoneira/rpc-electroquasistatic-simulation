from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from mrpc_sim.shared.resources import project_configs_root
from mrpc_sim.shared.strict_json import loads_strict_json
from typing import Any


PHYSICAL_CONFIG_KEYS = frozenset(
    {
        "geometry",
        "geometry3d",
        "electrical",
        "world",
        "world3d",
        "hv_feed",
        "rate_loading",
        "irradiation",
        "avalanche",
        "historical_case",
        "environment",
        "provenance",
        "physical_program",
    }
)
COMPUTATIONAL_CONFIG_KEYS = frozenset(
    {
        "mesh",
        "simulation",
        "electrostatics2d",
        "temporal2d",
        "temporal3d",
        "domain",
        "geometry_slice_2d",
        "plotting",
        "analysis",
        "stopping",
        "storage",
    }
)

def _deep_merge(base: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(base)
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = deepcopy(value)
    return out


def load_config(path: str | Path) -> dict[str, Any]:
    return _load_config(Path(path).resolve(), ())


def load_config_with_sources(path: str | Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Resolve inheritance and capture exact parsed file bytes, parent first."""
    sources: list[dict[str, Any]] = []
    config = _load_config(Path(path).resolve(), (), sources=sources)
    return config, sources


def _load_config(
    path: Path, ancestors: tuple[Path, ...], *,
    sources: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if path in ancestors:
        chain = " -> ".join(str(item) for item in (*ancestors, path))
        raise ValueError(f"cyclic configuration inheritance: {chain}")
    raw = path.read_bytes()
    config = loads_strict_json(raw.decode("utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"configuration root must be an object: {path}")
    parent = config.pop("_extends", None)
    if parent is not None and (not isinstance(parent, str) or not parent):
        raise ValueError(f"_extends must be a non-empty path string: {path}")
    if parent is None:
        merged = config
    else:
        base = _load_config((path.parent / parent).resolve(), (*ancestors, path), sources=sources)
        merged = _deep_merge(base, config)
    if sources is not None:
        sources.append({
            "path": str(path),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "declares_variables": "_variables" in config,
        })
    # Omission inherits the parent's declarations. An explicit _variables
    # object replaces them entirely (including {} to clear them), rather
    # than merging declarations from different setup levels.
    if "_variables" in config:
        merged["_variables"] = deepcopy(config["_variables"])
    return merged


def load_setup_variables(path: str | Path) -> dict[str, str]:
    """Return the named, explicitly-undetermined properties of a setup.

    A declaration maps a proposal variable name to a dotted configuration
    path, or to ``@point.<field>`` for values carried by the dimension-neutral
    phase-space point (such as layout or irradiation rate).
    """

    return _setup_variables(load_config(path), path)


def _setup_variables(config: dict[str, Any], path: str | Path) -> dict[str, str]:
    variables = config.get("_variables", {})
    if not isinstance(variables, dict):
        raise ValueError(f"_variables in {path} must be an object")
    normalized: dict[str, str] = {}
    for name, target in variables.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"_variables in {path} has an empty variable name")
        if not isinstance(target, str) or not target.strip():
            raise ValueError(f"_variables[{name!r}] in {path} must be a target path")
        normalized[name] = target
    return normalized


def load_config_pair(
    physical_setup: str | Path, computational_setup: str | Path
) -> dict[str, Any]:
    """Load and combine disjoint physical and computational setup files."""

    return _combine_setup_configs(load_config(physical_setup), load_config(computational_setup))


def load_config_pair_with_sources(
    physical_setup: str | Path, computational_setup: str | Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Return combined inputs, computational setup and same-read provenance.

    Sources are absolute resolved paths and SHA-256 of exact file bytes,
    ordered base to leaf. Variable declarations precede point expansion.
    """
    physical, physical_sources = load_config_with_sources(physical_setup)
    computational, computational_sources = load_config_with_sources(computational_setup)
    provenance = {
        "physical": {
            "sources": physical_sources,
            "variable_targets": _setup_variables(physical, physical_setup),
        },
        "computational": {
            "sources": computational_sources,
            "variable_targets": _setup_variables(computational, computational_setup),
        },
    }
    return _combine_setup_configs(physical, computational), computational, provenance


def _combine_setup_configs(
    physical: dict[str, Any], computational: dict[str, Any],
) -> dict[str, Any]:
    physical = {key: value for key, value in physical.items() if key != "_variables"}
    computational = {key: value for key, value in computational.items() if key != "_variables"}
    invalid_physical = set(physical) - PHYSICAL_CONFIG_KEYS
    invalid_computational = set(computational) - COMPUTATIONAL_CONFIG_KEYS
    overlap = set(physical) & set(computational)
    if invalid_physical or invalid_computational or overlap:
        details = []
        if invalid_physical:
            details.append(f"non-physical keys in physical setup: {sorted(invalid_physical)}")
        if invalid_computational:
            details.append(
                "non-computational keys in computational setup: "
                f"{sorted(invalid_computational)}"
            )
        if overlap:
            details.append(f"keys appear in both files: {sorted(overlap)}")
        raise ValueError(
            "invalid physical/computational setup split ("
            + "; ".join(details) + ")"
        )
    return {**physical, **computational}


def load_shared_default_config() -> dict[str, Any]:
    """Load the shared physical and computational defaults for model use."""

    shared = project_configs_root() / "shared"
    return load_config_pair(
        shared / "physical" / "defaults" / "default.json",
        shared / "computational" / "defaults" / "default.json",
    )


def with_overrides(config: dict[str, Any], **changes: Any) -> dict[str, Any]:
    """Return a deep-copied config with dotted-key overrides.

    Example: with_overrides(cfg, **{"geometry.gap_mm": 0.3})
    """
    out = deepcopy(config)
    for dotted, value in changes.items():
        parts = dotted.split(".")
        node = out
        for key in parts[:-1]:
            node = node[key]
        node[parts[-1]] = value
    return out


def preserve_3d_material_interfaces(mesh_cfg):
    """Select the common interface contract for 3D geometry and assembly."""
    value = mesh_cfg.get("preserve_material_interfaces", True)
    if not isinstance(value, bool):
        raise ValueError("temporal3d.mesh.preserve_material_interfaces must be a boolean")
    return value
