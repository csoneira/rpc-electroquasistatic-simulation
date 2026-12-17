# RPC-224 execution report

Status: EXECUTED
Candidate: `e6060f26f31d0b071b886d9dd582db0f9279e473`
Packet base: `77d6ea694edb83ccfb075d3184bc2f12e7f1ead8`
Remote `develop` before report publication: `e6060f26f31d0b071b886d9dd582db0f9279e473`
Simulation code digest: `1f6fe474de81fc2525b125c10eca771f7e5a5dc8ec497a6ea121aa61e318b168`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once. Result: **52 passed in 9.20 seconds**, process exit 0; measured wall duration 9.557 seconds. All nine new descriptor-aware disk-output cases passed, as did existing external finite-cell kernel, planar EQS output, fractional-disk and independent disk-Dirac regressions. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc224-2026-12-17_113608+0200`

- `pytest.log` SHA-256: `e2599d1e2b9ffae6a78b5d0c88edc20bcafffc22f1984185379c6dae1529485b`
- `command.json` SHA-256: `b917fd2405acfb063e9a6954bf35eb94b1d6c9dedaeff4420aaa9d13c8e97d04`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
