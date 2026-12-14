# RPC-104 — Isolate GUI preview stall; one command, no simulation

Owner LOCAL CODEX. Candidate `26debb9e941d36afdb80dad19e389cf76db7334b`, PR #40; all four CI runs passed (49280526294, 49280526308, 49280526285, 49280517091). Relative to 7bfb1d4, only RPC-103 report added; no source changes. RPC-103 clean recovery passed, actual preview stalled twice; last attempt 81 s for 60 s allocation. User reports ~20 min per agent turn. Do not retry the full workflow or inspect unrelated source/history. Goal: obtain real blocking location, not fix it locally.

## Execute

Read only AGENTS.md, CONTINUATION.md and this packet from fetched origin/main. Driver is already prepared on main at docs/audit/tools/diagnose_example_preview.py; no need to read its source or write a new driver. No extra worktree, no CI rerun, no polling. One preflight/diagnostic shell call and one publication batch. Use the existing registered detached audit worktree, not principal checkout. Require current worktree clean (including ignored), detached HEAD exactly 7bfb1d4 or 26debb9e941d36afdb80dad19e389cf76db7334b; candidate ancestry confirmed after explicit fetch. If anything unexpected, stop; no recovery or source edits in this packet. Record UTC start and end and actual shell duration. Run the following in the usual activated environment from the worktree; use shell with set -e and pipefail. Outer timeout is mandatory, including for Tk modal loops. No need to wait 60 s.

```bash
set -euo pipefail
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
cd "$WT"
git fetch origin refs/heads/development/user-examples:refs/remotes/origin/development/user-examples
test "$(git rev-parse origin/development/user-examples)" = "26debb9e941d36afdb80dad19e389cf76db7334b"
git worktree list --porcelain
test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
test "$(git rev-parse HEAD)" = 7bfb1d4dfaa891cf07c0325368fbe77f38a62681 -o "$(git rev-parse HEAD)" = "26debb9e941d36afdb80dad19e389cf76db7334b"
! git symbolic-ref -q HEAD
git merge-base --is-ancestor HEAD 26debb9e941d36afdb80dad19e389cf76db7334b
git switch --detach 26debb9e941d36afdb80dad19e389cf76db7334b
ART="$HOME/rpc-eqs-audit-artifacts/rpc104-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir "$ART"
git show origin/main:docs/audit/tools/diagnose_example_preview.py > "$ART/diagnose_example_preview.py"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$WT/software/src"
date -u | tee "$ART/start.txt"
python -c 'import mrpc_sim; from mrpc_sim.storage.timing_log import simulation_code_digest; print(mrpc_sim.__file__); assert simulation_code_digest()=="8d704b03099d43440236562e47afc88e18ac9ea002abaa21f26f20acb31549fa"' > "$ART/identity.txt" 2>&1
set +e
timeout --signal=TERM --kill-after=3s 25s python -u "$ART/diagnose_example_preview.py" "$WT" > "$ART/preview.log" 2>&1
RC=$?
set -e
printf 'exit=%s\n' "$RC" | tee "$ART/exit.txt"
date -u | tee "$ART/end.txt"
git status --porcelain=v2 --untracked-files=all --ignored | tee "$ART/final-status.txt"
sha256sum "$ART"/{diagnose_example_preview.py,preview.log,identity.txt,exit.txt,final-status.txt} > "$ART/SHA256SUMS"
cat "$ART/preview.log"
```

Check worktree registration and actual import path. If preflight fails, report exact failure, no workarounds. Driver captures real callback entry/exit, actual selected IDs, errors/dialog text, and all-thread stack traces at 8 s intervals. It only intercepts dialogs inside diagnostic process, never approves any action. Expected result 29 x 28 nodes. A successful preview is useful but not GUI simulation acceptance. If final status not clean, retain and report; no cleanup authorized. Do not simulate, analyze, run tests, retry, capture screenshots, or read other files.

## Publish and return

Active shell/diagnostic budget 60 s (outer GUI 25 s + kill grace 3 s); target total turn 3 min including reading, publication, reasoning; hard agent wall-clock enforcement unavailable, stop discretionary work if exceeded. Report in <=30 lines: outcome, exact stages/dialog or last stack frame and relevant trace excerpt, elapsed times, status, artifact location and hashes, no extra investigations. Publish report as docs/audit/reports/RPC-104-execution.md and individual interaction record **on main in a single docs-only fast-forward** with updated CONTINUATION returning ChatGPT; no candidate branch commit needed for diagnostic. Use actual current main base tree and parent, check proposed tree diff contains only these three paths before ref update; verify remote main once afterward. If publication unavailable, preserve records externally and report exact blocker. No force/merge, no edits to reference or candidate source. Preserve existing scientific acceptance gates and 14 open limitations.
