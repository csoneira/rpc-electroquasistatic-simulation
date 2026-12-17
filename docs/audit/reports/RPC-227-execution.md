# RPC-227 execution report

Status: PARTIAL
Candidate: `8a90f61230e7f2e731463ea848e8da9bcbe9f1df`
Packet base: `b7573e6324a61e8d00f9a8e458ea0c0cb73e87dc`
Remote `develop` before report publication: `8a90f61230e7f2e731463ea848e8da9bcbe9f1df`
Verified simulation input digest: `bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a`

## Digest reconciliation

The packet's read-only preflight completed with exit 0 in 0.775 seconds. All ten checks passed. It independently calculated the digest from Git blob bytes and found it matched both explicit-root and default digest calculations, reproducing RPC-226's `bb810e7d…b29622a`. The frozen RPC-225 candidate, the blocked RPC-226 candidate, and this candidate have the same 109 selected Git inputs (1,206,856 bytes); worktree bytes exactly matched Git, with no extra or missing inputs. Resource root and import origin resolved to the registered detached worktree. This did not reproduce the `8d704b03…b31549fa` digest recorded by the RPC-225 report; that historical value remains unexplained and was not edited.

## Full regression

With the preflight certified, ran the packet's complete `software/tests` command once using `/usr/bin/python3` 3.10.12, NumPy 2.2.6, SciPy 1.14.1 and pytest 9.2.0. Result: **1,295 passed, 1 failed, 5 warnings**, process exit 1; pytest duration 196.97 seconds and measured wall duration 197.805 seconds. No retry or additional test was run.

The sole failing node is `software/tests/test_example_reference.py::test_example_reference_analysis_is_portable_and_read_only`. Its relocated Example 01 analysis raises `RuntimeError: simulation input digest differs from the producing run; use the producing revision or explicitly allow reinterpretation`. This is the explicit Example 01 provenance disposition: regression failed on the stored producer digest; no reference regeneration or reinterpretation was attempted. The five warnings were one Matplotlib Axes3D availability warning and four charge-closure endpoint-extension warnings. No other failure or error was reported.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc227-2026-12-17_123853+0200`

- `preflight.json` SHA-256: `38fe378dcc28654ecbc90ce2f82899b524a302cb027077725ff9c5287d70c8d1`
- `preflight.stderr` SHA-256 (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- preflight `command.json` SHA-256: `3ea3b9a5e4c8b12c0d5a9d258c4d0a7d4d3065d5a47b3360f0c3319c3e2e371e`
- `pytest.log` SHA-256: `fe8668e9e6d3b6befc1fdf40621a42a3a83b896a9966b31f5c48903ddd9e535d`
- `pytest-command.json` SHA-256: `27b8d2caf277e7f1dedac8da0ca204598b43e7570142967d7953cccb46434f24`

No CI, repair, metadata change, reference regeneration, promotion, or scientific campaign was performed. ChatGPT owns classification of the reference provenance failure before any next gate.
