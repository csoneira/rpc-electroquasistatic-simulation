"""Strict JSON reader for scientific input declarations."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_constant(token: str) -> None:
    raise ValueError(f"nonfinite JSON numeric token: {token}")


def _finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"nonfinite JSON numeric value: {token}")
    return value


def loads_strict_json(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_unique_pairs,
                      parse_constant=_reject_constant, parse_float=_finite_float)


def load_strict_json(path: str | Path) -> Any:
    return loads_strict_json(Path(path).read_text(encoding="utf-8"))
