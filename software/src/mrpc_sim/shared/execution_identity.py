"""Bind proposal point manifests to the actual resolved execution request.

This identity is distinct from a physical fingerprint and payload checksums.
It includes the complete serialized point, stop, schedule, recording and
producing simulation digest, with a unique run identity retained on resume.
Historical unbound regions remain readable, not resumable by the new runner.
"""
import hashlib
import json
from pathlib import Path


def point_execution_identity(run_id, stop, digest, point, recording, operations):
    payload = {
        "version": 1, "run_id": run_id, "stop": stop, "digest": digest,
        "point": point, "recording": recording, "operations": operations,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def verify_region_point_identity(region, point_manifest, point_id):
    """Refuse a mismatched point in a bound region; retain historical reads."""
    run_id = region.get("proposal_execution_id")
    identities = region.get("point_execution_identities")
    stored = point_manifest.get("proposal_execution_identity")
    if run_id is None and identities is None and stored is None:
        return  # historical unbound region, not certified execution identity
    if not isinstance(run_id, str) or not run_id or not isinstance(identities, dict):
        raise RuntimeError("invalid proposal execution identity")
    expected = identities.get(point_id)
    if not isinstance(expected, str) or stored != expected:
        raise RuntimeError(f"point {point_id!r} does not match proposal execution identity")
    point = point_manifest.get("point", {})
    execution = point_manifest.get("execution", {})
    if point.get("point_id") != point_id or point_manifest.get("simulation_input_digest") != region.get("simulation_input_digest"):
        raise RuntimeError(f"point {point_id!r} has incompatible execution provenance")
    actual = point_execution_identity(
        run_id, region.get("stop_policy"), point_manifest.get("simulation_input_digest"),
        point, execution.get("recording_policy"), execution.get("operation_schedule"),
    )
    if actual != expected:
        raise RuntimeError(f"point {point_id!r} has incompatible execution provenance")


def verify_point_parent_region(directory, manifest):
    directory = Path(directory)
    if directory.parent.name != "points":
        return
    region_path = directory.parent.parent / "region_manifest.json"
    if region_path.is_file():
        region = json.loads(region_path.read_text(encoding="utf-8"))
        verify_region_point_identity(region, manifest, directory.name)
    elif manifest.get("proposal_execution_identity") is not None:
        raise RuntimeError("bound point lacks its proposal region manifest")
