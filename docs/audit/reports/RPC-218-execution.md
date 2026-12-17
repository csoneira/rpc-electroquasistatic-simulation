# RPC-218 execution report

Status: EXECUTED
Candidate: `7d5ae1cca43a16a8f7fa19d200c4e18c4c8092dc`
Packet base: `146e1aca2d16c9d23be43adb0edd617264454b52`
Remote `develop` before report publication: `7d5ae1cca43a16a8f7fa19d200c4e18c4c8092dc`
Simulation code digest: `f513e5622dc5f6b6e80066049b2326ed9680bfd908f104206a5dc498c437fd79`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_disk_excluded_patch.py software/tests/test_physical_kernel.py software/tests/test_kernel_projection.py software/tests/test_microphysics_planar_assembly.py
```

Result: **66 passed in 9.39 seconds**, process exit 0; measured wall duration 9.815 seconds. All 19 new disk-excluded patch cases passed, along with existing planar kernel, projection, profile and assembly contracts. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc218-2026-12-17_104203+0200`

- `pytest.log` SHA-256: `7da2ff04951621562fa94842cd6ebc1a6d656f9613cd26afad47f47b24dbcacf`
- `command.json` SHA-256: `80a4f177cb70a4bfb8ce73e4982ec5ed5b44b7a0de17580300434cf77b616296`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
