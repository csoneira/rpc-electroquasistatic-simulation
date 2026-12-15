# Portable ChatGPT–Codex collaboration standard v1

Developed and documented in RPC-EQS on 2026-12-15, after repeated scientific-software audit and release cycles. Repository-independent, model-independent. This kit is a template, not an instruction to execute RPC-EQS tasks.

## Intended operating model

The user alternates the same prompt, `continue`, between a reasoning/development agent (ChatGPT online) and a low-cost local execution agent (Codex). The repository is the durable shared memory. The user never has to paste another agent's logs, maintain the state manually, or guess which agent owns work.

The reasoning agent owns scientific/technical judgment, design, code and tests, scoped execution packets, evidence review and authorized integration. The execution agent owns the local execution of prepared instructions and measurement/evidence publication. Select the least expensive available executor model and lowest adequate reasoning setting; use a stronger model only when needed for reliable execution. No dependence on a model name or provider's current product menu. The protocol cannot switch a user's model, grant permissions, or guarantee a particular cost/latency.

## Adopt in another repository

1. Copy the four templates in this directory into an agreed, version-controlled coordination directory (suggested `docs/coordination/`). Rename the template files to AGENTS.md, CONTINUATION.md, CHATGPT_START_HERE.md and EXECUTION_PACKET_TEMPLATE.md. Fill repository, branch, worktree and artifact placeholders, establish explicit project-specific policies and permissions. Do not copy RPC-EQS evidence, paths or scientific assumptions. Keep current project instructions; reconcile conflicts, never silently overwrite existing root AGENTS.md. If desired, add a short root AGENTS.md pointer to the chosen coordination path; ensure existing Codex discovery instructions are preserved.
2. Select the authoritative remote coordination branch (often main), separate product development from verification and accepted releases as appropriate. Define protected paths, authorized edits, release authorization and numerical/scientific acceptance rules. Preserve user work and production data.
3. Initialize CONTINUATION as IDLE or a single bounded READY packet with an exact candidate. Commit and verify it remotely. Record its full SHA and commit time. Both agents must read from the same remote snapshot; never use the principal local checkout's stale copy.
4. Bootstrap ChatGPT once: give the repository URL and link to the adopted CHATGPT_START_HERE.md, ask it to follow the live protocol. Bootstrap Codex once: ask it to load the authoritative remote AGENTS and CONTINUATION before any work; a root pointer may help but explicit remote reads remain necessary. Use a fresh, small context for execution turns when practical. Thereafter the user need only type `continue`.
5. Dry-run the workflow with a harmless bounded task (e.g. one focused existing test). Check both successful and blocked handovers, timestamps, exact candidate checks, wrong-owner no-op, unchanged user files and remote publication. Do not begin expensive or high-risk work until the transport works.

## Non-negotiable handover rules

- A single source of truth: remote CONTINUATION, max 100 words AND 2000 UTF-8 bytes. Replace, never append history. State task ID, status, next owner, exact candidate, single packet/report link, bounded next action. Full commands, gates and evidence go in linked files. Archives are not active context. Read only routine AGENTS, CONTINUATION and one linked packet/report; additional targeted source/evidence only as required. No entire repository or archive scans by the executor.
- One active worker; human alternation is the concurrency mechanism. READY is permission for the designated worker only, not a distributed lock. Do not launch parallel workers, including two sessions of the same role. While the executor owns an active packet, the reasoning agent does not edit its candidate or packet. Wrong-owner invocation does not change remote state. For automated/concurrent use, add an explicit atomic claim/lease protocol before enabling concurrent workers; the basic template does not solve duplicate execution races.
- Use explicit input/permission gates, exact commits and source identities, a clean isolated reusable worktree where appropriate, unique artifact paths, verified dependencies and hashes, individual process timeouts and an aggregate active-work budget. Default active budget 300 s; aim for <=3 min end-to-end for short tasks (not a guarantee). Separate measured command duration from agent/approval overhead. Stop and report partial results on budget exhaustion. No unapproved retry, scope expansion, expensive discovery, repeated successful tests/CI or polling loops. Failure is evidence, not authorization to fix. Respect approval prompts.
- Publish report, compact handover and one interaction archive together using a docs-only fast-forward/compare-and-swap based on actual remote parent. Verify allowed paths and new remote ref. Keep raw artifacts outside Git unless authorized. A failing command must not skip the publication attempt; publication failure must not be hidden. Do not report a successful transfer until verified remotely. If publication fails, preserve exact local evidence and error, report UNPUBLISHED and NEXT: VERIFY REMOTE; do not send the other worker into stale instructions. Recover publication only through an authorized, non-destructive procedure. Never force, reset or overwrite user changes.
- Archive each user exchange with actual UTC timestamp (precision and meaning stated), prompt/answer summary, relevant refs, decisions, actual results and limitations. No private reasoning, secrets or invented evidence. Defer archive safely rather than race active work. Keep filenames unique. Distinguish tests passing, execution complete, scientific acceptance and release eligibility.

