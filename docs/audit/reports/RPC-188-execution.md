# RPC-188 execution report

**Outcome: PARTIAL.** The focused regression command exited 0 with 199 passed in 20.31 s; RPC-188 expected 229 cases (220 previously verified plus nine new). No test failed, but the expected collection count was not met. The one authorized standalone benchmark was still completed because pytest exited successfully. No test or benchmark was rerun.

## Execution identity

- Candidate: `17d7461544e7949cfbec5ae439158c6de1aeb9ea`; detached registered audit worktree, exact candidate import origin.
- Interpreter: `/usr/bin/python3` 3.10.12; NumPy 2.2.6, SciPy 1.14.1, pytest 9.2.0.
- Simulation code digest: `1f4bc5ed2fa20593dd6df6e2ada8860efc25c49cd01c4eef188b677fc3ccaf80`.
- Regression: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<audit-worktree>/software/src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_*.py --ignore=software/tests/test_microphysics_local_action_benchmark.py`; exit 0, monotonic elapsed 20.755 s, 199 passed.
- Benchmark: `/usr/bin/python3 -B -m software.benchmarks.local_deposition_action --repeats 9 --calls 20 --output <evidence>/benchmark.json`; exit 0, monotonic elapsed 32.870 s.
- A first environment lookup attempted the wrong digest module path and raised `ModuleNotFoundError`; the correct module was identified from the candidate and validated before the run. No source was changed.

## Benchmark verification and comparison

All 16 configurations, five methods, nine batches of 20 calls, 720 batches total, 96 numerical equivalence checks and finite-value checks passed. Candidate commit and import metadata matched exactly. All configuration digests and case keys matched the RPC-187 baseline; dimensions, states, fluxes, spacings, node/source counts and recorded environment fields matched. Baseline JSON SHA-256 verified as `7db254ae8b8fa6c39694095bab20f310fc05d53bff20d402891403c78793bc8c`.

Median of per-case medians, ns/call (RPC-187 → RPC-188): native current 3,582,305 → 3,267,130; native pair 4,587,260 → 3,964,309; action current 667,890 → 428,121; action pair 1,575,738 → 713,464; diagnostic pair 4,698,774 → 3,399,402. Per-case new/old action ratios: current 0.420–0.834 (median 0.635), pair 0.339–0.623 (median 0.457). Native/action ratios across cases: current median 5.768 → 7.933 (ranges 0.319–8.902 → 0.368–11.793); pair median 3.099 → 5.635 (ranges 0.295–4.158 → 0.496–7.360). Ratios above 1 mean native took longer.

Incremental tracemalloc peaks (bytes, old → new): native current 7,944–105,784 → 7,944–105,966; native pair 8,112–105,819 → 8,112–105,966; action current 7,670–18,718 → 5,008–14,784; action pair 9,277–24,213 → 6,346–20,224; diagnostic pair 25,302–75,808 → 24,670–75,863. Binding setup old → new: 2D 2 mm / 49 nodes 40.272 → 27.423 ms; 2D 1 mm / 63 nodes 2.024 → 2.312 ms; 3D 2 mm / 140 nodes 1.793 → 1.401 ms; 3D 1 mm / 343 nodes 3.040 → 1.677 ms.

The host, software versions and thread settings matched the baseline, but available memory before execution differed (about 2.5 GiB now versus 2.2 GiB at baseline), so timing comparisons remain host-state-sensitive. This is a local synthetic planar benchmark with no time advancement. Allocation figures are incremental tracemalloc peaks, not RSS. No timing threshold was applied.

## Evidence and hashes

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc188-2026-12-16_14-27-51`.

- `pytest.log` SHA-256 `6c664577d8eb9b330e528e01288e4ee886e69117efa2e4169c2f08ff525b9454`
- `pytest-status.txt` SHA-256 `2cffc1db47ad34fdbe4d41bd6a0a9a90e68797ebd70e89b3608fe1ce485a2f0c`
- `benchmark.json` SHA-256 `880c853a874187f0fe0633c8dc407f8c37fd179ab2307b0706eae1158b42a9fb`
- `benchmark.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty; benchmark writes JSON to the specified output)
- `benchmark-status.txt` SHA-256 `11baab6e162437c90df7f03fb6c34cc488738bc33ebb957d09da981258a4a640`
- `comparison-summary.json` SHA-256 `8eb756960bcaff2a15fb226b722c550d2b40c36741770362a990b83db3456233`
