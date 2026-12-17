# RPC-225 execution report

Status: EXECUTED
Candidate: `03689c2ffcc093348261b4a641e1cdbe3e4679fd`
Packet base: `b50d66199e8dd633a97f81fd58a5517d24525c01`
Remote `develop` before report publication: `03689c2ffcc093348261b4a641e1cdbe3e4679fd`
Simulation code digest: `8d704b03099d43440236562e47afc88e18ac9ea002abaa21f26f20acb31549fa`

## Execution

Used the registered detached audit worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from the worktree `software/src`. The principal checkout was preserved.

Signature preflight confirmed `allow_tabulated_disk=False` on `assemble_planar_profiles` and no such parameter on `assemble_multigap_delta_profiles`. Ran the packet's single focused pytest command once. Result: **54 passed in 14.76 seconds**, process exit 0; measured wall duration 15.139 seconds. All collected tabulated disk tests and the specified independent-disk, planar assembly, descriptor output and fractional disk 3D regressions passed. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc225-2026-12-17_122143+0200`

- `pytest.log` SHA-256: `71b728977b5cea8783416df01691a95e7f3451d0ccd976aeeb5f60d180cdb31b`
- `command.json` SHA-256: `a6edaf4cf4f063fbb1d89fcbe4e91b41fb1fff757a7140a2c8b1bc2c3c737404`

The command record contains exact argv, working directory, environment, exit code and measured duration. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
