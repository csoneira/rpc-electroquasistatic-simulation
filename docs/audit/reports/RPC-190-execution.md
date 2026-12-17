# RPC-190 execution report

**Outcome: EXECUTED.** The committed coverage driver ran once on the exact candidate and exited 0 in 4.465 s monotonic elapsed. It verified prior evidence, exact import/digest, explicit collection counts and node sets, ran only the two omitted test modules, summarized retained benchmark JSON, and confirmed the audit worktree remained clean.

## Coverage

- Prior explicit microphysics manifest: 199 nodes, including exactly one excluded benchmark node; prior non-benchmark count 198.
- Complete selected manifest: 229 non-benchmark nodes. Difference from prior manifest was exactly 31 nodes: 14 from `test_kernel_projection.py`, 17 from `test_physical_kernel.py`. The only removed node was the single benchmark test. No other node disappeared.
- Executed only `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_kernel_projection.py software/tests/test_physical_kernel.py`: **31 passed**, no skips/failures, 0.51 s.
- Combined acceptance coverage is 198 previously passing non-benchmark cases plus 31 newly passing cases = 229. No benchmark was rerun.

## Candidate and environment

- Numerical candidate: `17d7461544e7949cfbec5ae439158c6de1aeb9ea`; detached registered audit worktree, clean before and after.
- Control head during execution: `d3f5b683032b8b69a4ed30a9788347da653d11db`; protected source, tests, benchmarks, configs and project metadata matched candidate.
- Interpreter `/usr/bin/python3` 3.10.12; import origin and simulation digest checked by the driver. Digest: `1f4bc5ed2fa20593dd6df6e2ada8860efc25c49cd01c4eef188b677fc3ccaf80`.
- RPC-188 prior pytest and benchmark hashes were verified by the driver against the packet.

## Retained benchmark summary (no rerun)

The driver matched all 16 old/new cases by dimension, state, flux, spacing, node/source counts and configuration digest. Median of per-case medians, ns/call, RPC-187 → RPC-188: action current 667,890 → 428,121; action pair 1,575,738 → 713,464. Every action case improved (new/old ratios 0.420–0.834 current; 0.339–0.623 pair). Native/action ratios indicate native time divided by action time: in ordinary 3D, current ratios were 0.319–0.507 old and 0.368–0.475 new; pair ratios were 0.295–0.406 old and 0.496–0.714 new. Thus native remained faster than modular action in each ordinary 3D case; the action optimization does not support replacing that path indiscriminately. In 2D ordinary and split cases, and 3D split cases, the retained new ratios show larger native/action ratios than old, while action medians improved.

Incremental tracemalloc peaks, bytes, old → new: action current 7,670–18,718 → 5,008–14,784; action pair 9,277–24,213 → 6,346–20,224. These are traced allocation peaks, not RSS. Binding setup old → new: 2D 2 mm / 49 nodes 40.272 → 27.423 ms; 2D 1 mm / 63 nodes 2.024 → 2.312 ms; 3D 2 mm / 140 nodes 1.793 → 1.401 ms; 3D 1 mm / 343 nodes 3.040 → 1.677 ms. This is retained local synthetic planar evidence only; no trajectory, campaign or full solver speedup claim.

## Evidence and hashes

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc190-2026-12-16_15-52-50`.

- `rpc190_coverage.py`: `7ee4e155b713fe174503e3bc05777351612cc87fd4ea3fe67b155e98d6852300`
- `driver.log`: `cbb1be4d4f6676443df089a14a86042221336a81772f20bb859f0e2e363df164`
- `driver-status.json`: `6c06628d053e5340837a7c440c4f327389c6514b73ba9234e48af4032e24c881`
- `prior-collection.log`: `a2775779a159ec9e1d5609d2f5f8e0d43b2d96fe060060785ceae589212caa81`
- `prior-collection-status.json`: `a9662395b678cb2d0e6f552bdf76adc1535ef7f024974c0c50042470ac89c261`
- `complete-collection.log`: `f23633f61b9754bfbf5bc2dcd2c04734ddc8ef1d60efcf12db8de26439dd92c1`
- `complete-collection-status.json`: `6d7d9709ecfed62ce9668c4b599b05c71acf9320a905cca15705fe92204675a3`
- `pytest.log`: `69a6189c48734d0c9cf7438baa4466818a96d0621e13d0ad47927cf54e8780d0`
- `pytest-status.json`: `5a7be2b3b8062368c0d66fecd87d37eba9fde0b4237303023a997c40332e7933`
- `coverage.json`: `11a3af42685f16eaeeaa8d5b2afac5d3f293fbbd77096316c21060b9b0113590`
- `retained-benchmark-summary.json`: `424210cfc6520d28e4fa61f1bac82f4e828676e23eb379355a57798460e065eb`
