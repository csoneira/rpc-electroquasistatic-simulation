# RPC-208 execution report

Status: EXECUTED
Candidate: `92fb9d4508a1d33d8ada189dd8f33400670422e0`
Packet base: `ba2fdd6f3e86204ac87abf30a5adae4c1f1d8136`
Remote `develop` before report publication: `92fb9d4508a1d33d8ada189dd8f33400670422e0`
Simulation code digest: `a51055f345cf5e46947cad994867acf5cfbf208d59b0f644c329f51d8ac95b1c`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

One focused command ran, with the packet environment and pytest plugin autoload disabled:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_fractional_2d.py software/tests/test_microphysics_delta_multigap.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_planar_assembly.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_profile_output.py software/tests/test_microphysics_local_eqs_output.py
```

Result: **121 passed in 16.49 seconds**, process exit 0; measured wall duration 16.980 seconds. No retries or source changes. All 11 new fractional-2D tests passed: clipped/overlapping clear-interval complements; six single/two-gap comparisons at zero, partial and full flux; three split trajectories; and rejection of an obstructed node-mask rule.

The comparisons contain actual blocked columns and nonzero partial subpatch areas. Summed subpatch area matches each native slot's area, and total source area matches `gaps * 0.0048 * depth` within the test's stated 1e-12 relative tolerance. Event rates match area times the original native-slot local flux; patches exclude the spacer interval [0.0024, 0.0036] m. Full, structured and direct outputs are compared; direct current and residual Jacobian match native results at the test tolerances, blocked columns carry zero charge per event, and three split steps (flux 0.25, 0, 0.5) agree with native. The node-mask approximation raises the expected `DepositionError`. Prior multigap, delta execution, planar assembly/output, profile output and local EQS output tests also passed.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc208-2026-12-16_190056+0200`

- `pytest.log` SHA-256: `c177a52c527ddfdca21ee2aa61293e1785594ec74913a4d15c4b4a66a4eb543a`
- `command.json` SHA-256: `faebd48e6fed4025a616afc0652c8775a8dc2b78100974b72c88a28886845813`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. Independent acceptance and any promotion remain with ChatGPT.
