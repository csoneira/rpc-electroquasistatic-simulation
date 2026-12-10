# RPC-074 local validation attempt

## Status and checkpoint

**BLOCKED / incomplete; no software failure established.** Starting worktree and authorized tested commit were `51b92d52d651d4a6bae2c682c59acb5c1c0c127e`; baseline/evidence was `44a30d68fae0b9fcf611837e167891d28eb540fb`; baseline main `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Branch `audit/scientific-transparency`; PR #35 is open, draft, and mergeable. Push CI `48570363929` and PR CI `48570380282` for the tested commit both succeeded.

The single registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree` was verified against the repository common Git directory. At start it was clean of tracked/untracked files; ignored paths were only `.pytest_cache/` and Python `__pycache__/`. The RPC-073 execution report was present in the baseline commit. Main checkout and both stashes were preserved. No new worktree or simulation was created.

## First observed stop and partial results

The baseline preflight exited 0 with Python 3.10.12, `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolving under the reusable worktree; baseline digest was `e0da8a2fbc911248c813bc1f41cf67510113724c00f69486e9558e95f7775a18`. Baseline tracked-input counts passed: 234 config files and 37 data/resource files. `plan_before` exited 0 and wrote 2,998,205 bytes.

After switching to the tested commit, its preflight also exited 0 and resolved the same worktree roots. Its actual digest was `c9f83150bbc952a6ff5e8d64c5683f49055386dff0306cb38d6b412baa95760d`. An extra local guard then incorrectly required this new digest to equal the baseline digest, causing the shell to exit 1. This was an operator-added check error; the new digest changed as expected. The packet's plan-after snapshot, comparison, compile, focused tests, and full tests were not run. No retry was made under the packet's no-retry instruction. No numerical or software test failure is claimed.

The actual partial command artifacts are retained outside Git at `/home/csoneira/rpc-eqs-audit-artifacts/rpc074-51b92d52d651d4a6bae2c682c59acb5c1c0c127e/`:

| Artifact | SHA-256 |
| --- | --- |
| `baseline_preflight.log` | `02f6ad707f95b22f61219e7ddfc9fac58ae8538927bf1049b583b1d80dc3b12b` |
| `preflight.log` | `aa3149c52e563c8f7b6a6214ee8a7be2426f219e0744f3860275acb003eab565` |
| `plan_before.log` (2,998,205 bytes) | `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7` |
| `plan_input_snapshot.py` | `0401acd39fcb8668d290843bae271ecc4e5979dd4ad5f49e6a7e4bc1b50b7c53` |

The three present `.exit` files (`baseline_preflight.exit`, `plan_before.exit`, `preflight.exit`) contain `0`; each has SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`. The guard's exit 1 was not recorded by the packet logger.

Next owner: **CHATGPT** to review this partial evidence and issue any replacement/resumption instructions. No source, test, config, or data files were changed.
