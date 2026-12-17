# RPC-216 execution report

Status: PARTIAL
Candidate: `6c06dd04e1edd64b73f1d92ce48f789861cae294`
Packet base: `c5beef30f84a9baad4eb1eb3630a3bb2b3ae5232`
Remote `develop` before report publication: `6c06dd04e1edd64b73f1d92ce48f789861cae294`
Simulation code digest: `1616c7ce7bc83c05bdfba28e7f4c4ebb60ba3d48e9609d1108d57fa02f6b66b6`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once. Result: **23 passed, 50 failed in 7.23 seconds**, process exit 1; measured wall duration 7.747 seconds (73 collected).

The common exception is `TypeError: assemble_planar_profiles() got an unexpected keyword argument 'disk_node_mask_rectangles'`, from the direct call in `delta_execution.py:168` or the per-gap assembly call in `step_04_optional_physical_kernel_assembly.py:635`. The same unsupported keyword blocks the new disk checks, existing 2D node-mask checks, delta execution contracts and multigap regressions. Failure IDs and full traces for all 50 cases are in the retained pytest log. No retry or source change was made; this run does not verify binary 3D disk equivalence.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc216-2026-12-17_094131+0200`

- `pytest.log` SHA-256: `4b4ecc7abcc742b89fa0cd9ff008a7450c66107bad4eae52d60bd01540c76ef8`
- `command.json` SHA-256: `2d70ec069e8a4f30732f9ed6b26514c771e205254b6ffa7d75bab609831abe6a`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. ChatGPT owns diagnosis, acceptance and any next packet.
