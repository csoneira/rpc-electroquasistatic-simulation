#!/usr/bin/env bash
# RPC-108: delete only two verified merged branch pointers; preserve history.
set -uo pipefail
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/main) || exit 2
H=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$H" | grep -q '^# RPC-108 ' || exit 2
printf '%s\n' "$H" | grep -Fq 'Status: READY; owner LOCAL CODEX' || exit 2
STAMP=$(date -u +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc108-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" && mkdir "$ART" || exit 2
A=development/user-examples
B=refactor/root-tooling-layout
ASHA=9ff2284fe507107cf285c1de26344db8a68f419c
BSHA=b57093883d5341f3fe710a81367af75335c276a9
(
 set -euo pipefail
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 15s git fetch --no-prune origin "refs/heads/$A:refs/remotes/origin/$A" "refs/heads/$B:refs/remotes/origin/$B"
 test "$(git rev-parse "origin/$A")" = "$ASHA"
 test "$(git rev-parse "origin/$B")" = "$BSHA"
 git merge-base --is-ancestor "$ASHA" "$BASE"
 git merge-base --is-ancestor "$BSHA" "$BASE"
 # No branch deletion if a local worktree is actively using either name.
 git worktree list --porcelain > "$ART/worktrees.txt"
 for name in "$A" "$B"; do
   if grep -Fxq "branch refs/heads/$name" "$ART/worktrees.txt"; then
     echo "BLOCKED: checked-out local branch $name; preserve checkout"; exit 2
   fi
   if git show-ref --verify --quiet "refs/heads/$name"; then
     localsha=$(git rev-parse "refs/heads/$name")
     git merge-base --is-ancestor "$localsha" "$BASE" || { echo "BLOCKED: unmerged local branch $name"; exit 2; }
     printf '%s %s\n' "$name" "$localsha" >> "$ART/local-refs.txt"
   fi
 done
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 # Explicitly authorized deletion with exact compare-and-swap leases; no rewrite.
 timeout 30s git push --atomic --force-with-lease="refs/heads/$A:$ASHA" --force-with-lease="refs/heads/$B:$BSHA" origin ":refs/heads/$A" ":refs/heads/$B"
 test -z "$(git ls-remote origin "refs/heads/$A" "refs/heads/$B")"
 # Local deletion only for ancestor refs not checked out anywhere. Use exact old
 # value to avoid removing any independently advanced branch; no file changes.
 if [ -f "$ART/local-refs.txt" ]; then
   while read -r name old; do
     git worktree list --porcelain > "$ART/worktrees-final.txt"
     if grep -Fxq "branch refs/heads/$name" "$ART/worktrees-final.txt"; then exit 2; fi
     git update-ref -d "refs/heads/$name" "$old"
     echo "Deleted local branch $name"
   done < "$ART/local-refs.txt"
 fi
 # Remove only the two stale remote-tracking pointers, with exact old values.
 for name in "$A" "$B"; do
   if git show-ref --verify --quiet "refs/remotes/origin/$name"; then
     old=$(git rev-parse "refs/remotes/origin/$name")
     git merge-base --is-ancestor "$old" "$BASE"
     git update-ref -d "refs/remotes/origin/$name" "$old"
   fi
 done
 for name in "$A" "$B"; do
   if git show-ref --verify --quiet "refs/heads/$name" || git show-ref --verify --quiet "refs/remotes/origin/$name"; then exit 2; fi
 done
 git ls-remote --heads origin
 echo "Verified both named remote and local branch refs absent."
) > "$ART/execution.log" 2>&1
RC=$?
STATE=PARTIAL/BLOCKED
if [ "$RC" -eq 0 ]; then STATE=CLEANUP_COMPLETE; fi
cat "$ART/execution.log"
REPORT=docs/audit/reports/RPC-108-execution.md
HANDOVER=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc108.md"
{
 printf '# RPC-108 branch cleanup\n\nStatus: %s; exit %s. Base: `%s`. Artifacts: `%s`.\n\n```text\n' "$STATE" "$RC" "$BASE" "$ART"
 cat "$ART/execution.log"
 printf '```\n\nNo source, result, tag or checkout changes authorized.\n'
} > "$ART/report.md"
{
 printf '# RPC-108 | 2026-12-14\n\nStatus: **%s**; owner **ChatGPT**. [Cleanup report](../reports/RPC-108-execution.md). Exit %s. Verify remote branch inventory and close. Example 01 merged; no scientific work or release authorized.\n' "$STATE" "$RC"
} > "$ART/handover.md"
{
 printf '# RPC-108 interaction\n\nUTC: %s. Codex. User prompt: continue.\n\nStatus: %s; exit %s. Executed authorized two-branch deletion packet; actual evidence in report. Artifacts: `%s`.\n' "$STAMP" "$STATE" "$RC" "$ART"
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
 COMMIT=$(printf '%s\n' "RPC-108: publish branch cleanup outcome" | git commit-tree "$TREE" -p "$BASE")
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 30s git push origin "$COMMIT:refs/heads/main"
 test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$COMMIT"
 echo "REMOTE HANDOVER VERIFIED $COMMIT"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
echo "Artifacts: $ART"
exit "$PUB_RC"
