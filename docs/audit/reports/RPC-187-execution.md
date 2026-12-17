# RPC-187 execution — local deposition action benchmark

Status: EXECUTED. The one authorized local benchmark completed successfully in 48.0365 s (monotonic elapsed), exit 0.

## Provenance and environment

- Candidate: `85eb0acffc7c89f717e9ae480e0e853a78a81e10`; tree `64eb0a814e857fba4d7f29f60dc07058ca45cfd`.
- `simulation_code_digest()`: `9ea765ceda37cbd9702908a1ef2f6b046ed106b0c5846af54b179e8b31cd2c38`.
- Interpreter `/usr/bin/python3` 3.10.12; NumPy 2.2.6; SciPy 1.14.1; pytest 9.2.0. Imported `mrpc_sim` from the exact audit worktree candidate. An initial digest lookup used an incorrect module path and raised `ModuleNotFoundError`; source search identified `mrpc_sim.storage.timing_log`, after which the import and digest check passed. This was a preflight lookup only; it did not run the benchmark.
- Host `manzanita`, Intel Core i5-7200U at 2.50 GHz, four logical CPUs. Pre-run memory snapshot: 7.6 GiB total and 2.2 GiB available. Thread counts were fixed at one for OMP, OpenBLAS and MKL.
- Benchmark scope: planar native models and synthetic trials; no time advancement. Allocation metric is incremental `tracemalloc` peak, not RSS.

## Coverage and checks

The report contains 16 cases covering 2D/3D, ordinary/split state, both configured HV/flux combinations, and 1 mm/2 mm mesh spacing. Each case measured five methods with nine batches of 20 calls each: 720 timing batches total. All 96 declared numerical equivalence checks passed, and all timing/allocation measurements were finite. Three configuration digests were represented. Candidate import origin and commit matched the report metadata.

For the ratio columns below, values are median native time divided by median action time; values above 1 mean native took longer in this benchmark.

| Dimension | State | HV scale | Flux scale | Spacing (mm) | Nodes | Native/action current | Native/action pair | Diagnostic/action pair |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2D | ordinary | 0.50 | 0.25 | 2 | 49 | 5.506 | 3.163 | 3.108 |
| 2D | ordinary | 0.75 | 0 | 2 | 49 | 6.070 | 2.854 | 3.347 |
| 2D | split | 0.50 | 0.25 | 2 | 49 | 6.396 | 3.422 | 3.260 |
| 2D | split | 0.75 | 0 | 2 | 49 | 5.702 | 4.024 | 3.462 |
| 2D | ordinary | 0.50 | 0.25 | 1 | 63 | 5.881 | 3.026 | 3.014 |
| 2D | ordinary | 0.75 | 0 | 1 | 63 | 5.834 | 3.904 | 2.949 |
| 2D | split | 0.50 | 0.25 | 1 | 63 | 5.490 | 3.034 | 2.734 |
| 2D | split | 0.75 | 0 | 1 | 63 | 4.965 | 3.026 | 3.191 |
| 3D | ordinary | 0.50 | 0.25 | 2 | 140 | 0.507 | 0.406 | 3.620 |
| 3D | ordinary | 0.75 | 0 | 2 | 140 | 0.340 | 0.345 | 3.456 |
| 3D | split | 0.50 | 0.25 | 2 | 140 | 7.862 | 3.328 | 2.743 |
| 3D | split | 0.75 | 0 | 2 | 140 | 6.072 | 3.193 | 2.734 |
| 3D | ordinary | 0.50 | 0.25 | 1 | 343 | 0.404 | 0.359 | 3.473 |
| 3D | ordinary | 0.75 | 0 | 1 | 343 | 0.319 | 0.295 | 3.964 |
| 3D | split | 0.50 | 0.25 | 1 | 343 | 7.917 | 4.158 | 2.968 |
| 3D | split | 0.75 | 0 | 1 | 343 | 8.902 | 3.807 | 2.847 |

## Timing, allocation and setup summaries

Ranges below span the 144 measured batches per method and the 16 case-level traced peaks. Timing is ns/call; allocation is bytes.

| Method | Batch mean range (ns/call) | Incremental traced peak range (bytes) |
|---|---:|---:|
| Native current | 160,886–11,641,059 | 7,944–105,784 |
| Native pair | 303,178–11,463,372 | 8,112–105,819 |
| Action current | 495,533–1,821,262 | 7,670–18,718 |
| Action pair | 1,061,512–3,136,990 | 9,277–24,213 |
| Diagnostic pair | 3,500,718–9,623,797 | 25,302–75,808 |

Binding setup costs (ns) by dimension/mesh were: 2D, 2 mm, 49 nodes: 40,271,823; 2D, 1 mm, 63 nodes: 2,023,757; 3D, 2 mm, 140 nodes: 1,793,410; 3D, 1 mm, 343 nodes: 3,039,765. The setup cost is separate from per-call timing. The ordinary 3D baseline was faster than the action kernel in these cases, while the split 3D and all 2D native paths were slower; these local ratios are descriptive and hardware-specific.

## Command and evidence

Executed once from the audit worktree root with `/usr/bin/python3 -B -m software.benchmarks.local_deposition_action --repeats 9 --calls 20 --output /home/csoneira/rpc-eqs-audit-artifacts/rpc187-2026-12-16_13-39-46/benchmark.json`; exit 0. Full environment set `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH` to candidate `software/src`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `MPLBACKEND=Agg`, and OMP/OpenBLAS/MKL thread counts 1.

Raw evidence remains outside Git:

- `benchmark.json`, SHA-256 `7db254ae8b8fa6c39694095bab20f310fc05d53bff20d402891403c78793bc8c`.
- `benchmark.log`, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty; output is in JSON).
- `run-status.txt`, SHA-256 `93ed3ebf61395893ac3457211c24a4de15101310fdae0d165ecb4893ef09ed17`.
- `validation-summary.json`, SHA-256 `2ff5c706f3194382bc67c960023f189ed67932ca37544d425ee4ffa3ec3b1a11`.
- `preflight.txt`, SHA-256 `22daa819003877d62ed273ed2f7948d8012b44c24095d809a0a53ef537c9fa58` (includes the corrected digest import and initial wrong-path lookup).
- Evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc187-2026-12-16_13-39-46`.

The audit worktree remained at the pinned detached candidate and clean including ignored/untracked files. Principal checkout, refs, stashes and files were preserved. Remote develop remained at `c2fb565ee03cee97d7ba8d4427a8d4f7937697e9` after execution. No test suite, hosted workflow, installation, simulation, source edit or branch promotion was performed. No RSS measurement is claimed.
