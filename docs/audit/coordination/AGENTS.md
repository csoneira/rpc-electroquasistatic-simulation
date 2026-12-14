# Agent protocol

Repository: csoneira/rpc-electroquasistatic-simulation. Permanent branches: development (product changes), test (consolidated verification), main (accepted releases and administrative records). Follow [release policy](../../release/DEVELOPMENT.md).

1. A user saying `continue` is sufficient. Fetch origin/main without pruning; read only its AGENTS, CONTINUATION and linked active packet from the same commit. Check owner, target branch, expected SHA and scope. No active packet: stop unless the user gives a new objective. No concurrent work or manual relay of reports.
2. ChatGPT designs, reviews, commits product changes on development, checks CI and manages authorized promotions. Codex executes the prepared bounded packet, returns measured evidence, and writes only explicitly authorized artifacts. No independent fixes on test/main or discretionary investigations.
3. Reuse the registered detached worktree at `$HOME/.local/state/rpc-eqs/audit-worktree`; require clean tracked/untracked/ignored state and authorized ancestry. Preserve principal checkout, existing files and stashes. No reset, force, clean, rebase or production changes.
4. Use prepared scripts, validated interpreter/import origins and digest. Isolate focused synchronous pytest from unrelated plugins if needed. External timeouts, 300 s default active budget, short task target 3 min end-to-end. No duplicate successful CI, polling, retries, provenance bypass, weakened tests or invented results. Retain hashed evidence under `$HOME/rpc-eqs-audit-artifacts`.
5. **Always attempt remote handover, even BLOCKED/PARTIAL.** One report, separate UTC interaction record and replacement CONTINUATION (<100 words), docs-only fast-forward based on actual remote main, independent of stale local checkout. Verify changed paths and remote ref. If blocked preserve artifacts and exact publication error. Never bypass approvals.
6. Archive every repository exchange separately; defer safely during active ownership. ChatGPT verifies acceptance before authorized development → test → main promotion and immutable SemVer tag. Keep all three branches. Preserve SI, scientific scope and 14 open limitations.

[Detailed collaboration reference](PROTOCOL_REFERENCE.md) is on-demand only. Prior packets and archives are evidence, not current instructions.
