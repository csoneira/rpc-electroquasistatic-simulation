# RPC-199 execution report

**Outcome: EXECUTED.** The baseline validation, one benchmark run and offline comparison all exited 0 (0.101 s, 23.134 s, and 0.089 s monotonic elapsed). Eight matched cases completed 640 timed calls, 80 current/Jacobian checks and 16 species comparisons. Numerical outputs matched the retained evidence and all checks passed.

## Identity and comparability

- Exact candidate: `a494f5cbc6238183b9e5afcf98e4fd3c847dba57`, parent `017cfc8859162b2176988eec3c564de2caa33b64`, detached in the registered audit worktree.
- Numerical code digest: `bd970ad126c207bafd3cfb0a68e8bfb4af4951354eb34e7ec3a481419af8d6fe`, as required. Import origin is the candidate worktree.
- Python 3.10.12, NumPy 2.2.6, SciPy 1.14.1; host `manzanita`, Intel Core i5-7200U @ 2.50 GHz, four logical CPUs; OMP/OpenBLAS/MKL each fixed to one thread. All recorded comparison fields matched (schema, software/platform, CPU, threads, workload, allocation metric, scope and output contract).
- Available memory before this run was about 2.2 GiB versus about 2.4 GiB at RPC-197; swap was nearly full in both observations. This host-state difference can affect timings. No timing threshold was applied.
- The retained RPC-197 baseline passed its pinned SHA-256 `ed8253c0357c1c006f70961a4c109c51293900d7a5e003ab28c78c36ea33c848` validation before the benchmark. Baseline/new comparison matched all eight case keys and configuration digests. Both runs use synthetic fixed trials on unobstructed single-gap native 3D meshes (1/2 mm), ordinary/split states, active/zero flux, and current/current-plus-Jacobian outputs. No simulation advanced.

## Structured path old/new comparison

Median of the eight per-case medians, ms/call:

| Output | RPC-197 | RPC-199 | Paired per-case old/new factor (min / median / max) |
|---|---:|---:|---:|
| Structured current | 11.069 | 2.893 | 2.869 / 3.708 / 4.823 |
| Structured current + Jacobian | 12.220 | 3.322 | 2.846 / 3.571 / 4.540 |

These paired factors are the median of each case's old/new ratio; they are not the ratio of aggregate medians.

## RPC-199 per-case ratios

Each entry is min / median / max across the eight cases. Ratios compare per-case times.

| Output | Full / structured | Structured / direct | Full / direct | Native / direct |
|---|---:|---:|---:|---:|
| Current | 9.348 / 24.626 / 48.778 | 4.279 / 5.510 / 6.421 | 60.024 / 116.317 / 293.245 | 0.397 / 4.290 / 11.960 |
| Current + Jacobian | 8.338 / 22.268 / 39.392 | 2.704 / 4.170 / 5.623 | 28.544 / 89.482 / 221.510 | 0.357 / 3.017 / 9.037 |

Per-case paired old/new factors for the unchanged paths (min / median / max): native current 0.472 / 0.938 / 1.058; native pair 0.516 / 0.862 / 1.154; full current 0.542 / 0.878 / 1.072; full pair 0.724 / 0.857 / 1.012; direct current 0.668 / 0.857 / 1.578; direct pair 0.552 / 0.918 / 1.503. A factor below 1 means the new timing was slower for that old/new ratio. Full and structured retain extra diagnostic objects; their timing includes F snapshot and A accounting. Direct includes its public mode wrapper.

## Allocation and setup

Incremental tracemalloc peaks in bytes, reported as min / median / max across cases, old → new:

- Native current: 7,944 / 28,016 / 105,907 → 7,944 / 28,010 / 105,973.
- Native pair: 8,112 / 32,148 / 105,844 → 8,112 / 32,360 / 106,032.
- Full current: 56,578 / 80,460 / 107,864 → 53,923 / 77,052 / 99,616.
- Full pair: 57,221 / 80,370 / 107,927 → 53,980 / 75,726 / 99,410.
- Structured current: 47,923 / 69,322 / 98,098 → 24,859 / 36,730 / 50,276.
- Structured pair: 47,772 / 69,258 / 94,647 → 24,963 / 36,730 / 50,276.
- Direct current: 8,232 / 11,596 / 14,960 → 8,232 / 11,566 / 14,960.
- Direct pair: 10,227 / 14,948 / 20,632 → 10,286 / 14,918 / 20,632.

Joint binding setup, old → new: 2 mm / 140 nodes / 20 sources 21.210 → 30.320 ms; 1 mm / 343 nodes / 49 sources 7.555 → 9.991 ms. Traced allocation is not RSS. Results are a small local synthetic benchmark, not an end-to-end solver speed claim.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc199-2026-12-16_17-27-37`.

- Retained baseline JSON SHA-256: `ed8253c0357c1c006f70961a4c109c51293900d7a5e003ab28c78c36ea33c848`
- `baseline-check.log`: `5ffdf9251f7450e4d52eb38fc109b17da7cf58d82c71261bf4da07f9fe1acbe4`
- `baseline-check-status.json`: `1cf5e2ad0a1535869430254c97ac0ffb478c3cc2ca686902e896727031f677b4`
- `benchmark.json`: `256614bfe7781141877ca52b9f76376b1b8be9b81a70174e5daf254c7d8a89c1`
- `benchmark.log`: `1a0a0a8d81781be53c612bdc16a043485bbdfc32698cb8ac59e9d3d6b9404748`
- `benchmark-status.json`: `94d12f1d7b353aa31765893b68fef6d0f47134c63a355ec3259d2d3d3d64e542`
- `comparison.json`: `1d0e134d74ea4e636db0060469c79cc0e75aa42b917e0d7ff73cbcba73e693a5`
- `comparison.log`: `ae5d98ee49cfd2ce91bb1fdafd4bc0827e6cd4e94a66359e1e762f192ee70559`
- `comparison-status.json`: `0b4ed1d9503dd1596d2682b3e24b62cfff2ab8a64cfd06bfc9aed6340f02c4ae`
- `sequence-status.json`: `f8e9764a69006d0822f00fb1214f1c45a2ccfde27f37114c5a559fc0170398ca`
- `run_sequence.py`: `4f04cb862e6c9e132f89a2faf512de9a0006b536ae450748e2df4ee3519ece3d`
