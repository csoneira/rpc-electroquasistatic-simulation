# RPC-210 execution report

Status: EXECUTED
Candidate: `c2134b27ead28446b553f513bd8ca4355c017f5d`
Packet base: `3b140526d665b14f3231c6c6d10d3e64a73ec0e0`
Remote `develop` before report publication: `c2134b27ead28446b553f513bd8ca4355c017f5d`
Simulation code digest: `ac6a1956de6cad0272e6cb3aa2819c975843ca15744a80a9e271957c3e56e92f`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

One focused command ran, with the packet environment and pytest plugin autoload disabled. Result: **174 passed in 23.31 seconds**, process exit 0; measured wall duration 24.000 seconds. No retries or source changes. The four new critical-mesh tests passed. They verify the two-line fixture's roundoff-coincident coordinates produce no artificial interval, preserve endpoints and physical feature coordinates, retain protected-coordinate priority, reject distinct protected features in one coalescing group, and certify finite native circular initialization without an experimental delta binding.

All 136 original RPC-209 cases passed unchanged, including the three split-trajectory cases that previously failed before their first step. The native initialization certificate passes the configured relative residual bound; fixed potentials and finite state are verified. The mesh checks preserve endpoints `0` and `0.006 m`, critical feature coordinates, and the fixture's macroscopic interval widths (minimum greater than `1e-6 m`). Existing mesh configuration, planar, capacitance reporting and effective-capacitance policy tests also passed.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc210-2026-12-16_192003+0200`

- `pytest.log` SHA-256: `73fe519900a44a1e9389efbb54924af6655b88db529c275d6040254c1a5caf90`
- `command.json` SHA-256: `6e7dc030e4a8af38c076368a51924dce95759b05c54bd891157bac85c72a5b7d`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. Independent acceptance and any promotion remain with ChatGPT.
