"""Streaming checksums for versioned primitive point-store payloads."""
from pathlib import Path
import hashlib

REQUIRED_PAYLOADS = frozenset({"final_state.npz", "diagnostics.npz"})
OPTIONAL_PAYLOADS = frozenset({"history.npz", "snapshots.npz", "checkpoint.json"})


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def point_payload_checksums(directory):
    directory = Path(directory)
    names = REQUIRED_PAYLOADS | OPTIONAL_PAYLOADS
    present = {name for name in names if (directory / name).is_file()}
    if not REQUIRED_PAYLOADS <= present:
        raise ValueError("point store lacks required payloads")
    return {name: sha256_file(directory / name) for name in sorted(present)}


def verify_point_payloads(directory, manifest, *, selected=None):
    """Reject missing, unexpected or modified raw payloads in schema 3.

    Schemas 1 and 2 remain readable as legacy, unverified scientific data.
    Selected reads avoid scanning large histories that are not requested.
    """
    if manifest.get("schema_version") not in {3}:
        return
    directory = Path(directory)
    checksums = manifest.get("payload_sha256")
    allowed = REQUIRED_PAYLOADS | OPTIONAL_PAYLOADS
    if not isinstance(checksums, dict) or not REQUIRED_PAYLOADS <= checksums.keys() or not checksums.keys() <= allowed:
        raise ValueError("point payload checksum manifest is incomplete or invalid")
    present = {name for name in allowed if (directory / name).is_file()}
    if present != checksums.keys():
        raise ValueError("point payload inventory differs from manifest")
    names = present if selected is None else present & set(selected)
    for name in sorted(names):
        if sha256_file(directory / name) != checksums[name]:
            raise ValueError(f"point payload checksum mismatch: {name}")
