#!/usr/bin/env bash
# RPC-150: atomic v0.4.0 candidate and genuine reference preparation.
set -uo pipefail
CANDIDATE=b793cf902ee1912b6d97802aad8a3cd83a859eca
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/develop) || exit 2
HANDOVER=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER" | grep -Fx 'Status: READY' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fx 'Owner: CODEX' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fx 'Packet: [RPC-150](../reports/RPC-150-execution-packet.md)' || exit 2
SEQ=$(printf '%s\n' "$HANDOVER" | sed -n 's/^Sequence: //p')
[[ "$SEQ" =~ ^[1-9][0-9]*$ ]] || exit 2
test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$BASE" || exit 2
git merge-base --is-ancestor "$CANDIDATE" "$BASE" || exit 2
if git cat-file -e "$BASE:docs/audit/reports/RPC-150-execution.md" 2>/dev/null; then exit 2; fi
STAMP=$(TZ=Europe/Bucharest date +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc150-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" && mkdir "$ART" || exit 2
START=$SECONDS
(
 set -euo pipefail
 git worktree list --porcelain | grep -Fx "worktree $WT"
 cd "$WT"
 if git symbolic-ref -q HEAD; then exit 2; fi
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$BASE"
 timeout 15s git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop
 test "$(git rev-parse origin/develop)" = "$BASE"
 git merge-base --is-ancestor "$CANDIDATE" "$BASE"
 git merge-base --is-ancestor HEAD "$CANDIDATE"
 git switch --detach "$CANDIDATE"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$WT/software/src"
 PY=""
 for P in "${RPC_PYTHON:-}" /usr/bin/python3 "$(command -v python3 || true)" "$ROOT/.venv/bin/python"; do
   test -n "$P" && test -x "$P" || continue
   if timeout 5s "$P" -c 'import sys,pathlib,numpy,scipy,mrpc_sim; from mrpc_sim.storage.timing_log import simulation_code_digest; assert pathlib.Path(mrpc_sim.__file__).resolve().is_relative_to(pathlib.Path.cwd()/"software/src"); print(sys.executable,sys.version,numpy.__version__,scipy.__version__,simulation_code_digest())'; then PY="$P"; break; fi
 done
 test -n "$PY"
 grep -Fx 'version = "0.3.0"' pyproject.toml
 test "$("$PY" -c 'from mrpc_sim.storage.timing_log import simulation_code_digest; print(simulation_code_digest())')" = bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58
 # The remote candidate must have unchanged runtime inputs and tests.
 git diff --quiet "$CANDIDATE" "$BASE" -- software/src configs software/orchestration software/tests pyproject.toml
 git show "$BASE:pyproject.toml" > "$ART/pyproject-before.toml"
 test "$(grep -Fxc 'version = "0.3.0"' "$ART/pyproject-before.toml")" = 1
 sed 's/^version = "0\.3\.0"$/version = "0.4.0"/' "$ART/pyproject-before.toml" > "$ART/pyproject-after.toml"
 grep -Fx 'version = "0.4.0"' "$ART/pyproject-after.toml"
 # A real local Git revision, never push its incompatible intermediate tree.
 VERSIONED=$(
   export GIT_INDEX_FILE="$ART/version.index"
   git read-tree "$BASE^{tree}"
   blob=$(git hash-object -w "$ART/pyproject-after.toml")
   git update-index --add --cacheinfo 100644 "$blob" pyproject.toml
   test "$(git diff --cached --name-only "$BASE")" = pyproject.toml
   t=$(git write-tree)
   printf '%s\n' 'Prepare v0.4.0 package metadata' | git commit-tree "$t" -p "$BASE"
 )
 printf '%s\n' "$VERSIONED" > "$ART/versioned-commit.txt"
 test "$(git rev-parse "$VERSIONED^")" = "$BASE"
 test "$(git diff --name-only "$BASE" "$VERSIONED")" = pyproject.toml
 git switch --detach "$VERSIONED"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 NEW_DIGEST=$("$PY" -c 'from mrpc_sim.storage.timing_log import simulation_code_digest; print(simulation_code_digest())')
 [[ "$NEW_DIGEST" =~ ^[0-9a-f]{64}$ ]]
 test "$NEW_DIGEST" != "bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
 printf '%s\n' "$NEW_DIGEST" > "$ART/versioned-digest.txt"
 printf 'Actual versioned producing revision: %s\nActual versioned digest: %s\n' "$VERSIONED" "$NEW_DIGEST"
 git show "$BASE:docs/manual/example-01.md" > "$ART/manual-before.md"
 git show "$BASE:docs/audit/tools/rpc150_shutdown.py" > "$ART/shutdown.py"
 set +e
 timeout --signal=TERM --kill-after=3s 160s "$PY" -u "$ART/shutdown.py" "$WT" "$ART" > "$ART/run.log" 2>&1
 RUN_RC=$?
 set -e
 printf '%s\n' "$RUN_RC" > "$ART/run-exit.txt"
 cat "$ART/run.log"
 if [ -f "$ART/simulation.log" ]; then tail -n 40 "$ART/simulation.log"; fi
 test "$RUN_RC" -eq 0
 test -f "$ART/shutdown_summary.json"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
) > "$ART/execution.log" 2>&1
RC=$?
# Restore the registered worktree only if it is still our clean detached
# versioned revision. Keep a dirty or unexpected state intact and block.
if [ -f "$ART/versioned-commit.txt" ]; then
 VERSIONED=$(cat "$ART/versioned-commit.txt")
 CURRENT=$(git -C "$WT" rev-parse HEAD)
 if [ "$CURRENT" = "$VERSIONED" ]; then
   if git -C "$WT" symbolic-ref -q HEAD || [ -n "$(git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored)" ]; then
     echo "Versioned worktree not safe to restore" >> "$ART/execution.log"
     RC=2
   elif ! git -C "$WT" switch --detach "$CANDIDATE" >> "$ART/execution.log" 2>&1; then
     RC=2
   fi
 elif [ "$CURRENT" != "$CANDIDATE" ]; then
   RC=2
 fi
fi
if [ "$RC" -eq 0 ] && [ ! -f "$ART/reference-approved" ]; then RC=2; fi
STATE=BLOCKED
if [ "$RC" -eq 0 ]; then STATE=EXECUTED; fi
git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored > "$ART/final-status.txt" 2>&1
printf 'state=%s; preflight_and_evidence_exit=%s; numerical_exit=%s; elapsed=%ss\n' "$STATE" "$RC" "$(cat "$ART/run-exit.txt" 2>/dev/null || echo not-run)" "$((SECONDS-START))" > "$ART/outcome.txt"
cat "$ART/outcome.txt"
tail -n 50 "$ART/execution.log"
(cd "$ART" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum) > "$ART/SHA256SUMS"
REPORT=docs/audit/reports/RPC-150-execution.md
HANDOVER_PATH=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc150.md"
{
 printf '# RPC-150 atomic v0.4.0 candidate and genuine reference preparation\n\nCandidate: `%s`. Artifacts: `%s`.\n\n' "$CANDIDATE" "$ART"
 cat "$ART/outcome.txt"
 printf '\nExecution and plan summary:\n\n```text\n'; cat "$ART/execution.log"; printf '```\n'
 if [ -f "$ART/metadata/execution_timing.csv" ]; then printf '\nTiming header and final records:\n\n```text\n'; head -n 1 "$ART/metadata/execution_timing.csv"; tail -n 12 "$ART/metadata/execution_timing.csv"; printf '```\n'; fi
 if [ -f "$ART/exception.json" ]; then printf '\nException capture:\n\n```json\n'; cat "$ART/exception.json"; printf '```\n'; fi
 printf '\nWorktree status:\n\n```text\n'; cat "$ART/final-status.txt"; printf '```\n'
 printf '\nEvidence hashes (primary diagnostics):\n\n```text\n'; grep -E ' (\./)?(network_identity.npz|resolved_config.json|final_pair.npz|checkpoint_controller.json|checkpoint_snapshots.npz|shutdown_summary.json|shutdown.py|run.log|run-exit.txt|timing.jsonl|trajectory_manifest.json|sample_[0-9]+_[a-z]+\.npz|operation_[0-9]+(_[a-z_]+)?\.npz|final-status.txt)$' "$ART/SHA256SUMS" || true; printf '```\n'
 printf '\nOne genuine final-version reference run; no source physics or test changes.\n'
} > "$ART/report.md"
HANDOFF_TIME=$(TZ=Europe/Bucharest date --iso-8601=seconds)
NEXT_SEQ=$((SEQ+1))
printf '# Current handover\nSequence: %s\nStatus: %s\nOwner: CHATGPT\nPacket: [RPC-150](../reports/RPC-150-execution-packet.md)\nBase: %s\nEvidence: [result](../reports/RPC-150-execution.md)\nSummary: Versioned candidate preparation; see actual reference and publication outcome.\nNext: Verify versioned candidate provenance and exact-head CI before promotion.\nHandoff: %s | CODEX -> CHATGPT\n' "$NEXT_SEQ" "$STATE" "$BASE" "$HANDOFF_TIME" > "$ART/handover.md"
printf '# RPC-150 interaction\n\nRecorded %s. User prompt: continue. Candidate %s. Control base %s.\n\n' "$HANDOFF_TIME" "$CANDIDATE" "$BASE" > "$ART/interaction.md"
cat "$ART/outcome.txt" >> "$ART/interaction.md"
(
 set -euo pipefail
 test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$BASE"
 test "$(wc -w < "$ART/handover.md")" -le 100
 test "$(wc -c < "$ART/handover.md")" -le 2000
 export GIT_INDEX_FILE="$ART/publication.index"
 git read-tree "$BASE^{tree}"
 for p in "$REPORT" "$RECORD"; do if git cat-file -e "$BASE:$p" 2>/dev/null; then exit 2; fi; done
 stage() { local blob; blob=$(git hash-object -w "$2"); git update-index --add --cacheinfo 100644 "$blob" "$1"; }
 stage "$REPORT" "$ART/report.md"
 stage "$HANDOVER_PATH" "$ART/handover.md"
 stage "$RECORD" "$ART/interaction.md"
 printf '%s\n' "$REPORT" "$HANDOVER_PATH" "$RECORD" > "$ART/expected-unsorted.txt"
 PARENT="$BASE"
 if [ "$RC" -eq 0 ] && [ -f "$ART/reference-approved" ]; then
   PARENT=$(cat "$ART/versioned-commit.txt")
   test "$(git rev-parse "$PARENT^")" = "$BASE"
   test "$(git diff --name-only "$BASE" "$PARENT")" = pyproject.toml
   stage pyproject.toml "$ART/pyproject-after.toml"
   printf '%s\n' pyproject.toml >> "$ART/expected-unsorted.txt"
   # Publish metadata and the genuinely compatible teaching reference together.
   for rel in region_manifest.json points/planar_rpc_2d__p0001/manifest.json points/planar_rpc_2d__p0001/diagnostics.npz points/planar_rpc_2d__p0001/final_state.npz points/planar_rpc_2d__p0001/history.npz points/planar_rpc_2d__p0001/snapshots.npz; do
     p="results/example_01_rpc_irradiation/reference/$rel"
     stage "$p" "$ART/reference/$rel"
     if [ "$(git rev-parse "$BASE:$p")" != "$(git hash-object "$ART/reference/$rel")" ]; then
       printf '%s\n' "$p" >> "$ART/expected-unsorted.txt"
     fi
   done
   p=docs/manual/example-01.md
   stage "$p" "$ART/manual-after.md"
   printf '%s\n' "$p" >> "$ART/expected-unsorted.txt"
   grep -Fx "results/example_01_rpc_irradiation/reference/points/planar_rpc_2d__p0001/manifest.json" "$ART/expected-unsorted.txt"
   grep -Fx "results/example_01_rpc_irradiation/reference/region_manifest.json" "$ART/expected-unsorted.txt"
 fi
 sort "$ART/expected-unsorted.txt" > "$ART/expected.txt"
 git diff --cached --name-only "$BASE" | sort > "$ART/actual.txt"
 cmp "$ART/expected.txt" "$ART/actual.txt"
 TREE=$(git write-tree)
 git show "$BASE:DOCUMENTATION/COLLABORATION/check_handoff.py" > "$ART/check_handoff.py"
 git show "$BASE:$HANDOVER_PATH" > "$ART/previous_handover.md"
 python3 -B "$ART/check_handoff.py" --file "$ART/handover.md" --handover-path "$HANDOVER_PATH" --repo-root "$ROOT" --tree "$TREE" --previous "$ART/previous_handover.md" --expected-base "$BASE"
 NEW_HEAD=$(printf '%s\n' 'RPC-150: publish compatible versioned candidate and execution evidence' | git commit-tree "$TREE" -p "$PARENT")
 test "$(git rev-parse "$NEW_HEAD^")" = "$PARENT"
 test "$(git diff --name-only "$BASE" "$NEW_HEAD" | sort)" = "$(cat "$ART/expected.txt")"
 if [ "$PARENT" != "$BASE" ]; then
   git diff --quiet "$PARENT" "$NEW_HEAD" -- pyproject.toml software/src configs software/orchestration software/tests
 fi
 test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$BASE"
 timeout 20s git push origin "$NEW_HEAD:refs/heads/develop"
 test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$NEW_HEAD"
 echo "REMOTE HANDOVER VERIFIED $NEW_HEAD"
 printf 'Next actor: ChatGPT | RPC Electroquasistatic Simulation | Handoff #%s | RPC-150 %s | Remote handoff verified: %s\n' "$NEXT_SEQ" "$STATE" "${NEW_HEAD:0:12}"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
echo "Artifacts: $ART"
cat "$ART/publication.log"
if [ "$PUB_RC" -ne 0 ]; then
 printf 'Next actor: Verify remote | RPC Electroquasistatic Simulation | RPC-150 | Handoff NOT published\n'
fi
date -u '+%Y-%m-%d %H:%M:%S UTC'
exit "$PUB_RC"
