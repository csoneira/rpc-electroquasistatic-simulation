# RPC-207 execution report

Status: EXECUTED
Candidate: `235dbb6c75c7111845605738a636680bdfc0987d`
Packet base: `46841ff7e6ab879da04daebc9c93b9246f52ed41`
Remote `develop` before report publication: `235dbb6c75c7111845605738a636680bdfc0987d`
Simulation code digest: `af5e5612734ed43cf6e97fcbba08def6b672d8b55342c2e7ebae5c2e20002145`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

One focused command ran, with the packet environment and pytest plugin autoload disabled:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_multigap.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_microphysics_delta_stationary.py software/tests/test_microphysics_delta_ordinary_2d.py software/tests/test_microphysics_delta_ordinary_3d.py software/tests/test_microphysics_planar_assembly.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_profile_output.py
```

Result: **163 passed in 22.70 seconds**, process exit 0; measured wall duration 23.168 seconds. No retries or source changes. All 22 new multigap cases passed: six mixed-field/flux cases; two three-gap split sub-ULP cases; six split transient/stationary cases; six ordinary transient/stationary cases; and two cross-gap rejection cases. The batch also passed delta execution/trajectory/stationary; ordinary 2D and 3D; planar assembly, planar EQS output and profile output tests. These cover two/three-gap native comparison, actual flux and per-gap ledgers, split sub-ULP handling, independent current/J and accepted-state balance, four electrical solver variants, cross-gap rejection and prior external projection regressions within the focused suite.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc207-2026-12-16_184130+0200`

- `pytest.log` SHA-256: `df866114c0c23dfd78fe1eb0fcbaa7cabb78dca00110e104604b0088ff598d96`
- `command.json` SHA-256: `b1f09b91c576588db2c7ebfdbb4facb36b867dda6932cc4157118f34f3150618`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. Independent acceptance and any promotion remain with ChatGPT.
