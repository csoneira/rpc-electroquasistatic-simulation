#!/usr/bin/env bash
# RPC-114: verify public asset, create immutable release tag, reconcile branches.
set -uo pipefail
TARGET=85a2669ce63b2cec3d049bc326dda15b017ae2d7
OLD_TEST=59bfb66f8262d95c40fbce757d4e6f3bd71dfcdf
OLD_DEV=f131417b84f01977c8c1c159efd16f27c51ca604
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/main) || exit 2
HANDOVER=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER" | grep -q '^# RPC-114 ' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fq 'Status: READY; owner LOCAL CODEX' || exit 2
STAMP=$(date -u +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc114-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" && mkdir "$ART" || exit 2
START=$SECONDS
# No checkout or worktree mutation: use fetched objects and explicit refs only.
remote_ref() { timeout 15s git ls-remote --refs origin "$1" | cut -f1; }
(
 set -euo pipefail
 test "$(remote_ref refs/heads/main)" = "$BASE"
 test "$(remote_ref refs/heads/test)" = "$OLD_TEST"
 test "$(remote_ref refs/heads/develop)" = "$OLD_DEV"
 test -z "$(remote_ref refs/heads/development)"
 timeout 15s git ls-remote --refs origin 'refs/tags/*' | sort > "$ART/tags-before.txt"
 test -z "$(grep -F $'\trefs/tags/v0.3.0' "$ART/tags-before.txt" || true)"
 grep -Fx $'d13509b0d60662914a658c68c3358841d96e6a88\trefs/tags/v0.2.0' "$ART/tags-before.txt"
 grep -Fx $'242c9cd68a06842a9d1209419263b088129cda2e\trefs/tags/v0.1.0-preproduction' "$ART/tags-before.txt"
 timeout 20s git fetch --no-tags origin refs/heads/test:refs/remotes/origin/test refs/heads/develop:refs/remotes/origin/develop
 test "$(git rev-parse origin/test)" = "$OLD_TEST"
 test "$(git rev-parse origin/develop)" = "$OLD_DEV"
 git merge-base --is-ancestor "$TARGET" "$BASE"
 git merge-base --is-ancestor "$OLD_TEST" "$BASE"
 git diff --name-only "$TARGET" "$BASE" > "$ART/admin-diff.txt"
 test -z "$(grep -Ev '^docs/(audit|interactions)/' "$ART/admin-diff.txt" || true)"
 test "$(git rev-parse "$OLD_DEV^{tree}")" = "$(git rev-parse "$OLD_TEST^{tree}")"
 git show "$TARGET:pyproject.toml" | grep -Fx 'version = "0.3.0"'
 # Verify exact CI gates and deployment recorded by ChatGPT, without rerunning.
 test "$(timeout 10s gh api user --jq .login)" = csoneira
 for id in 49406205779 49406209638 49406205825; do
   test "$(timeout 10s gh api repos/csoneira/rpc-electroquasistatic-simulation/actions/runs/$id --jq '[.head_sha,.status,.conclusion]|join(" ")')" = "$TARGET completed success"
 done
 timeout 10s gh api repos/csoneira/rpc-electroquasistatic-simulation/actions/runs/49406205825/jobs --jq '.jobs[]|[.name,.conclusion]|join(" ")' > "$ART/pages-jobs.txt"
 grep -Fx 'deploy success' "$ART/pages-jobs.txt"
 # The exact deployed file must match the verified Git blob.
 timeout 20s curl --fail --silent --show-error --location --max-time 18 -H 'Cache-Control: no-cache' 'https://csoneira.github.io/rpc-electroquasistatic-simulation/figures/example-01-gas-voltage.svg' -o "$ART/public.svg"
 git show "$TARGET:docs/manual/figures/example-01-gas-voltage.svg" > "$ART/expected.svg"
 cmp "$ART/public.svg" "$ART/expected.svg"
 python3 - "$ART/public.svg" <<'PY'
import sys, xml.etree.ElementTree as ET
r=ET.parse(sys.argv[1]).getroot()
ns={'s':'http://www.w3.org/2000/svg'}
p=r.findall('.//s:polyline',ns)
assert len(p)==1
xy=[tuple(map(float,v.split(','))) for v in p[0].attrib['points'].split()]
g=r.find('.//s:g[@id="history-samples"]',ns)
assert g is not None
dots=[(float(c.attrib['cx']),float(c.attrib['cy'])) for c in g.findall('s:circle',ns)]
assert len(xy)==len(dots)==514 and xy==dots
assert len(r.findall('.//s:circle',ns))==524
print('PUBLIC SVG VERIFIED: 514 vertices, 514 history markers, 10 snapshot markers')
PY
 # Recheck leases before the irreversible tag; no force or tag replacement.
 test "$(remote_ref refs/heads/main)" = "$BASE"
 test "$(remote_ref refs/heads/test)" = "$OLD_TEST"
 test "$(remote_ref refs/heads/develop)" = "$OLD_DEV"
 test -z "$(remote_ref refs/tags/v0.3.0)"
 if git show-ref --verify --quiet refs/tags/v0.3.0; then echo 'Local tag already exists; stop'; exit 2; fi
 git tag -a v0.3.0 "$TARGET" -m 'RPC-EQS v0.3.0: verified release; Example 01 genuine 200 s reference, full 514-state history, GUI/CLI manual and permanent develop/test/main workflow. Exact regression, distribution and documentation deployment gates passed. Four primitive NPZ payloads unchanged; 14 open scientific limitations preserved.'
 timeout 20s git push origin refs/tags/v0.3.0:refs/tags/v0.3.0
 timeout 15s git ls-remote origin 'refs/tags/v0.3.0*' > "$ART/release-tag.txt"
 grep -Fx "$(git rev-parse refs/tags/v0.3.0)"$'\trefs/tags/v0.3.0' "$ART/release-tag.txt"
 grep -Fx "$TARGET"$'\trefs/tags/v0.3.0^{}' "$ART/release-tag.txt"
 timeout 15s git ls-remote --refs origin 'refs/tags/*' | sort > "$ART/tags-after.txt"
 grep -v -F $'\trefs/tags/v0.3.0' "$ART/tags-after.txt" > "$ART/tags-historical.txt"
 cmp "$ART/tags-before.txt" "$ART/tags-historical.txt"
 # Reconcile to exact approved main tree; preserve both histories, no checkout.
 test "$(remote_ref refs/heads/main)" = "$BASE"
 test "$(remote_ref refs/heads/test)" = "$OLD_TEST"
 test "$(remote_ref refs/heads/develop)" = "$OLD_DEV"
 timeout 20s git push origin "$BASE:refs/heads/test"
 test "$(remote_ref refs/heads/test)" = "$BASE"
 NEW_DEV=$(printf '%s\n' 'Reconcile develop with verified v0.3.0 main history' | git commit-tree "$BASE^{tree}" -p "$OLD_DEV" -p "$BASE")
 git merge-base --is-ancestor "$OLD_DEV" "$NEW_DEV"
 git merge-base --is-ancestor "$BASE" "$NEW_DEV"
 test "$(git rev-parse "$NEW_DEV^{tree}")" = "$(git rev-parse "$BASE^{tree}")"
 test "$(remote_ref refs/heads/develop)" = "$OLD_DEV"
 timeout 20s git push origin "$NEW_DEV:refs/heads/develop"
 test "$(remote_ref refs/heads/develop)" = "$NEW_DEV"
 printf '%s\n' "$NEW_DEV" > "$ART/develop.txt"
) > "$ART/execution.log" 2>&1
RC=$?
STATE=PARTIAL/BLOCKED
if [ "$RC" -eq 0 ]; then STATE=RELEASE_TAGGED_BRANCHES_RECONCILED; fi
timeout 15s git ls-remote origin refs/heads/main refs/heads/test refs/heads/develop refs/heads/development 'refs/tags/v0.3.0*' > "$ART/final-refs.txt" 2>&1
printf 'state=%s; execution=%s; elapsed=%ss\n' "$STATE" "$RC" "$((SECONDS-START))" > "$ART/outcome.txt"
cat "$ART/outcome.txt" "$ART/execution.log" "$ART/final-refs.txt"
REPORT=docs/audit/reports/RPC-114-execution.md
HANDOVER_PATH=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc114.md"
{
 printf '# RPC-114 execution\n\nTarget: `%s`. Artifacts: `%s`.\n\n' "$TARGET" "$ART"
 cat "$ART/outcome.txt"
 printf '\n```text\n'; cat "$ART/execution.log" "$ART/final-refs.txt"; printf '```\n'
 if [ -f "$ART/public.svg" ]; then sha256sum "$ART/public.svg"; fi
} > "$ART/report.md"
printf '# RPC-114 | %s\n\nStatus: **%s**; owner **ChatGPT**. Target `%s`. [Execution report](../reports/RPC-114-execution.md). Verify actual remote tag, branch ancestry/tree identity and reconciliation CI; no retry or further simulation.\n' "$(date -u +%F)" "$STATE" "$TARGET" > "$ART/handover.md"
printf '# RPC-114 interaction\n\nUTC: %s. User prompt: continue.\n\n' "$STAMP" > "$ART/interaction.md"
cat "$ART/outcome.txt" >> "$ART/interaction.md"
(
 set -euo pipefail
 test "$(remote_ref refs/heads/main)" = "$BASE"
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
 NEW_MAIN=$(printf '%s\n' 'RPC-114: publish final release execution evidence' | git commit-tree "$(git write-tree)" -p "$BASE")
 test "$(remote_ref refs/heads/main)" = "$BASE"
 timeout 20s git push origin "$NEW_MAIN:refs/heads/main"
 test "$(remote_ref refs/heads/main)" = "$NEW_MAIN"
 echo "REMOTE HANDOVER VERIFIED $NEW_MAIN"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
echo "Artifacts: $ART"
exit "$PUB_RC"
