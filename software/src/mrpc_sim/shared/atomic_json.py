"""Shared publication of checksum-bearing JSON commit markers."""
from pathlib import Path
import json
import os
import tempfile


def atomic_write_json(target, payload):
    """Flush a same-directory temporary file, replace the target, clean up on failure."""
    target = Path(target)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=target.parent,
            prefix=f".{target.stem}-", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
