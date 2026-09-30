from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


def _deep_merge(base: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(base)
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = deepcopy(value)
    return out


def load_config(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        config = json.load(f)
    parent = config.pop("_extends", None)
    if parent is None:
        return config
    base = load_config(path.parent / parent)
    return _deep_merge(base, config)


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
