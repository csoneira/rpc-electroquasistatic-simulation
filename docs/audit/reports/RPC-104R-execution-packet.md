# RPC-104R: execute and publish once

Candidate `26debb9e941d36afdb80dad19e389cf76db7334b`, PR #40, exact CI green. Previous RPC-104 stopped before GUI because `python` was missing; local main was behind. No preview executed. Owner: LOCAL CODEX.

From the principal repository directory, run only:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc104r.sh)
```

The prepared script verifies detached worktree and candidate, selects a validated existing interpreter, executes the GUI diagnostic once (25 s + 3 s kill grace), collects evidence and attempts remote handover even if preflight fails. It uses a private Git index, current remote base and nonforce push; no local main checkout changes. An existing explicit interpreter can be supplied through `RPC_PYTHON`. No installs, simulation, retry, cleanup or source edits. Approximate active diagnostic budget 60 s; target total turn 3 min. No redundant CI or additional inspection.

Read the script's final status only; if remote publication fails, report exact error and artifact path, preserve prepared files. If Git push requires approval, request only the scoped docs-only publication; do not bypass approval controls. Return ownership; no merge or release.
