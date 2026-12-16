#!/usr/bin/env bash
# RPC-118: replay retained irradiation states; diagnostic only.
set -uo pipefail
CANDIDATE=36a3ae2390052622dde5e9d7c6b9c13227524812
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/main) || exit 2
HANDOVER=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER" | grep -q '^# RPC-118 ' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fq 'Status: READY; owner LOCAL CODEX' || exit 2
STAMP=$(date -u +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc118-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" && mkdir "$ART" || exit 2
START=$SECONDS
(
 set -euo pipefail
 git worktree list --porcelain | grep -Fx "worktree $WT"
 cd "$WT"
 if git symbolic-ref -q HEAD; then exit 2; fi
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 15s git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop
 test "$(git rev-parse origin/develop)" = "$CANDIDATE"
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
 git show "$BASE:docs/audit/tools/rpc118_replay.py" > "$ART/replay.py"
 set +e
 timeout --signal=TERM --kill-after=3s 90s "$PY" -u "$ART/replay.py" "$WT" "$ART" > "$ART/run.log" 2>&1
 RUN_RC=$?
 set -e
 printf '%s\n' "$RUN_RC" > "$ART/run-exit.txt"
 cat "$ART/run.log"
 test "$RUN_RC" -eq 0
 test -f "$ART/replay_summary.json"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
) > "$ART/execution.log" 2>&1
RC=$?
STATE=PARTIAL/BLOCKED
if [ "$RC" -eq 0 ]; then STATE=REPLAY_EVIDENCE_RECORDED; fi
git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored > "$ART/final-status.txt" 2>&1
printf 'state=%s; preflight_and_evidence_exit=%s; numerical_exit=%s; elapsed=%ss\n' "$STATE" "$RC" "$(cat "$ART/run-exit.txt" 2>/dev/null || echo not-run)" "$((SECONDS-START))" > "$ART/outcome.txt"
cat "$ART/outcome.txt"
tail -n 50 "$ART/execution.log"
(cd "$ART" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum) > "$ART/SHA256SUMS"
REPORT=docs/audit/reports/RPC-118-execution.md
HANDOVER_PATH=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc118.md"
{
 printf '# RPC-118 retained-state failure replay\n\nCandidate: `%s`. Artifacts: `%s`.\n\n' "$CANDIDATE" "$ART"
 cat "$ART/outcome.txt"
 printf '\nExecution and plan summary:\n\n```text\n'; cat "$ART/execution.log"; printf '```\n'
 if [ -f "$ART/metadata/execution_timing.csv" ]; then printf '\nTiming header and final records:\n\n```text\n'; head -n 1 "$ART/metadata/execution_timing.csv"; tail -n 12 "$ART/metadata/execution_timing.csv"; printf '```\n'; fi
 if [ -f "$ART/exception.json" ]; then printf '\nException capture:\n\n```json\n'; cat "$ART/exception.json"; printf '```\n'; fi
 printf '\nWorktree status:\n\n```text\n'; cat "$ART/final-status.txt"; printf '```\n'
 printf '\nEvidence hashes (primary diagnostics):\n\n```text\n'; grep -E ' (\./)?(replay.py|replay_summary.json|run.log|run-exit.txt|step.*\.npz|final-status.txt) "$ART/SHA256SUMS" || true; printf '```\n'
 printf '\nReplay is a diagnostic only, not a native trajectory or independent spatial verification.\n'
} > "$ART/report.md"
printf '# RPC-118 | %s\n\nStatus: **%s**; owner **ChatGPT**. Candidate `%s`. [Baseline diagnostic](../reports/RPC-118-execution.md). Review exact replay and edge-versus-assembled residual and correction diagnostics before selecting the next numerical correction. No physical changes, tolerance relaxation, retry, or further run.\n' "$(date -u +%F)" "$STATE" "$CANDIDATE" > "$ART/handover.md"
printf '# RPC-118 interaction\n\nUTC: %s. User prompt: continue.\n\n' "$STAMP" > "$ART/interaction.md"
cat "$ART/outcome.txt" >> "$ART/interaction.md"
(
 set -euo pipefail
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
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
 NEW_MAIN=$(printf '%s\n' 'RPC-118: publish finite-feed baseline diagnostic evidence' | git commit-tree "$(git write-tree)" -p "$BASE")
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 20s git push origin "$NEW_MAIN:refs/heads/main"
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$NEW_MAIN"
 echo "REMOTE HANDOVER VERIFIED $NEW_MAIN"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
echo "Artifacts: $ART"
exit "$PUB_RC"
 "$ART/SHA256SUMS" || true; printf '```\n'
 printf '\nReplay is a diagnostic only, not a native trajectory or independent spatial verification.\n'
} > "$ART/report.md"
printf '# RPC-118 | %s\n\nStatus: **%s**; owner **ChatGPT**. Candidate `%s`. [Baseline diagnostic](../reports/RPC-118-execution.md). Review exact replay and edge-versus-assembled residual and correction diagnostics before selecting the next numerical correction. No physical changes, tolerance relaxation, retry, or further run.\n' "$(date -u +%F)" "$STATE" "$CANDIDATE" > "$ART/handover.md"
printf '# RPC-118 interaction\n\nUTC: %s. User prompt: continue.\n\n' "$STAMP" > "$ART/interaction.md"
cat "$ART/outcome.txt" >> "$ART/interaction.md"
(
 set -euo pipefail
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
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
 NEW_MAIN=$(printf '%s\n' 'RPC-118: publish finite-feed baseline diagnostic evidence' | git commit-tree "$(git write-tree)" -p "$BASE")
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 20s git push origin "$NEW_MAIN:refs/heads/main"
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$NEW_MAIN"
 echo "REMOTE HANDOVER VERIFIED $NEW_MAIN"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
echo "Artifacts: $ART"
exit "$PUB_RC"
