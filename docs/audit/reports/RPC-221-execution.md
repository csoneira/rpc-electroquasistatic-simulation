# RPC-221 execution report

Status: EXECUTED
Candidate: `35266a644db06731508efd47892ab23b1076c217`
Packet base: `d80a8059cf10781ed1f6e9c323777c3ee1aa5436`
Remote `develop` before report publication: `35266a644db06731508efd47892ab23b1076c217`
Simulation code digest: `7af859626909537e8096795f6f03ac994c10e03799b8cf619e5ae085ca009969`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_disk_overlap.py software/tests/test_microphysics_disk_excluded_patch.py software/tests/test_physical_kernel.py software/tests/test_kernel_projection.py software/tests/test_microphysics_delta_fractional_disk_3d.py
```

Result: **69 passed in 8.25 seconds**, process exit 0; measured wall duration 8.902 seconds. All eight new independent disk-excluded overlap cases passed, along with existing disk-excluded patch, physical-kernel, projection and fractional-disk regressions. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc221-2026-12-17_111028+0200`

- `pytest.log` SHA-256: `f04a091987e26458b5d0fcf90d219369782e05be2780947a932836c571e0ffbb`
- `command.json` SHA-256: `ae17835aa536bfc41b3303fda797e3b5a9f6dd96e9ff34e51d19c49bd80b889a`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
