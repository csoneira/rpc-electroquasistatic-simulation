"""RPC-190: explicit coverage manifest, no shell wildcard or repeat benchmark.

Execute from pinned candidate worktree; script is exported from control commit.
All evidence is written to a fresh external directory. Stop on first failure.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter

CANDIDATE = "17d7461544e7949cfbec5ae439158c6de1aeb9ea"
DIGEST = "1f4bc5ed2fa20593dd6df6e2ada8860efc25c49cd01c4eef188b677fc3ccaf80"
PREFIX = "software/tests/"
PRIOR = tuple(PREFIX + "test_microphysics_" + name + ".py" for name in (
    "charge_response", "deposition_profiles", "domain_geometry",
    "electrical_preprocessing", "electrode_geometry", "fields", "finite_feed",
    "input", "input_3d", "local_action_benchmark", "local_eqs_action",
    "local_eqs_output", "physical_field_contract", "planar_assembly",
    "profile_output", "state",
))
MISSING = (PREFIX + "test_kernel_projection.py", PREFIX + "test_physical_kernel.py")
BENCHMARK = "test_local_action_benchmark_equivalence_and_evidence"
OLD = Path.home() / "rpc-eqs-audit-artifacts/rpc187-2026-12-16_13-39-46/benchmark.json"
NEW = Path.home() / "rpc-eqs-audit-artifacts/rpc188-2026-12-16_14-27-51"
HASHES = {
    OLD: "7db254ae8b8fa6c39694095bab20f310fc05d53bff20d402891403c78793bc8c",
    NEW / "benchmark.json": "880c853a874187f0fe0633c8dc407f8c37fd179ab2307b0706eae1158b42a9fb",
    NEW / "pytest.log": "6c664577d8eb9b330e528e01288e4ee886e69117efa2e4169c2f08ff525b9454",
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def write_json(path, value):
    with path.open("x", encoding="utf-8") as file:
        json.dump(value, file, indent=2, allow_nan=False)
        file.write("\n")


def run(art, label, args):
    command = [sys.executable, "-B", "-m", "pytest", "-q", "-p",
               "no:cacheprovider", *args]
    print(json.dumps(command), flush=True)
    start = time.monotonic()
    path = art / (label + ".log")
    with path.open("x", encoding="utf-8") as out:
        result = subprocess.run(command, stdout=out, stderr=subprocess.STDOUT,
                                check=False)
    write_json(art / (label + "-status.json"),
               {"command": command, "exit": result.returncode,
                "elapsed_s": time.monotonic() - start, "log_sha256": sha(path)})
    require(result.returncode == 0, f"{label} exited {result.returncode}")
    return path.read_text(encoding="utf-8")


def nodes(text):
    found = [line.strip() for line in text.splitlines()
             if line.startswith(PREFIX) and "::test_" in line]
    require(len(found) == len(set(found)), "duplicate collected node")
    return set(found)


def summarize(art):
    old, new = (json.loads(p.read_text(encoding="utf-8"))
                for p in (OLD, NEW / "benchmark.json"))
    def key(c):
        return (c["dimension"], c["state"], c["flux_scale"], c["spacing_mm"])
    before = {key(c): c for c in old["cases"]}
    after = {key(c): c for c in new["cases"]}
    require(len(before) == len(after) == 16 and before.keys() == after.keys(),
            "benchmark case mismatch")
    rows = []
    for k in sorted(after):
        a, b = before[k], after[k]
        for field in ("nodes", "source_slots", "physical_sources", "config_sha256"):
            require(a[field] == b[field], f"benchmark {field} mismatch: {k}")
        row = dict(zip(("dimension", "state", "flux_scale", "spacing_mm"), k))
        for field in ("native_over_action_current", "native_over_action_pair",
                      "binding_setup_ns"):
            row[field] = {"old": a[field], "new": b[field]}
        for method in ("native_current", "native_pair", "action_current",
                       "action_pair", "diagnostic_pair"):
            row[method] = {label: {
                "median_ns_per_call": c["measurements"][method]["median_ns_per_call"],
                "incremental_traced_peak_bytes": c["measurements"][method]["incremental_traced_peak_bytes"],
            } for label, c in (("old", a), ("new", b))}
        rows.append(row)
    write_json(art / "retained-benchmark-summary.json", rows)
    for row in rows:
        print(json.dumps({k: row[k] for k in (
            "dimension", "state", "flux_scale", "spacing_mm",
            "native_over_action_current", "native_over_action_pair")}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--art", type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    art = args.art.resolve()
    require(art.is_dir() and not art.is_relative_to(root), "external evidence required")
    require(git("rev-parse", "HEAD") == CANDIDATE, "wrong candidate")
    require(not git("status", "--porcelain=v2", "--untracked-files=all", "--ignored"),
            "dirty worktree")
    import mrpc_sim
    from mrpc_sim.storage.timing_log import simulation_code_digest
    require(Path(mrpc_sim.__file__).resolve().is_relative_to(root / "software/src"),
            "wrong import origin")
    require(simulation_code_digest() == DIGEST, "wrong simulation digest")
    require(all((root / p).is_file() for p in PRIOR + MISSING), "manifest path missing")
    for path, digest in HASHES.items():
        require(sha(path) == digest, f"prior evidence hash mismatch: {path.name}")
    log = (NEW / "pytest.log").read_text(encoding="utf-8")
    require(re.search(r"\b199 passed\b", log) and
            "RPC_LOCAL_ACTION_BENCHMARK_METADATA" in log, "prior evidence incomplete")
    prior = nodes(run(art, "prior-collection", ["--collect-only", *PRIOR]))
    complete = nodes(run(art, "complete-collection", [
        "--collect-only", *PRIOR, *MISSING, "-k", "not " + BENCHMARK]))
    benchmark = {n for n in prior if n.endswith("::" + BENCHMARK)}
    added = complete - prior
    require(len(prior) == 199 and len(benchmark) == 1 and len(complete) == 229,
            "unexpected collection counts")
    require(prior - complete == benchmark, "unexpected removed test")
    counts = Counter(n.split("::", 1)[0] for n in added)
    require(counts == Counter({MISSING[0]: 14, MISSING[1]: 17}),
            "unexpected omitted node set")
    write_json(art / "coverage.json", {
        "prior_nodes": 199, "prior_nonbenchmark": 198, "complete_nodes": 229,
        "missing_nodes": sorted(added), "excluded_benchmark": sorted(benchmark),
    })
    result = run(art, "pytest", list(MISSING))
    require(re.search(r"\b31 passed\b", result) and
            not re.search(r"\b\d+ (?:failed|skipped|xfailed|xpassed|deselected|error)\b", result),
            "omitted test count/status mismatch")
    summarize(art)
    require(not git("status", "--porcelain=v2", "--untracked-files=all", "--ignored"),
            "worktree changed")
    print("RPC-190 PASS: 198 + 31 = 229 non-benchmark tests; no benchmark rerun", flush=True)


if __name__ == "__main__":
    main()
