"""Read-only independent Git-object verification of frozen simulation inputs."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

from mrpc_sim.shared.resources import project_configs_root
from mrpc_sim.storage import timing_log

FROZEN = "03689c2ffcc093348261b4a641e1cdbe3e4679fd"
BLOCKED = "37829dad7c83b8644ea4d11c1306008f50acf0f9"
EXPECTED_PARENT = "b7573e6324a61e8d00f9a8e458ea0c0cb73e87dc"
REPORTED_225 = "8d704b03099d43440236562e47afc88e18ac9ea002abaa21f26f20acb31549fa"
REPORTED_226 = "bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a"
FIXED = {
    "pyproject.toml",
    "software/orchestration/run_proposal.py",
    "configs/shared/physical/materials.json",
}


def selected(name):
    p = PurePosixPath(name)
    if any(v.startswith(".") or v == "__pycache__" for v in p.parts):
        return False
    return (name in FIXED
            or (name.startswith("software/src/mrpc_sim/") and p.suffix == ".py")
            or (name.startswith("configs/shared/charge_closures/")
                and p.suffix in {".csv", ".json"}))


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def inventory(root, revision):
    out = {}
    for entry in git(root, "ls-tree", "-r", "-z", "--full-tree", revision).split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        name = raw_name.decode("utf-8")
        if not selected(name):
            continue
        mode, kind, oid = meta.decode("ascii").split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise RuntimeError(f"unsupported fingerprint object: {name} {mode} {kind}")
        out[name] = (mode, oid)
    return out


def digest_from_git(root, entries):
    d = hashlib.sha256(b"mrpc-simulation-inputs-v2\0")
    manifest = []
    mismatches = []
    for name in sorted(entries, key=PurePosixPath):
        mode, oid = entries[name]
        data = git(root, "cat-file", "blob", oid)
        path = root / name
        if not path.is_file() or path.is_symlink() or path.read_bytes() != data:
            mismatches.append(name)
        raw_name = name.encode("utf-8")
        d.update(len(raw_name).to_bytes(8, "big"))
        d.update(raw_name)
        d.update(len(data).to_bytes(8, "big"))
        d.update(data)
        manifest.append({"path": name, "mode": mode, "git_blob": oid,
                         "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return d.hexdigest(), manifest, mismatches


def main():
    root = Path(sys.argv[1]).resolve()
    head = git(root, "rev-parse", "HEAD").decode().strip()
    parent = git(root, "rev-parse", "HEAD^").decode().strip()
    before = git(root, "status", "--porcelain", "--untracked-files=all", "--ignored")
    entries = inventory(root, head)
    same_tree_inputs = entries == inventory(root, FROZEN) == inventory(root, BLOCKED)
    calculated, manifest, byte_mismatches = digest_from_git(root, entries)
    configs = project_configs_root().resolve()
    module = Path(timing_log.__file__).resolve()
    package = root / "software/src/mrpc_sim"
    filesystem = {p.relative_to(root).as_posix()
                  for p in (*package.rglob("*.py"),
                            *(root / "configs/shared/charge_closures").rglob("*"))
                  if p.is_file() and selected(p.relative_to(root).as_posix())}
    filesystem |= {name for name in FIXED if (root / name).is_file()}
    explicit = timing_log.simulation_code_digest(root)
    default = timing_log.simulation_code_digest()
    after = git(root, "status", "--porcelain", "--untracked-files=all", "--ignored")
    checks = {
        "expected_parent": parent == EXPECTED_PARENT,
        "clean_before_and_after": not before and not after,
        "same_git_inputs": same_tree_inputs,
        "expected_input_count_and_bytes": len(entries) == 109
            and sum(v["bytes"] for v in manifest) == 1206856,
        "all_worktree_bytes_match_git": not byte_mismatches,
        "same_filesystem_input_set": filesystem == set(entries),
        "checkout_resource_root": configs == root / "configs",
        "checkout_import": module == package / "storage/timing_log.py",
        "independent_explicit_default_agree": calculated == explicit == default,
        "reproduces_blocked_measurement": calculated == REPORTED_226,
    }
    print(json.dumps({
        "head": head, "parent": parent, "root": str(root),
        "resource_root": str(configs), "module": str(module),
        "git_digest": calculated, "explicit_digest": explicit, "default_digest": default,
        "rpc225_reported": REPORTED_225, "rpc226_reported": REPORTED_226,
        "checks": checks, "byte_mismatches": byte_mismatches,
        "extra_filesystem_inputs": sorted(filesystem - set(entries)),
        "missing_filesystem_inputs": sorted(set(entries) - filesystem),
        "manifest": manifest,
    }, indent=2, sort_keys=True))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
