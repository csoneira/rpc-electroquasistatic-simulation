#!/usr/bin/env bash
# RPC-111: real GUI reproduction, strict reference refresh, independent handover.
set -uo pipefail
CANDIDATE="da53631d4e164f04a14e241b6cc6446453663c36"
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/main) || exit 2
HANDOVER_TEXT=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER_TEXT" | grep -q '^# RPC-111 ' || exit 2
printf '%s\n' "$HANDOVER_TEXT" | grep -Fq 'Status: READY; owner LOCAL CODEX' || exit 2
STAMP=$(date -u +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc111-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" && mkdir "$ART" || exit 2
START=$SECONDS
RUN_ID="rpc111_gui_$STAMP"
GROUP="$WT/results/example_01_rpc_irradiation"
RUN="$GROUP/$RUN_ID"
date -u > "$ART/start.txt"
(
 set -euo pipefail
 # Check worktree and exact old remote ref before the authorized native rename.
 git worktree list --porcelain | grep -Fx "worktree $WT"
 cd "$WT"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 if git symbolic-ref -q HEAD; then exit 2; fi
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 15s git fetch origin refs/heads/development:refs/remotes/origin/development
 test "$(git rev-parse origin/development)" = "$CANDIDATE"
 git merge-base --is-ancestor HEAD "$CANDIDATE"
 test -z "$(timeout 15s git ls-remote origin refs/heads/develop refs/tags/v0.3.0)"
 test "$(timeout 10s gh api user --jq .login)" = csoneira
 test "$(timeout 10s gh api repos/csoneira/rpc-electroquasistatic-simulation/branches/development --jq .commit.sha)" = "$CANDIDATE"
 test "$(timeout 10s gh api repos/csoneira/rpc-electroquasistatic-simulation/pulls/43 --jq .state)" = closed
 timeout 20s gh api --method POST repos/csoneira/rpc-electroquasistatic-simulation/branches/development/rename -f new_name=develop > "$ART/rename.json"
 timeout 15s git ls-remote origin refs/heads/develop refs/heads/development > "$ART/rename-refs.txt"
 test "$(cat "$ART/rename-refs.txt")" = "$(printf '%s\trefs/heads/develop' "$CANDIDATE")"
 echo "REMOTE BRANCH RENAME VERIFIED"
 timeout 15s git fetch origin refs/heads/develop:refs/remotes/origin/develop
 test "$(git rev-parse origin/develop)" = "$CANDIDATE"
 git switch --detach "$CANDIDATE"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 test ! -e "$RUN" && test ! -e "$GROUP/metadata"
 export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$WT/software/src"
 PY=""
 for P in "${RPC_PYTHON:-}" /usr/bin/python3 "$(command -v python3 || true)" "$(command -v python || true)" "$ROOT/.venv/bin/python"; do
   test -n "$P" && test -x "$P" || continue
   if timeout 5s "$P" -c 'import sys,pathlib,numpy,scipy,tkinter,pytest,mrpc_sim; from mrpc_sim.storage.timing_log import simulation_code_digest; assert pathlib.Path(mrpc_sim.__file__).resolve().is_relative_to(pathlib.Path.cwd()/"software/src"); print(sys.executable,sys.version,numpy.__version__,scipy.__version__,simulation_code_digest())'; then PY="$P"; break; fi
 done
 test -n "$PY" || { echo "No validated interpreter"; exit 2; }
 grep -Fx 'version = "0.3.0"' pyproject.toml
 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 timeout 30s "$PY" -m pytest -q -p no:cacheprovider software/tests/test_example_gui_contract.py
 git show "$BASE:docs/audit/tools/reproduce_example_gui.py" > "$ART/reproduce_example_gui.py"
 touch "$ART/run-authorized"
 timeout --signal=TERM --kill-after=3s 115s "$PY" -u "$ART/reproduce_example_gui.py" "$WT" "$RUN_ID" "$ART" "$CANDIDATE"
 # Require identical primitive NPZ payloads so the verified 514-point SVG remains exact.
 "$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["exact_numerical_reproduction"]; a,b=d["reference_hashes"],d["reproduction_hashes"]; assert all(a[k]==b[k] for k in a if k.endswith(".npz"))' "$ART/comparison.json"
) > "$ART/execution.log" 2>&1
RC=$?
# Archive only new unique output and new metadata directory from an initially clean worktree.
ARCHIVE_RC=0
(
 set -euo pipefail
 if [ -f "$ART/run-authorized" ]; then
   for path in "$RUN" "$GROUP/metadata"; do
     [ -e "$path" ] || continue
     test -d "$path" && test ! -L "$path"
     test -z "$(git -C "$WT" ls-files -- "$path")"
     test -z "$(find "$path" ! -type d ! -type f -print -quit)"
     test ! -e "$ART/$(basename "$path")"
     (cd "$path" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) > "$ART/$(basename "$path").sha256"
     mv -- "$path" "$ART/"
     (cd "$ART/$(basename "$path")" && sha256sum -c "$ART/$(basename "$path").sha256")
   done
 fi
) > "$ART/archive.log" 2>&1 || ARCHIVE_RC=$?
git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored > "$ART/final-status.txt" 2>&1
STATUS_RC=$?
STATE=PARTIAL/BLOCKED
NEW="$CANDIDATE"
REF_RC=0
# Only a fully verified, exactly reproduced run can replace the curated reference.
# Keep the old reference in Git history and all original bytes untouched locally.
if [ "$RC" -eq 0 ] && [ "$ARCHIVE_RC" -eq 0 ] && [ "$STATUS_RC" -eq 0 ] && [ ! -s "$ART/final-status.txt" ] && [ -f "$ART/comparison.json" ]; then
 (
  set -euo pipefail
  test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
  test "$(git ls-remote origin refs/heads/develop | cut -f1)" = "$CANDIDATE"
  export GIT_INDEX_FILE="$ART/reference.index"
  git read-tree "$CANDIDATE^{tree}"
  REF="results/example_01_rpc_irradiation/reference"
  POINT="points/planar_rpc_2d__p0001"
  FILES=(region_manifest.json "$POINT/manifest.json" "$POINT/diagnostics.npz" "$POINT/final_state.npz" "$POINT/history.npz" "$POINT/snapshots.npz")
  for file in "${FILES[@]}"; do
    test -f "$ART/$RUN_ID/$file"
    blob=$(git hash-object -w "$ART/$RUN_ID/$file")
    git update-index --add --cacheinfo 100644 "$blob" "$REF/$file"
    printf '%s\n' "$REF/$file"
  done | sort > "$ART/reference-allowed.txt"
  git diff --cached --name-only "$CANDIDATE" | sort > "$ART/reference-changed.txt"
  test -s "$ART/reference-changed.txt"
  test -z "$(comm -23 "$ART/reference-changed.txt" "$ART/reference-allowed.txt")"
  TREE=$(git write-tree)
  COMMIT=$(printf '%s\n' "RPC-111: regenerate reference from verified GUI reproduction" | git commit-tree "$TREE" -p "$CANDIDATE")
  printf '%s\n' "$COMMIT" > "$ART/reference-commit.txt"
  test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
  test "$(git ls-remote origin refs/heads/develop | cut -f1)" = "$CANDIDATE"
  timeout 30s git push origin "$COMMIT:refs/heads/develop"
  test "$(git ls-remote origin refs/heads/develop | cut -f1)" = "$COMMIT"
  printf '%s\n' "$COMMIT" > "$ART/reference-published.txt"
 ) > "$ART/reference-publication.log" 2>&1 || REF_RC=$?
 if [ "$REF_RC" -eq 0 ] && [ -s "$ART/reference-published.txt" ]; then
   NEW=$(cat "$ART/reference-published.txt")
   STATE=GUI_REPRODUCED_REFERENCE_REFRESHED
 fi
fi
date -u > "$ART/end.txt"
ELAPSED=$((SECONDS-START))
printf 'state=%s; execution=%s; archive=%s; worktree_status=%s; reference_publication=%s; elapsed=%ss; candidate=%s\n' "$STATE" "$RC" "$ARCHIVE_RC" "$STATUS_RC" "$REF_RC" "$ELAPSED" "$NEW" > "$ART/outcome.txt"
cat "$ART/outcome.txt"
tail -n 40 "$ART/execution.log"
sha256sum "$ART"/execution.log "$ART"/archive.log "$ART"/outcome.txt "$ART"/final-status.txt > "$ART/SHA256SUMS"
REPORT=docs/audit/reports/RPC-111-execution.md
HANDOVER=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc111.md"
{
 printf '# RPC-111 execution\n\nSource candidate: `%s`. Current candidate: `%s`. Artifacts: `%s`.\n\n' "$CANDIDATE" "$NEW" "$ART"
 cat "$ART/outcome.txt"
 printf '\nExecution log:\n\n```text\n'
 tail -n 70 "$ART/execution.log"
 printf '```\n\n'
 if [ -f "$ART/comparison.json" ]; then printf 'Comparison:\n\n```json\n'; cat "$ART/comparison.json"; printf '\n```\n'; fi
 if [ -f "$ART/rename-refs.txt" ]; then printf '\nBranch rename refs:\n\n```text\n'; cat "$ART/rename-refs.txt"; printf '```\n'; fi
 printf '\nFinal status:\n\n```text\n'; cat "$ART/final-status.txt"; printf '```\n'
 if [ -f "$ART/reference-publication.log" ]; then printf '\nReference publication:\n\n```text\n'; cat "$ART/reference-publication.log"; printf '```\n'; fi
 printf '\nHashes:\n\n```text\n'; cat "$ART/SHA256SUMS"; printf '```\n'
 printf '\nCI on any refreshed reference remains for ChatGPT to verify before develop-to-test promotion. No merge or tag in this packet.\n'
} > "$ART/report.md"
{
 printf '# RPC-111 | 2026-12-14\n\nStatus: **%s**; owner **ChatGPT**. Development candidate `%s`, target v0.3.0; verify actual branch rename result before any further action. [Execution report](../reports/RPC-111-execution.md).\n' "$STATE" "$NEW"
 printf 'Execution exit %s, archive %s, elapsed %s s. Review exact evidence and CI before acceptance.\n' "$RC" "$ARCHIVE_RC" "$ELAPSED"
} > "$ART/handover.md"
{
 printf '# RPC-111 interaction\n\nUTC record time: %s. Agent Codex. User prompt: continue.\n\n' "$STAMP"
 cat "$ART/outcome.txt"
 printf '\nActual evidence in report; retained artifacts: `%s`. No source repair, merge or release.\n' "$ART"
} > "$ART/interaction.md"
(
 set -euo pipefail
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 export GIT_INDEX_FILE="$ART/publication.index"
 git read-tree "$BASE^{tree}"
 for path in "$REPORT" "$RECORD"; do
   if git cat-file -e "$BASE:$path" 2>/dev/null; then exit 2; fi
 done
 stage_file() { local blob; blob=$(git hash-object -w "$2"); git update-index --add --cacheinfo 100644 "$blob" "$1"; }
 stage_file "$REPORT" "$ART/report.md"
 stage_file "$HANDOVER" "$ART/handover.md"
 stage_file "$RECORD" "$ART/interaction.md"
 printf '%s\n' "$REPORT" "$HANDOVER" "$RECORD" | sort > "$ART/expected.txt"
 git diff --cached --name-only "$BASE" | sort > "$ART/actual.txt"
 cmp "$ART/expected.txt" "$ART/actual.txt"
 TREE=$(git write-tree)
 COMMIT=$(printf '%s\n' "RPC-111: publish GUI reproduction outcome" | git commit-tree "$TREE" -p "$BASE")
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 30s git push origin "$COMMIT:refs/heads/main"
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$COMMIT"
 echo "REMOTE HANDOVER VERIFIED $COMMIT"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
echo "Artifacts: $ART"
exit "$PUB_RC"
