"""Implementation identity for common and campaign analysis products."""

from __future__ import annotations

import hashlib
from pathlib import Path


def analysis_implementation_digest() -> str:
    """Hash current analysis source bytes, independently of simulation inputs.

    External measurements are not inputs to common point derivation. Campaign
    products that consume them must record the exact dataset bytes separately.
    """
    package = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256(b"mrpc-analysis-implementation-v1\0")
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(package).as_posix().encode("utf-8")
        data = path.read_bytes()
        digest.update(len(relative).to_bytes(8, "big"))
        digest.update(relative)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()
