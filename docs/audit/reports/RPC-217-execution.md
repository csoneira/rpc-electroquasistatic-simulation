# RPC-217 execution report

Status: EXECUTED
Candidate: `d3588e413e296486d19d0a92a3d6da0887e01520`
Packet base: `b27f0d5f5661b169b4602d4c300990a9ebda1c0b`
Remote `develop` before report publication: `d3588e413e296486d19d0a92a3d6da0887e01520`
Simulation code digest: `ccddf674d5e9844fbb65b628c02982b41576a712fcba06bac2f968f92ed31298`

## Preflight and execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The diff contained only the authorized assembly-signature correction and coordination files.

Signature preflight passed:
- `assemble_planar_profiles(..., disk_node_mask_rectangles=None)`
- `planar_gap_support(domain, gap_id, *, disk_node_mask_rectangles=None)`
- `represented_delta_gap_support(domain, gap_id, *, fractional_strip=False, node_mask_intervals=None)`

Ran the original 73-case RPC-216 command once, with the packet environment and pytest plugin autoload disabled. Result: **73 passed in 23.02 seconds**, process exit 0; measured wall duration 23.471 seconds. All 50 previously failing cases and all nine 3D disk cases passed. No retry, repair or extra test command was used.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc217-2026-12-17_103159+0200`

- `pytest.log` SHA-256: `8437644cab5d6f5f576eef4b015eabc473118443865768aafa773d39644297c6`
- `command.json` SHA-256: `c734c1e65d346cf55f3458f006cef0c28da1e5318f9cb3e0134dd9d018ef1b36`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
