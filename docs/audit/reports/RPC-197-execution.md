# RPC-197 execution report

**Outcome: EXECUTED.** The one standalone benchmark exited 0 in 21.703 s monotonic elapsed. It verified eight finite cases, all equivalence checks, 16 species-kernel checks, and completed 640 timed evaluations (eight methods × five batches × two calls). No simulation advanced and no timing threshold was applied.

## Candidate, environment and procedure

- Exact candidate: `8a4b38909be101e50d468dcd2db92b637c612362`, parent `2481893135c56cb7ad23cc2cf41611ac00b5ceac`; detached registered audit worktree.
- Numerical implementation digest: `1d8d9fdb0a2a5d643533c872a961371b6c35bcee441e4de132af1d136c0cf033` (unchanged from the verified three-path candidate); benchmark metadata names exact candidate and import origin.
- `/usr/bin/python3` 3.10.12, NumPy 2.2.6, SciPy 1.14.1; Linux 6.8 x86_64; host `manzanita`, Intel Core i5-7200U @ 2.50 GHz, four logical CPUs. Available memory before run: about 2.4 GiB; swap nearly full (about 17 MiB free).
- OMP/OpenBLAS/MKL threads each set to 1. Benchmark command: `/usr/bin/python3 -B -m software.benchmarks.delta_execution --repeats 5 --calls 2 --output <evidence>/benchmark.json`; exit 0. Eight matched unobstructed single-gap 3D cases, 1/2 mm meshes, ordinary/split state and active/zero flux. Synthetic fixed trials; no advance.
- All 80 current/Jacobian equivalence checks were within their recorded limits; all 16 species-kernel comparisons had zero recorded absolute error. All JSON numerical values were finite. Eight methods per case: native, full explicit, structured sparse diagonal K, and direct, each current-only and current/Jacobian pair.

## Per-case median time and ratios

Times are ms/call, ordered **full / structured / direct / native**. Ratios are time ratios in the same order: full/structured, structured/direct, full/direct, native/direct.

| Mesh | State, flux | Nodes / sources | Current times | Current ratios | Pair times | Pair ratios |
|---|---|---:|---:|---:|---:|---:|
| 2 mm | ordinary, 0.25 | 140 / 20 | 25.834 / 10.388 / 0.426 / 0.199 | 2.49 / 24.40 / 60.68 / 0.47 | 28.584 / 11.881 / 0.739 / 0.503 | 2.41 / 16.08 / 38.68 / 0.68 |
| 2 mm | ordinary, 0 | 140 / 20 | 22.864 / 9.677 / 0.421 / 0.192 | 2.36 / 22.99 / 54.33 / 0.46 | 23.992 / 10.517 / 0.596 / 0.296 | 2.28 / 17.66 / 40.29 / 0.50 |
| 2 mm | split, 0.25 | 140 / 20 | 33.367 / 10.580 / 0.440 / 4.110 | 3.15 / 24.04 / 75.80 / 9.34 | 30.315 / 10.855 / 0.711 / 3.889 | 2.79 / 15.27 / 42.65 / 5.47 |
| 2 mm | split, 0 | 140 / 20 | 34.455 / 11.951 / 0.535 / 4.765 | 2.88 / 22.35 / 64.43 / 8.91 | 33.721 / 13.909 / 0.786 / 4.599 | 2.42 / 17.71 / 42.92 / 5.85 |
| 1 mm | ordinary, 0.25 | 343 / 49 | 97.727 / 11.264 / 0.445 / 0.189 | 8.68 / 25.30 / 219.54 / 0.42 | 93.940 / 12.559 / 0.734 / 0.514 | 7.48 / 17.10 / 127.90 / 0.70 |
| 1 mm | ordinary, 0 | 343 / 49 | 94.345 / 11.727 / 0.687 / 0.205 | 8.04 / 17.07 / 137.30 / 0.30 | 95.464 / 12.991 / 0.802 / 0.311 | 7.35 / 16.19 / 118.97 / 0.39 |
| 1 mm | split, 0.25 | 343 / 49 | 136.167 / 10.875 / 0.440 / 4.968 | 12.52 / 24.69 / 309.14 / 11.28 | 128.624 / 11.715 / 0.616 / 5.528 | 10.98 / 19.03 / 208.96 / 8.98 |
| 1 mm | split, 0 | 343 / 49 | 137.824 / 12.105 / 0.698 / 5.576 | 11.39 / 17.33 / 197.33 / 7.98 | 137.783 / 12.578 / 0.924 / 5.470 | 10.95 / 13.61 / 149.11 / 5.92 |

Full and structured modes retain additional diagnostic objects; their timings include that construction and validation. Direct timings include the public mode wrapper. Native/direct ratios below 1 mean native took less time. These are local synthetic fixed-trial measurements, not end-to-end solver speed claims.

## Ranges and setup

Across the eight cases, per-call median ranges / raw batch min-to-max ranges / incremental tracemalloc peak ranges (bytes):

- Native current: 0.189–5.576 ms / 0.187–6.823 ms / 7,944–105,907 B.
- Native pair: 0.296–5.528 ms / 0.291–7.804 ms / 8,112–105,844 B.
- Full current: 22.864–137.824 ms / 22.612–144.808 ms / 56,578–107,864 B.
- Full pair: 23.992–137.783 ms / 22.482–148.234 ms / 57,221–107,927 B.
- Structured current: 9.677–12.105 ms / 8.922–13.697 ms / 47,923–98,098 B.
- Structured pair: 10.517–13.909 ms / 9.445–16.671 ms / 47,772–94,647 B.
- Direct current: 0.421–0.698 ms / 0.410–0.938 ms / 8,232–14,960 B.
- Direct pair: 0.596–0.924 ms / 0.580–1.229 ms / 10,227–20,632 B.

Joint binding setup: 2 mm mesh, 140 nodes/100 free/20 sources: 21.210 ms; 1 mm mesh, 343 nodes/245 free/49 sources: 7.555 ms. Traced allocation peaks are not RSS. Memory pressure and host state can affect timings; these results establish a local baseline only.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc197-2026-12-16_17-10-13`.

- `benchmark.json` SHA-256 `ed8253c0357c1c006f70961a4c109c51293900d7a5e003ab28c78c36ea33c848`
- `benchmark.log` SHA-256 `1e8cf81397cc45411924a42b2de1ef8fb447d0288d545e833eef65dec8ecc829`
- `benchmark-status.json` SHA-256 `939c0e46f0f2103c698f727ee582a177a5a6cc552cb96bb555685784488faa85`
- `run_once.py` SHA-256 `1d9ec93b796e8919c2facbf96ebc52208616a308069909e15719e040c4bd6eaa`
