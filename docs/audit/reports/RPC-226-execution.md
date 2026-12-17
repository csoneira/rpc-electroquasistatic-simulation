# RPC-226 execution report

Status: BLOCKED
Candidate: `37829dad7c83b8644ea4d11c1306008f50acf0f9`
Packet base: `12e81bc14a6fad1d59d1a46f0b0a559bddf9a1ca`
Remote `develop` before report publication: `37829dad7c83b8644ea4d11c1306008f50acf0f9`

## Preflight

Used the registered detached audit worktree at `/home/csoneira/.local/state/rpc-eqs/audit-worktree`. It was clean, including ignored files, before switching from the previous candidate to exact `origin/develop`; it remained clean. The principal checkout was unchanged. Candidate parent matches the packet. Interpreter was `/usr/bin/python3` 3.10.12; NumPy 2.2.6, SciPy 1.14.1, pytest 9.2.0. Package metadata is 0.4.0, and the timing-log import resolved inside the designated worktree.

The packet requires simulation code digest `8d704b03099d43440236562e47afc88e18ac9ea002abaa21f26f20acb31549fa`. The exact candidate returned `bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a`. Because the digest does not match, the packet directs BLOCKED before execution. The full `software/tests` pytest command was not invoked; there are no suite counts, failures, or runtime to report. No source, tests, metadata, or references were changed.

## Evidence

External evidence: `/home/csoneira/rpc-eqs-audit-artifacts/rpc226-2026-12-17_103043Z/preflight.json`

- `preflight.json` SHA-256: `7897abdff404161ee8bd99bb6b2c3fd8633f8fa47ced63388e57963cfadde6b8`

No CI, reference regeneration, repair, or promotion was performed. ChatGPT owns reconciliation of the packet's expected digest against the reviewed RPC-225 digest and this candidate's measured digest before any replacement diagnostic is authorized.
