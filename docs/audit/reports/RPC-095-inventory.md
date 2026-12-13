# RPC-095 housekeeping inventory | EXECUTED

2026-12-13 UTC. Read-only inspection at principal `main` `0bf72b0e94aa11d6c20a97daa71b805223ecefd4`; synchronized cleanly from `71eb247ebc8952f98ab50dd153363f315a215333`. Origin: `https://github.com/csoneira/rpc-electroquasistatic-simulation.git`. Main equals origin/main. Sole registered audit worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree` is detached at accepted merge `ac19c10ce8cc48bf3957e9916be08b96a60a14db`, clean tracked/untracked; principal is also clean tracked/untracked. No worktree switch was required for this read-only packet. No deletion, move, test, build or simulation was run.

## Git and CI

- Local branch: `main` only, checked out in principal. No local-only commits. Remote branches: `main`; `fix/rpc-084-execution-contracts` at `1de4e1a457a7c7b380fe77bb60f914abadb8a76a`; `fix/rpc-087-execution-identity` at `014b106a5c0f79c443d2aece394561478c44c0bb`. Both fix tips are ancestors of main, with 52 and 29 main-only commits respectively and zero fix-only commits. Neither is checked out. These are remote branch deletion candidates for a separately authorized action, not deleted. No open PRs.
- Main is a documentation-only descendant of accepted merge; no divergence. Current main CI run `49097921349` completed/success.
- Stashes preserved: `stash@{0}` `082d1c2be9a1a92083b326d653773e5937b73c01` (pre-main-sync local physics mechanics scans); `stash@{1}` `11dd0de451c2816c9a289210991445e8aeff8122` (pre-2d-final-merge local work). Contents were not opened.
- Five tags preserved: `archive/marq-tof-tracker-2026-results-2026-10-14` `7c2f7f5` (32-point raw campaign and analysis); `archive/marq-tof-tracker-2026-spacer-array-results-2026-10-14` `232047c` (adhesive-dot 8-point raw campaign and analysis); `archive/marq-tof-tracker-2026-spacer-materials-results-2026-10-14` `68cde76` (spacer-material 16-point raw campaign and analysis); `v0.1.0-preproduction` `242c9cd` (verified pre-production baseline); `v0.2.0` `d13509b` (numerical verification milestone).

## Local generated files

All sizes below are logical file bytes from a bounded, symlink-safe, same-filesystem scan; `du` disk allocation is larger. The complete per-entry count, size and path inventory is in external `inventory.json`. No unreadable or cross-filesystem paths were encountered. Ignored does not imply disposable.

| Location/category | Entries | Files | Bytes | Decision |
|---|---:|---:|---:|---|
| Principal `.venv/` | 1 | 12,442 | 376,005,346 | Preserve working environment |
| Principal `results/` | 11 | 69 | 13,894,270 | Preserve scientific output/checkpoints |
| Principal `software/gui/` ignored previews/figures | 37 | 48 | 10,615,872 | Review generated visualization value before any cleanup |
| Principal Python/pytest caches | 40 | 473 | 3,563,257 | Proposed cleanup allowlist below |
| Principal article build, egg-info, test support | 3 | 7 | 1,083,284 | Ambiguous or reproducible; preserve pending inspection/decision |
| Audit Python/pytest caches | 23 | 226 | 1,818,742 | Proposed cleanup allowlist below |

Principal ignored entries total 92; audit 23. Principal `results/` includes `lip_monogap_rpc_2d_hades_70/` and spatial verification data/validation records. Its 18 symlinks were not followed. Audit has no ignored scientific results. Top-level `~/REPOSITORIES` contains this repository and four distinct other project directories (`mingo-gui-tools`, `DFH_PULSES`, `BIBLIOGRAPHY_PROJECT`, `rpc-avalanche-physics`); none was traversed or identified as an obsolete RPC worktree.

## Retained external evidence

`/home/csoneira/rpc-eqs-audit-artifacts/` had 51 pre-existing checkpoint directories plus this new RPC-095 inventory directory, totaling 230,562,111 logical bytes during the scan; 19 directories had a top-level `SHA256SUMS`. The others are not therefore disposable: older reports reference evidence without a top-level manifest. No historical content rehash was performed. Largest retained directories:

| Directory | Logical bytes | Main content |
|---|---:|---|
| `rpc053-26b3d36-20261209` | 84,124,046 | production, production.log |
| `rpc092-014b106a5c0f79c443d2aece394561478c44c0bb` | 48,153,451 | build-source, plan_after.log |
| `rpc086-62597cdb9077bc7b674c827ba0bf9c24ae30ea2e` | 45,440,452 | package-probe, catalog-snapshot.json |
| `rpc052-ed20f62-20261209` | 8,657,492 | resolved_selected_families.json, direct_plan.log |
| `rpc084-1de4e1a457a7c7b380fe77bb60f914abadb8a76a` | 6,189,011 | plan_after.log, before |

`rpc053` production output is unique scientific/verification evidence. `rpc092/build-source` (38,725,054 bytes), `rpc092/wheel-extract` (2,195,185 bytes), and `rpc086/package-probe` (41,392,201 bytes) look like repeatable package/checkout captures but may encode exact comparison evidence. `rpc073` and `rpc074`–`rpc077` contain similar ~2,998,205-byte plan logs. None is proposed for removal without a reference and checksum review. Historical checksum manifests and all checkpoint evidence stay at their current paths. A future tidy layout could add an index mapping checkpoint, commit, authoritative manifest and report; retain unique numerical evidence in place and only then consider proven duplicate captures. This would require its own authorized packet.

## Prioritized proposed cleanup allowlist (no commands executed)

1. After specific user authorization, remove only the following 63 exact cache paths. They contain Python bytecode or pytest cache, total 5,381,999 logical bytes (about 5.13 MiB). Recheck contents and path ownership immediately before any removal. This is the complete allowlist; no other path is authorized by this report.

```text
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.pytest_cache
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/legacy/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/legacy/software/src/mrpc_sim_legacy/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/legacy/software/src/mrpc_sim_legacy/registry/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/legacy/validation/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/benchmarks/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/gui/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/orchestration/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/shared/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/abbrescia_alice/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/carboni_high_rate/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/disk_spacer_active_solver_assessment/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/disk_spacer_mesh_scaling/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lip_monogap_electrode_rate_scan/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lip_monogap_rpc/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lip_monogap_rpc_2d_electrode_comparison/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lip_monogap_rpc_2d_electrode_comparison_2m/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lip_monogap_rpc_2d_electrode_rate_scan_2m/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lip_monogap_rpc_2d_paint_resistivity_scan_2m/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lippmann_riegler_dc/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lippmann_riegler_multigap_equilibrium/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lippmann_riegler_single_gap_turn_on/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lippmann_riegler_two_gap_hv_scan/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/lippmann_riegler_two_gap_staggered/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/microgap_mesh_adaptation/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_analysis/specific/passive_hv_turn_on_direct/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/backends/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/proposal/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/shared/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/stage0_setup/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/stage1_run/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/stage1_run/step_1_deposition/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/stage1_run/step_3_electromechanics/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/src/mrpc_sim/storage/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/tests/__pycache__
/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/software/tests/support/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/.pytest_cache
/home/csoneira/.local/state/rpc-eqs/audit-worktree/legacy/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/shared/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/abbrescia_alice/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/disk_spacer_active_solver_assessment/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/lip_monogap_rpc_2d_electrode_rate_scan_2m/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/lip_monogap_rpc_2d_paint_resistivity_scan_2m/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/lippmann_riegler_dc/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/specific/passive_hv_turn_on_direct/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/backends/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/proposal/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/shared/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage0_setup/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_1_deposition/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_3_electromechanics/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/storage/__pycache__
/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/tests/__pycache__
```

2. Remote merged branch candidates are the two exact fix refs above. Delete only after explicit user authorization and a fresh ancestry/ref check. No local branch deletion is needed.
3. GUI previews/figures, article build, egg-info, test support, `.venv`, all `results/`, stashes, tags and all external artifact directories are excluded from the allowlist. Their review or removal requires a separate decision and evidence check. The estimated immediate reclaimable logical space is limited to the cache total; disk blocks may differ.

Before: one reusable audit worktree, principal checkout with ignored caches and protected outputs, chronological external checkpoint evidence. Proposed after a separately authorized cleanup: same worktrees and protected evidence, only exact cache entries absent, both merged remote fix refs optionally absent; an evidence index may be added later without relocating data. No destructive operation occurred in RPC-095.

External inventory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc095-housekeeping-inventory-2026-12-13_10-55-43/inventory.json` and source script `inventory.py`. Artifacts were scanned without reading file contents, following symlinks or crossing filesystems. Next owner: **CHATGPT** to review this proposed housekeeping; destructive cleanup awaits specific user authorization.

Actual inspection commands included `git fetch origin`, `git pull --ff-only origin main`, `git status --short --branch`, `git status --short --ignored`, `git branch -avv`, `git for-each-ref`, `git stash list`, `git worktree list --porcelain`, `git ls-remote --heads origin`, `git rev-list --left-right --count`, `gh pr list --state open`, `gh run list`, bounded `du -sk`, top-level `find`, and `timeout 60 python3 inventory.py`. All inspections exited 0; no timed-out or unreadable paths. Syntax checks, automated tests, simulations, comparisons and performance measurements were outside this administrative packet and were not run.