## Timestamp and display contract

Every visible terminal response must end with exactly one status footer (substitute values; no trailing prose):

```text
NEXT: CHATGPT | Commit: <short SHA> | YYYY-MM-DD HH:MM:SS UTC
NEXT: CODEX | Commit: <short SHA> | YYYY-MM-DD HH:MM:SS UTC
NEXT: IDLE | Commit: <short SHA> | YYYY-MM-DD HH:MM:SS UTC
NEXT: VERIFY REMOTE | Commit: UNPUBLISHED | <actual observation UTC or unavailable>
```

Choose one line only. The timestamp is the Git **committer time of the latest verified commit that changed CONTINUATION**, rendered in UTC; it is not the task start time, an estimated finish time, the time a stale window is viewed, or a claim about exact network publication latency. Commit metadata is a practical stable ordering/display aid; the current verified remote owner overrides clocks and timestamps (e.g. same-second commits, clock skew, a stale UI). Commit SHA resolves identity. For a wrong-owner/no-op turn, repeat the same current verified footer; explicitly say that no new handover occurred. For idle, no new execution. For an unavailable connector, unknown head or failed verification, use VERIFY REMOTE and mark unverified rather than invent a timestamp or owner. Do not falsely announce handoff.

Local verification example (adapt branch and path; execute from the authorized repository):

```bash
git fetch origin main
snapshot=$(git rev-parse --verify origin/main)
git show "$snapshot:docs/coordination/AGENTS.md"
git show "$snapshot:docs/coordination/CONTINUATION.md"
handover=$(git log -1 --format=%H "$snapshot" -- docs/coordination/CONTINUATION.md)
git show -s --format='%H %cI' "$handover"
```

Convert the returned ISO 8601 committer time to UTC (e.g. GNU date or Python datetime); preserve seconds. ChatGPT can use the equivalent verified GitHub branch/commit APIs. After publishing, check actual remote ref and the new CONTINUATION content; then use that commit's timestamp. The local execution script should print the same footer as its final line and Codex must repeat it as the final line of its user-visible answer. The reasoning agent must likewise end its answer with the verified footer. Interaction timestamps and preparation timestamps may be separately recorded, but never confuse them with the authoritative handover stamp.

## Files

- [AGENTS.template.md](AGENTS.template.md): concise routine instructions.
- [CONTINUATION.template.md](CONTINUATION.template.md): single current handover.
- [CHATGPT_START_HERE.template.md](CHATGPT_START_HERE.template.md): one-time bootstrap.
- [EXECUTION_PACKET.template.md](EXECUTION_PACKET.template.md): bounded task template.

These are deliberately small, plain Markdown files. Keep this detailed guide on-demand, not part of every executor context. Adapt it to existing project governance, permissions and safety requirements. A template is not authorization for a production change or a release. Version this protocol as it evolves; do not change the active packet while it is being executed.
