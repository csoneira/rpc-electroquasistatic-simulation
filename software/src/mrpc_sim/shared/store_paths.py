"""Path checks for managed proposal stores on a trusted filesystem."""
from pathlib import Path


def safe_component(value, label="identifier"):
    if (not isinstance(value, str) or not value or value != value.strip()
            or value in {".", ".."} or any(ch in value for ch in ("/", chr(92), ":", chr(0)))):
        raise ValueError(f"{label} must be a non-empty single path component")
    return value


def managed_path(root, *components):
    path = Path(root)
    for component in components:
        path = path / safe_component(component, "store path component")
        if path.is_symlink():
            raise ValueError(f"managed store path must not be a symbolic link: {path}")
    return path


def region_point_ids(manifest):
    order = manifest.get("point_order")
    if not isinstance(order, list) or not order:
        raise RuntimeError("region manifest has no non-empty point_order")
    ids = tuple(safe_component(value, "point ID") for value in order)
    if len(set(ids)) != len(ids):
        raise RuntimeError("region manifest point_order contains duplicate point IDs")
    return ids


def validate_run_paths(root, point_ids):
    managed_path(root, "region_manifest.json")
    managed_path(root, "points")
    for point_id in point_ids:
        directory = managed_path(root, "points", point_id)
        for name in ("manifest.json", "final_state.npz", "diagnostics.npz",
                     "history.npz", "snapshots.npz", "checkpoint.json"):
            managed_path(directory, name)
    # Timing is proposal-level (a sibling of the run directory).
    managed_path(Path(root).parent, "metadata", "execution_timing.csv")
