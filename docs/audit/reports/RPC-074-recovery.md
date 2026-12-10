# RPC-074 recovery | Complete interrupted validation

Date 2026-12-10. Parent evidence `0a2fb217b58a964f53842012a96858a5b7d425ac`; implementation `51b92d52d651d4a6bae2c682c59acb5c1c0c127e`. PR #35 remains draft; main unchanged. Partial evidence diff contains only authorized CONTINUATION and RPC-074-execution.md. Independent inspection of exact implementation PR job 149236476846 confirms **589 passed, 4 warnings in 31.13 s**. Exact push and PR workflows succeeded; evidence push succeeded and evidence PR was still running when inspected. No software failure established. Local validation stopped after an operator-added guard incorrectly compared the new source digest to the baseline. The guard exit was not logged; prior three command exits were 0. No local regression tests or after snapshot were executed. Original partial logs are reported retained, not directly accessible to ChatGPT. No code change justified.

## READY recovery packet

Explicit authorization for one recovery execution of RPC-074 at the **original implementation SHA**, not this documentation-only handover SHA. Do not repeat the successful baseline snapshot: verify its retained hashes and reuse it read-only. Keep the prior partial artifact directory unchanged. Use the existing reusable worktree only; no new worktree or repository directory, no local code repair, retry or production simulation. Run in one shell, inspect registration and ignored files before switching, verify remote unchanged before full suite and evidence push. Main/stashes/data preserved. Stop and report any failure. The new digest MUST differ from baseline; both new preflights MUST equal the recorded new digest. Do not introduce contradictory additional checks.

