# TASK-XXX — bounded execution packet

Owner: LOCAL CODEX. Candidate: `FULL_COMMIT_SHA`. Authoritative coordination branch: [BRANCH]. Purpose: [one concrete question or measurable objective].

## Authorized scope

- Exact inputs, configuration and source/environment identity: [details].
- Allowed commands, writable paths and expected outputs: [details].
- Prohibited edits and side effects: [details].
- Previous evidence required (exact path and digest): [details or none].

## Execute once

```bash
# Replace with tested, exact commands; check script syntax before execution.
# Verify authoritative handover, owner, candidate, clean worktree, inputs.
# Use explicit per-command timeouts and an aggregate active budget.
```

Active budget: [seconds; default 300]. Short-task target: <=3 min where appropriate. Stop on failed preflight, exhausted budget or unexpected result. No automatic retry, new investigation, broad test suite or polling. Do not bypass approval controls.

## Acceptance and evidence

Predeclare objective pass/partial/fail conditions, units, required outputs, actual elapsed durations, full exit status, relevant quantitative results, raw evidence location/hashes, and exact limits. Include failed cases. Execution success alone is not scientific or release acceptance.

## Publication

Attempt report, compact replacement CONTINUATION and one individual interaction record in a single authorized docs-only fast-forward against actual remote parent. Return ownership to ChatGPT even when blocked, provided remote publication succeeds. Verify exact changed paths and remote ref. Preserve local artifacts and exact publication error if blocked; never imply successful handoff. No additional work after publication.

Final visible line: `NEXT: CHATGPT | Commit: <verified short SHA> | YYYY-MM-DD HH:MM:SS UTC`. Use actual verified handover commit metadata; on failed/unverified publication use NEXT: VERIFY REMOTE and mark UNPUBLISHED/UNVERIFIED with actual observation time or unavailable. No prose after footer.
