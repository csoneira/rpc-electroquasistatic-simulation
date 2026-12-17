# RPC-222 execution report

Status: EXECUTED
Candidate: `91337c85410ed573a9a78aaa1d2551f559f26c7a`
Packet base: `656fff94bb15900f861717d94f7d5acd7a8b7b1c`
Remote `develop` before report publication: `91337c85410ed573a9a78aaa1d2551f559f26c7a`
Simulation code digest: `2d728b5119f9486bffd5d3aa8d357a333675d1597b504fcd5e42a683d8694344`

## Preflight and execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. Signature preflight passed: `allow_nonmatching_disk=False` is optional on `assemble_planar_profiles` and absent from `assemble_multigap_delta_profiles`.

Ran the packet's one focused command once. Result: **65 passed in 22.68 seconds**, process exit 0; measured wall duration 23.135 seconds. All eight new independent disk-delta assembly cases passed, as did existing disk-overlap, planar assembly, fractional-disk and multigap regressions. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc222-2026-12-17_111706+0200`

- `pytest.log` SHA-256: `f553b3ad4bb2c6f67caaef6b03186077cd47da9fe972c3ff63216414549a0091`
- `command.json` SHA-256: `1fe24011be09ed3ab562cd22a3c5e3f655bcd7d367aba9987d5a1ea3ec1d0322`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
