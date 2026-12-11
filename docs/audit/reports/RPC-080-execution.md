# RPC-080 local Git inventory

## Checkpoint and synchronization

- Began on clean `main` at `2324879286cd7da3b009b9a190fac9fc4e7cc575`, one commit behind `origin/main`. The intervening commit `adb9e102997422a96aea98641c031a013e9bae6a` changed only `docs/audit/coordination/{AGENTS,CONTINUATION}.md`, `docs/audit/reports/RPC-080.md`, and `docs/release/READINESS.md`. With zero local-only commits and no skip-worktree or assume-unchanged entries, fast-forwarded clean main. Local and remote main now agree at `adb9e10` before this evidence commit.
- PR #35 is merged; open PR query returned none. Merge commit `2324879286cd7da3b009b9a190fac9fc4e7cc575` has the same tree as accepted audit head `9b5e5f4d1f67829755351e7ca543299b702679ae`. Post-merge EQS workflow run `48742074446` succeeded. No tests or simulations were run for this administrative inventory.

## Branch, worktree, and ref inventory

- Two local branches: `main` at `adb9e10`, tracking `origin/main`; and `audit/scientific-transparency` at `e4a16fd`, one commit behind `origin/audit/scientific-transparency` (`9b5e5f4`). Both local branch tips have zero unique commits relative to `origin/main` and are merged. The remote audit branch is also merged into main. No unmerged refs. Remote and worktree prune dry-runs reported no candidates.
- Exactly two registered worktrees; neither is locked or prunable. Principal checkout `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation`: `main`, `adb9e10`, clean tracked/untracked state, reachable from `origin/main`. Reusable audit worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`: detached at `9b5e5f4`, clean tracked/untracked state, reachable from both `origin/main` and `origin/audit/scientific-transparency`; ignored entries are Python/pytest caches only. No other matching repository directory exists under `~/REPOSITORIES`.
- Main sparse checkout is enabled with non-cone patterns `/*` and `!/legacy/PAST_ARTIFACTS/`; the excluded historical path has no tracked files in the current tree. Both worktrees have zero skip-worktree and zero assume-unchanged index entries. Sparse state did not hide tracked content or obstruct the documentation fast-forward.
- Five tags are present and retained: three `archive/marq-tof-tracker-2026-*` tags, `v0.1.0-preproduction`, and `v0.2.0`. Object database: 5,757 loose objects (91.97 MiB), 11 packs (100.79 MiB), 45 prune-packable objects, zero garbage. No prune, GC, or ref deletion was run.

## Stashes and ignored files

- Preserved both stashes. `stash@{0}` (`082d1c2`, 2026-10-07), based on reachable commit `7ec8783` (2026-10-01): 28 paths, 1,918 insertions/173 deletions, including source, tests, configs, scripts, and documentation for local physics/electromechanics scans. `stash@{1}` (`11dd0de`, 2026-09-30), based on reachable commit `ccacb38`: 20 paths, 1,562 insertions/55 deletions, including source, tests, configs, plotting, and documentation. Neither stash path list includes `data/` or `results/`; both contain substantial recoverable user changes despite their base commits being merged. No stash was applied or dropped.
- Inspected all ignored status entries (89). Python caches and `.pytest_cache` are disposable build/test state, but were left untouched. Preserved potentially valuable ignored content: `.venv` (392 MiB), `results/` (15 MiB), GUI figures (2.7 MiB), GUI previews (8.5 MiB), legacy article build (1.1 MiB), and `software/tests/support` (12 KiB), plus egg-info. Root hidden names are `.git`, `.github`, `.gitignore`, `.pytest_cache`, and `.venv`. No ignored files or scientific outputs were deleted.
- RPC-078 artifacts remain at `/home/csoneira/rpc-eqs-audit-artifacts/rpc078-8e14ab70938cad91df9c790245cf540d1297a823/`. All 389 manifest entries passed `sha256sum -c SHA256SUMS`; manifest SHA-256 remains `6151f4b2b852167284af09397c62b3638d5dd217150734c3334a673a28567a96`.

## Commands and cleanup recommendations

Ran the packet's read-only branch/ref/worktree/stash/tag/object/status commands, `git remote prune --dry-run origin`, `git worktree prune --dry-run --verbose`, stash `--include-untracked --stat` and `--name-status`, `find` for matching repository directories, and the RPC-078 checksum verification. The only repository update was the authorized `git merge --ff-only origin/main` of the clean docs-only commit.

No worktree, stash, tag, remote ref, ignored file, or result directory is obsolete enough to remove from this evidence. No cleanup was performed. Optional cleanup for user decision: the local `audit/scientific-transparency` branch is unused by either worktree and its tip is reachable from main; if desired, remove only that local name with `git branch -d audit/scientific-transparency`. Keep the remote audit branch as provenance. Do not drop either stash or remove ignored results/previews without separate review and explicit direction. No further Git pruning is indicated.

Packet status: **EXECUTED**. Next owner: **CHATGPT** to review the inventory and cleanup recommendation. No source changes, tests, simulation runs, deletions, or new worktrees.
