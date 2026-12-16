#!/usr/bin/env bash
# RPC-132: focused regressions and single corrected rounded-companion event.
set -uo pipefail
CANDIDATE=b793cf902ee1912b6d97802aad8a3cd83a859eca
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/develop) || exit 2
HANDOVER=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER" | grep -Fx 'Status: READY' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fx 'Owner: CODEX' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fx 'Packet: [RPC-132](../reports/RPC-132-execution-packet.md)' || exit 2
SEQ=$(printf '%s\n' "$HANDOVER" | sed -n 's/^Sequence: //p')
[[ "$SEQ" =~ ^[1-9][0-9]*$ ]] || exit 2
test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$BASE" || exit 2
git merge-base --is-ancestor "$CANDIDATE" "$BASE" || exit 2
if git cat-file -e "$BASE:docs/audit/reports/RPC-132-execution.md" 2>/dev/null; then exit 2; fi
STAMP=$(TZ=Europe/Bucharest date +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc132-$STAMP"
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
 # Source revision is pinned and clean. Record the NEW digest, not the
 # previous candidate's digest; require identical digest in the driver.
 export RPC_EXPECTED_DIGEST
 RPC_EXPECTED_DIGEST=$("$PY" -c 'from mrpc_sim.storage.timing_log import simulation_code_digest; print(simulation_code_digest())')
 [[ "$RPC_EXPECTED_DIGEST" =~ ^[0-9a-f]{64}$ ]]
 printf 'RPC128_SOURCE_DIGEST %s\n' "$RPC_EXPECTED_DIGEST"
 export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
 set +e
 timeout --signal=TERM --kill-after=3s 90s "$PY" -m pytest -q -p no:cacheprovider software/tests/test_split_capacitive_jump.py software/tests/test_split_eqs.py software/tests/test_split_boundary_flux.py software/tests/test_split_adaptive_field_excursions.py software/tests/test_split_stability_history.py > "$ART/focused-tests.log" 2>&1
 TEST_RC=$?
 set -e
 printf '%s\n' "$TEST_RC" > "$ART/test-exit.txt"
 cat "$ART/focused-tests.log"
 test "$TEST_RC" -eq 0
 git show "$BASE:docs/audit/tools/rpc132_shutdown.py" > "$ART/shutdown.py"
 set +e
 timeout --signal=TERM --kill-after=3s 90s "$PY" -u "$ART/shutdown.py" "$WT" "$ART" > "$ART/run.log" 2>&1
 RUN_RC=$?
 set -e
 printf '%s\n' "$RUN_RC" > "$ART/run-exit.txt"
 cat "$ART/run.log"
 test "$RUN_RC" -eq 0
 test -f "$ART/shutdown_summary.json"
 "$PY" -c 'import json,sys; assert json.load(open(sys.argv[1]))["accepted"] is True' "$ART/shutdown_summary.json"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
) > "$ART/execution.log" 2>&1
RC=$?
STATE=BLOCKED
if [ "$RC" -eq 0 ]; then STATE=EXECUTED; fi
git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored > "$ART/final-status.txt" 2>&1
printf 'state=%s; preflight_and_evidence_exit=%s; numerical_exit=%s; elapsed=%ss\n' "$STATE" "$RC" "$(cat "$ART/run-exit.txt" 2>/dev/null || echo not-run)" "$((SECONDS-START))" > "$ART/outcome.txt"
cat "$ART/outcome.txt"
tail -n 50 "$ART/execution.log"
(cd "$ART" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum) > "$ART/SHA256SUMS"
REPORT=docs/audit/reports/RPC-132-execution.md
HANDOVER_PATH=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc132.md"
{
 printf '# RPC-132 corrected rounded companion validation\n\nCandidate: `%s`. Artifacts: `%s`.\n\n' "$CANDIDATE" "$ART"
 cat "$ART/outcome.txt"
 printf '\nExecution and plan summary:\n\n```text\n'; cat "$ART/execution.log"; printf '```\n'
 if [ -f "$ART/metadata/execution_timing.csv" ]; then printf '\nTiming header and final records:\n\n```text\n'; head -n 1 "$ART/metadata/execution_timing.csv"; tail -n 12 "$ART/metadata/execution_timing.csv"; printf '```\n'; fi
 if [ -f "$ART/exception.json" ]; then printf '\nException capture:\n\n```json\n'; cat "$ART/exception.json"; printf '```\n'; fi
 printf '\nWorktree status:\n\n```text\n'; cat "$ART/final-status.txt"; printf '```\n'
 printf '\nEvidence hashes (primary diagnostics):\n\n```text\n'; grep -E ' (\./)?(shutdown_summary.json|shutdown.py|run.log|run-exit.txt|focused-tests.log|test-exit.txt|[a-z_]+\.npz|final-status.txt)$' "$ART/SHA256SUMS" || true; printf '```\n'
 printf '\nDiagnostic only; no native split cycle or independent spatial verification implied.\n'
} > "$ART/report.md"
HANDOFF_TIME=$(TZ=Europe/Bucharest date --iso-8601=seconds)
NEXT_SEQ=$((SEQ+1))
printf '# Current handover\nSequence: %s\nStatus: %s\nOwner: CHATGPT\nPacket: [RPC-132](../reports/RPC-132-execution-packet.md)\nBase: %s\nEvidence: [result](../reports/RPC-132-execution.md)\nSummary: Adjacent rounded companion regression and retained-event validation.\nNext: Review nearest-residual and strict recovered charge evidence.\nHandoff: %s | CODEX -> CHATGPT\n' "$NEXT_SEQ" "$STATE" "$BASE" "$HANDOFF_TIME" > "$ART/handover.md"
printf '# RPC-132 interaction\n\nRecorded %s. User prompt: continue. Candidate %s. Control base %s.\n\n' "$HANDOFF_TIME" "$CANDIDATE" "$BASE" > "$ART/interaction.md"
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
 printf '%s\n' "$REPORT" "$HANDOVER_PATH" "$RECORD" | sort > "$ART/expected.txt"
 git diff --cached --name-only "$BASE" | sort > "$ART/actual.txt"
 cmp "$ART/expected.txt" "$ART/actual.txt"
 TREE=$(git write-tree)
 git show "$BASE:DOCUMENTATION/COLLABORATION/check_handoff.py" > "$ART/check_handoff.py"
 git show "$BASE:$HANDOVER_PATH" > "$ART/previous_handover.md"
 python3 -B "$ART/check_handoff.py" --file "$ART/handover.md" --handover-path "$HANDOVER_PATH" --repo-root "$ROOT" --tree "$TREE" --previous "$ART/previous_handover.md" --expected-base "$BASE"
 NEW_HEAD=$(printf '%s\n' 'RPC-132: publish corrected rounded companion event evidence' | git commit-tree "$TREE" -p "$BASE")
 test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$BASE"
 timeout 20s git push origin "$NEW_HEAD:refs/heads/develop"
 test "$(timeout 15s git ls-remote origin refs/heads/develop | cut -f1)" = "$NEW_HEAD"
 echo "REMOTE HANDOVER VERIFIED $NEW_HEAD"
 printf 'Next actor: ChatGPT | RPC Electroquasistatic Simulation | Handoff #%s | RPC-132 %s | Remote handoff verified: %s\n' "$NEXT_SEQ" "$STATE" "${NEW_HEAD:0:12}"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
echo "Artifacts: $ART"
cat "$ART/publication.log"
if [ "$PUB_RC" -ne 0 ]; then
 printf 'Next actor: Verify remote | RPC Electroquasistatic Simulation | RPC-132 | Handoff NOT published\n'
fi
date -u '+%Y-%m-%d %H:%M:%S UTC'
exit "$PUB_RC"
