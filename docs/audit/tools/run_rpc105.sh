#!/usr/bin/env bash
# RPC-105: one diagnostic + unconditional remote handover attempt.
# Run from the repository after fetching origin/main. No checkout of local main.
set -uo pipefail
CANDIDATE="26debb9e941d36afdb80dad19e389cf76db7334b"
DIGEST="8d704b03099d43440236562e47afc88e18ac9ea002abaa21f26f20acb31549fa"
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/main) || exit 2
HANDOVER_TEXT=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER_TEXT" | grep -q '^# RPC-105 ' || { echo "Wrong checkpoint; stop"; exit 2; }
printf '%s\n' "$HANDOVER_TEXT" | grep -Fq 'Status: READY; owner LOCAL CODEX' || { echo "Wrong ownership; stop"; exit 2; }
STAMP=$(date -u +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc105-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" || exit 2
mkdir "$ART" || exit 2
START=$SECONDS
date -u > "$ART/start.txt"

# The parent deliberately does NOT use errexit until this subshell has ended.
# A failing preflight, interpreter or GUI never skips publication.
(
    set -euo pipefail
    timeout 15s git fetch origin refs/heads/development/user-examples:refs/remotes/origin/development/user-examples
    test "$(git rev-parse origin/development/user-examples)" = "$CANDIDATE"
    git worktree list --porcelain | grep -Fx "worktree $WT"
    cd "$WT"
    test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
    test "$(git rev-parse HEAD)" = "$CANDIDATE"
    if git symbolic-ref -q HEAD; then echo "Worktree is not detached"; exit 2; fi
    export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$WT/software/src"
    # Small, bounded list; no installation or arbitrary filesystem search.
    # An explicit RPC_PYTHON may identify the previously used interpreter.
    PY=""
    for P in "${RPC_PYTHON:-}" "$(command -v python3 || true)" "$(command -v python || true)" "$ROOT/.venv/bin/python" "$ROOT/venv/bin/python"; do
        test -n "$P" && test -x "$P" || continue
        echo "Checking interpreter $P"
        if timeout 5s "$P" -c 'import sys, pathlib, numpy, scipy, tkinter, mrpc_sim; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable,sys.version,numpy.__version__,scipy.__version__,mrpc_sim.__file__); assert pathlib.Path(mrpc_sim.__file__).resolve().is_relative_to(pathlib.Path.cwd()/"software/src"); assert simulation_code_digest()==sys.argv[1]' "$DIGEST"; then
            PY="$P"
            break
        fi
    done
    test -n "$PY" || { echo "BLOCKED: no validated Python interpreter"; exit 2; }
    printf '%s\n' "$PY" > "$ART/interpreter.txt"
    git show "$BASE:docs/audit/tools/diagnose_example_preview_idle.py" > "$ART/diagnose_example_preview.py"
    timeout --signal=TERM --kill-after=3s 25s "$PY" -u "$ART/diagnose_example_preview.py" "$WT"
) > "$ART/execution.log" 2>&1
RC=$?
# Capture status even after an unsuccessful diagnostic. Do not touch residues.
git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored > "$ART/final-status.txt" 2>&1
STATUS_RC=$?
date -u > "$ART/end.txt"
ELAPSED=$((SECONDS-START))
STATE=PARTIAL/BLOCKED
if [ "$RC" -eq 0 ] && [ "$STATUS_RC" -eq 0 ] && [ ! -s "$ART/final-status.txt" ]; then STATE=PREVIEW_COMPLETED; fi
printf 'Diagnostic exit=%s; status exit=%s; elapsed=%ss; state=%s\n' "$RC" "$STATUS_RC" "$ELAPSED" "$STATE" > "$ART/outcome.txt"
sha256sum "$ART"/execution.log "$ART"/final-status.txt "$ART"/outcome.txt "$ART"/start.txt "$ART"/end.txt > "$ART/SHA256SUMS"
cat "$ART/outcome.txt"
tail -n 60 "$ART/execution.log"

# Generate evidence, including failures, without a Python dependency.
REPORT=docs/audit/reports/RPC-105-execution.md
HANDOVER=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc105.md"
{
    printf '# RPC-105 execution\n\nCandidate: `%s`. Status: **%s**.\n\n' "$CANDIDATE" "$STATE"
    cat "$ART/outcome.txt"
    printf '\nArtifacts: `%s`.\n\nExecution log (last 60 lines):\n\n```text\n' "$ART"
    tail -n 60 "$ART/execution.log"
    printf '```\n\nFinal status:\n\n```text\n'
    cat "$ART/final-status.txt"
    printf '```\n\nHashes:\n\n```text\n'
    cat "$ART/SHA256SUMS"
    printf '```\n\nNo simulation, analysis, source repair or merge authorized. Return ownership to ChatGPT.\n'
} > "$ART/report.md"
{
    printf '# RPC-105 | 2026-12-14\n\nStatus: **%s**; owner **ChatGPT**. Candidate `%s`, PR #40. [Execution report](../reports/RPC-105-execution.md).\n' "$STATE" "$CANDIDATE"
    printf 'Diagnostic exit %s, elapsed %s s; final worktree status exit %s. No simulation or numerical reproduction. Review report before next task.\n' "$RC" "$ELAPSED" "$STATUS_RC"
} > "$ART/handover.md"
{
    printf '# RPC-105 interaction\n\nUTC record time: %s. Agent: Codex.\n\n' "$STAMP"
    printf 'Prompt: continue. Executed authorized one-shot diagnostic on candidate `%s`.\n\n' "$CANDIDATE"
    cat "$ART/outcome.txt"
    printf '\nEvidence: `%s`. Report and handover prepared; no source or production edits.\n' "$ART"
} > "$ART/interaction.md"

# Publication is independent of working-tree branch and of Python.
# Use a private temporary index and real origin/main parent. Nonforce push.
# On any failure, retain files and the exact error; never retry automatically.
(
    set -euo pipefail
    test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
    export GIT_INDEX_FILE="$ART/publication.index"
    git read-tree "$BASE^{tree}"
    stage_file() {
        local path="$1" file="$2" blob
        blob=$(git hash-object -w "$file")
        git update-index --add --cacheinfo 100644 "$blob" "$path"
    }
    # Never overwrite existing historical reports or interaction records.
    for path in "$REPORT" "$RECORD"; do
        if git cat-file -e "$BASE:$path" 2>/dev/null; then echo "Existing archive path: $path"; exit 2; fi
    done
    stage_file "$REPORT" "$ART/report.md"
    stage_file "$HANDOVER" "$ART/handover.md"
    stage_file "$RECORD" "$ART/interaction.md"
    printf '%s\n' "$REPORT" "$HANDOVER" "$RECORD" > "$ART/expected-paths.txt"
    OLD="$HOME/rpc-eqs-audit-artifacts/rpc104-20261214T120722Z/2026-12-14_12-07-22_codex_continue.md"
    OLD_PATH="docs/interactions/2026-12-14_12-07-22_codex_continue.md"
    if [ -f "$OLD" ] && ! git cat-file -e "$BASE:$OLD_PATH" 2>/dev/null; then
        if printf '%s  %s\n' 'e72dc4b3e3c0dfad1836eae599de461cf224a5677f3b696ef22bd8c06285487d' "$OLD" | sha256sum -c -; then
            stage_file "$OLD_PATH" "$OLD"
            printf '%s\n' "$OLD_PATH" >> "$ART/expected-paths.txt"
        else
            echo "Prior record hash mismatch; retained locally, not published"
        fi
    fi
    sort "$ART/expected-paths.txt" > "$ART/expected-sorted.txt"
    git diff --cached --name-only "$BASE" | sort > "$ART/actual-paths.txt"
    cmp "$ART/expected-sorted.txt" "$ART/actual-paths.txt"
    TREE=$(git write-tree)
    COMMIT=$(printf '%s\n' "RPC-105: publish preview diagnostic outcome and handover" | git commit-tree "$TREE" -p "$BASE")
    printf '%s\n' "$COMMIT" > "$ART/publication-commit.txt"
    test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
    git push origin "$COMMIT:refs/heads/main"
    test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$COMMIT"
    echo "REMOTE HANDOVER VERIFIED $COMMIT"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
if [ "$PUB_RC" -ne 0 ]; then
    echo "PUBLICATION BLOCKED (exit $PUB_RC). Prepared report, handover and record preserved in $ART"
    exit "$PUB_RC"
fi
echo "Artifacts: $ART"
exit 0
