# RPC-215 execution report

Status: EXECUTED
Candidate: `5d9937aba971c5d7909a69e5792306f13c6ae0b0`
Packet base: `5f511b0e5d61aec49cff11a47bb72829a22c7ac1`
Remote `develop` before report publication: `5d9937aba971c5d7909a69e5792306f13c6ae0b0`
Simulation code digest: `70ca63076b50dc5f716b803e08c8f76afcbf007f6f7248b4ed072c6f7bae265a`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_node_mask_2d.py software/tests/test_microphysics_delta_fractional_2d.py software/tests/test_microphysics_delta_circular_2d.py software/tests/test_microphysics_delta_execution.py
```

Result: **67 passed in 5.72 seconds**, process exit 0; measured wall duration 6.228 seconds. All 12 new native binary node-mask cases passed, as did the revised fractional/circular binary-scope checks and prior fractional, circular and delta-execution regressions. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc215-2026-12-16_210912+0200`

- `pytest.log` SHA-256: `1188dd96ac11e12038850b7d3306a629de56f1e324113e7b986d3c85accb75f5`
- `command.json` SHA-256: `be99090ac33f97b5c04a09b9cbf24360be32e6ccda97f0ffb29275f6934b446b`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