```bash
ROOT="$HOME/REPOSITORIES/rpc-electroquasistatic-simulation"
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
TESTED=51b92d52d651d4a6bae2c682c59acb5c1c0c127e
BASE_DIGEST=e0da8a2fbc911248c813bc1f41cf67510113724c00f69486e9558e95f7775a18
NEW_DIGEST=c9f83150bbc952a6ff5e8d64c5683f49055386dff0306cb38d6b412baa95760d
PREV="$HOME/rpc-eqs-audit-artifacts/rpc074-$TESTED"
ART="$HOME/rpc-eqs-audit-artifacts/rpc074-recovery-$TESTED"
cd "$ROOT" || exit 1
git fetch origin || exit 1
HEAD_SHA=$(git rev-parse origin/audit/scientific-transparency) || exit 1
# Verify HEAD_SHA is the READY recovery handover, and ownership is local Codex.
git merge-base --is-ancestor "$TESTED" "$HEAD_SHA" || exit 1
git diff --name-only "$TESTED" "$HEAD_SHA"
# Confirm only audit documentation changed since TESTED.
git worktree list --porcelain
cd "$WT" || exit 1
test "$(git rev-parse --show-toplevel)" = "$WT" || exit 1
test "$(git rev-parse --git-common-dir | xargs realpath)" = "$(git -C "$ROOT" rev-parse --absolute-git-dir)" || exit 1
test -z "$(git status --porcelain --untracked-files=all)" || exit 1
git status --short --ignored
# Inspect ignored paths; only disposable caches permitted. Confirm sole registered audit worktree.
if git symbolic-ref -q HEAD; then exit 1; fi
git merge-base --is-ancestor HEAD "$HEAD_SHA" || exit 1
PY="$ROOT/.venv/bin/python"
mkdir "$ART" || exit 1
run_logged() {
    name="$1"; shift
    env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg "$@" >"$ART/$name.log" 2>&1
    rc=$?
    printf '%s\n' "$rc" >"$ART/$name.exit"
    case "$name" in plan_after) wc -c "$ART/$name.log";; *) cat "$ART/$name.log";; esac
    return "$rc"
}
run_logged retained_baseline "$PY" -c 'import hashlib,sys; from pathlib import Path; p=Path(sys.argv[1]); expected={"baseline_preflight.log":"02f6ad707f95b22f61219e7ddfc9fac58ae8538927bf1049b583b1d80dc3b12b","plan_before.log":"542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7","plan_input_snapshot.py":"0401acd39fcb8668d290843bae271ecc4e5979dd4ad5f49e6a7e4bc1b50b7c53"}; assert all(hashlib.sha256((p/k).read_bytes()).hexdigest()==v for k,v in expected.items()); assert all((p/k).read_bytes()==b"0\n" for k in ("baseline_preflight.exit","plan_before.exit","preflight.exit")); assert sys.argv[2] in (p/"baseline_preflight.log").read_text(); print("Retained baseline and snapshot script verified", expected)' "$PREV" "$BASE_DIGEST" || exit 1
git switch --detach "$TESTED" || exit 1
git show "$TESTED:software/tests/plan_input_snapshot.py" >"$ART/plan_input_snapshot.py" || exit 1
cmp "$PREV/plan_input_snapshot.py" "$ART/plan_input_snapshot.py" || exit 1
preflight() {
    run_logged "$1" "$PY" -c 'import os,sys; from pathlib import Path; import mrpc_sim,mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; root=Path(sys.argv[1]).resolve(); d=simulation_code_digest(); print(sys.executable,os.environ["PYTHONPATH"],os.environ["MPLBACKEND"],mrpc_sim.__file__,mrpc_analysis.__file__,project_configs_root(),d,sep="\n"); assert Path(os.environ["PYTHONPATH"]).resolve()==root/"software/src"; assert os.environ["MPLBACKEND"]=="Agg"; assert all(Path(m.__file__).resolve().is_relative_to(root/"software/src") for m in (mrpc_sim,mrpc_analysis)); assert Path(project_configs_root()).resolve()==root/"configs"; assert d==sys.argv[2] and d!=sys.argv[3], "new digest must equal recorded implementation digest and differ from baseline"' "$WT" "$NEW_DIGEST" "$BASE_DIGEST"
}
preflight preflight || exit 1
# Verify 234 tracked configs and 37 tracked data/resource files as in RPC-073/074.
run_logged plan_after timeout 180 "$PY" "$ART/plan_input_snapshot.py" "$WT" || exit 1
run_logged plan_compare "$PY" -c 'import json,sys,collections; from pathlib import Path; a,b=(Path(p).read_bytes() for p in sys.argv[1:]); assert a==b, "resolved plan inputs changed"; p=json.loads(a); c=collections.Counter(q["dimension"] for v in p.values() for q in v["points"]); assert len(p)==29 and c=={"2D":337,"3D":208}; print(len(p), dict(c), "byte-identical plan inputs")' "$PREV/plan_before.log" "$ART/plan_after.log" || exit 1
run_logged compile "$PY" -m compileall -q software/src/mrpc_sim software/tests/test_solver_configuration_keys.py || exit 1
run_logged focused timeout 180 "$PY" -m pytest -q software/tests/test_solver_configuration_keys.py software/tests/test_configuration_integrity.py software/tests/test_effective_newton_policy.py software/tests/test_effective_ordinary_linear_policy.py software/tests/test_effective_capacitance_policy.py software/tests/test_newton_contract.py software/tests/test_cached_linear_contract.py software/tests/test_split_eqs.py software/tests/test_stationary_eqs_constraints.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py || exit 1
git fetch origin || exit 1
test "$(git rev-parse origin/audit/scientific-transparency)" = "$HEAD_SHA" || exit 1
test "$(git rev-parse HEAD)" = "$TESTED" || exit 1
preflight full_preflight || exit 1
run_logged full timeout 600 "$PY" -m pytest -q software/tests || exit 1
sha256sum "$ART"/*.log "$ART"/*.exit "$ART/plan_input_snapshot.py"
```

Expected full 589 tests/4 known warnings; actual outcomes govern. Append recovery results to RPC-074-execution.md, preserve prior attempt; record exact tested vs remote handover SHAs, reused baseline hash, new artifact path and hashes, exit codes, plan comparison, test results and all deviations. Set CONTINUATION EXECUTED or BLOCKED and return ChatGPT ownership. Only these two documentation files authorized; normal fast-forward evidence commit on current remote head after recheck (do not push from detached TESTED). No merge. Next ChatGPT: accept RPC-074 if evidence complete, then mesh configuration validation and inheritance provenance.
