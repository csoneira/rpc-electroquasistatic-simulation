# RPC-236: publish GitHub release for existing immutable v0.5.0

Owner CODEX. One administrative execution, only from live handover #193 READY. [RPC-235 result](RPC-235-execution.md). User approval in [RPC-233](RPC-233-release-authorization.md) remains valid. All technical gates passed; exact annotated tag already exists. Do not recreate, move, amend, delete, sign, or push any tag. No simulation, regression, build, install, source or product change, branch promotion, or credentials change. ChatGPT will reconcile branches after release publication.

## Verified state and correction

Remote develop report 7c29de57cfba3226b32560c03c324481a7a00703, actual parent b7913c8823e5a73ecbbd3bffa67116b37a10b4b1. Prior handover Base retained dispatch parent rather than actual report parent; archival coordination discrepancy only, do not rewrite history. Independently fetched remote refs and annotated tag object: v0.5.0 object b2df3fa81c6c532726363cc886bdca149d0906cd, type tag, target commit 81a47fd3420cfa8342553c51ef53949b21fc1766, tagger date 2026-12-17T12:55:14Z. Remote release lookup 404. Main 81a47fd3420cfa8342553c51ef53949b21fc1766, test 806cd2d47fec11a5ae34ab79da98f6926c5b3861, common tree 36eb80bfe6acd486ad1737f1194b4381acaa497d. Main push runs 50053280754, 50053280814, 50053280382 passed. Prior gh 2.4.0+dfsg1 command rejected unsupported --verify-tag (exit 1); Git tag default cleanup removed Markdown headings. Preserve immutable tag; use complete original notes unchanged. This packet authorizes a new, compatible release API request, not a retry of the previous command or tag operation.

## Preconditions

Reuse registered clean detached audit worktree, preserve principal checkout/stashes, fetch without pruning/tags. Confirm origin and authenticated repository, exact dispatch/owner, actual remote branch refs, main/test tree and annotated tag identity above, peeled target, historical v0.4.0 unchanged. Verify exact main run success and absence of release by explicit HTTP 404 (not auth/network error). Require actual date 2026-12-17; if not, stop before mutation and report. Verify gh api --help supports --input and --method, and Python 3 standard library available; no installs. Fresh external ART with command evidence. Extract exact notes from pinned b7913c8823e5a73ecbbd3bffa67116b37a10b4b1:docs/release/v0.5.0-release-notes.md, verify SHA-256 cf982af9bdd6b203e0723b08d873965f7720eca86a7b4b598cc6edeb4c82af0a and current dispatch file identical. Do not use cleaned tag annotation as body.

## Single publication request

After all preconditions, create the JSON request using the original notes (UTF-8; preserve trailing newline). This avoids CLI release flags and shell quoting ambiguity:

```sh
python3 - "$ART/release-notes.md" "$ART/release-request.json" <<'PY'
import json
import sys
from pathlib import Path
body = Path(sys.argv[1]).read_bytes().decode("utf-8")
payload = {
    "tag_name": "v0.5.0",
    "target_commitish": "81a47fd3420cfa8342553c51ef53949b21fc1766",
    "name": "RPC Electroquasistatic Simulation v0.5.0: Modular Microphysics and Conservative Deposition Architecture",
    "body": body,
    "draft": False,
    "prerelease": False,
}
Path(sys.argv[2]).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
PY
gh api --method POST repos/csoneira/rpc-electroquasistatic-simulation/releases --input "$ART/release-request.json" > "$ART/release-create.json"
```

Record exact exit/stderr; execute POST once only. No fallback/retry. Verify using read-only API GET repos/csoneira/rpc-electroquasistatic-simulation/releases/tags/v0.5.0: release id, tag_name, title, published_at, html_url, draft false, prerelease false, body matches complete notes (allow only trailing newline normalization). Verify tag object still exactly b2df3fa81c6c532726363cc886bdca149d0906cd, type tag, peeled target 81a47fd3420cfa8342553c51ef53949b21fc1766; branch refs unchanged. If POST fails or ambiguous, inspect existing release via GET; report actual state, no further mutation. No additional assets required; no PyPI publication claimed. Preserve JSON evidence and SHA-256, command times and exact exits. Default aggregate 300 s.

## Publication report

Report-only expected-parent commit RPC-236-execution.md and unique exchange, sequence 194 EXECUTED/PARTIAL/BLOCKED as appropriate, owner CHATGPT, Base actual dispatch parent for report per shared checker. Verify remote handoff. Include actual release id/url/date, body identity, tag and target, branch refs, evidence hashes, exact blocker if any. ChatGPT independently verifies release and reconciles permanent branches. All fourteen scientific limitations preserved.
