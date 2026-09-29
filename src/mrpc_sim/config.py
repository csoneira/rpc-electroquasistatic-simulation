from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


def load_config(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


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
