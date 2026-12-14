# ChatGPT START HERE: project onboarding

**This is the starting point for every new ChatGPT session working on this repository.** Copy the prompt below into a new conversation or direct ChatGPT to read this file through the GitHub integration. This is a persistent onboarding prompt, not a live execution packet. The current authorized repository handover determines execution ownership and scope.

## Onboarding prompt

We are working on the RPC electroquasistatic simulation repository:

https://github.com/csoneira/rpc-electroquasistatic-simulation

Local checkout:
`~/REPOSITORIES/rpc-electroquasistatic-simulation`

Access the actual repository through the GitHub integration and recover the authoritative current state from:

- [`docs/audit/coordination/AGENTS.md`](AGENTS.md)
- [`docs/audit/coordination/CONTINUATION.md`](CONTINUATION.md)
- [`docs/research/SCIENTIFIC_LIMITATIONS.md`](../../research/SCIENTIFIC_LIMITATIONS.md)
- [`docs/release/READINESS.md`](../../release/READINESS.md)
- [`docs/release/PROPOSALS.md`](../../release/PROPOSALS.md)
- [`docs/release/ARCHITECTURE.md`](../../release/ARCHITECTURE.md)

Follow the established sequential collaboration protocol between ChatGPT and local Codex. Verify the current branch, commits, pull requests, CI results and execution ownership before making changes. Local validation uses only the reusable detached worktree at `~/.local/state/rpc-eqs/audit-worktree`; never create checkpoint-specific checkouts under `~/REPOSITORIES`.

The repository has completed its initial scientific, numerical and architectural audit. The preserved pre-production baseline is tagged `v0.1.0-preproduction`.

New scientific development uses the permanent `development` branch, then consolidated promotion to `test` and accepted releases on `main`. Follow [development and Semantic Versioning policy](../../release/DEVELOPMENT.md). Preserve verified baselines and address an explicitly defined objective. Prioritize physical correctness, numerical reliability, reproducibility, computational efficiency and maintainability.

Do not modify production configurations or measurement data, weaken regression tests, tune parameters to force agreement, or merge into `main` without explicit authorization.

When an active execution packet exists, follow its ownership and authorization rules. Otherwise, proceed only with the scientific or development objective specified by the user.

The user requires one summarized prompt-and-answer record for every repository-related exchange, including `continue`, in [docs/interactions](../../interactions/README.md). Follow the permanent interaction-archive rule in AGENTS.md; persist the individual record through an authorized documentation-only commit and verify it remotely. This applies to ChatGPT and Codex.

This project is independent of `mingo-computing`.
