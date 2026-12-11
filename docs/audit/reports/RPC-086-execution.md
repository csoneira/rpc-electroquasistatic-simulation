# RPC-086 execution report

Date: 2026-12-11. Status: **EXECUTED**. Scope was limited to the authorized production-reliability diagnostics. No source, test, production configuration, scientific input, result, tag or stash was modified. No production simulation was run.

## Checkpoint and environment

- Starting principal `main`: `dab50513dfd4666be445157fffab4b8f3d154429`. After `git fetch origin`, local `main` and `origin/main` agreed at this commit; the only pre-existing local item was the untracked RPC-085 interaction archive. Relative to the audited baseline below, the nine intervening paths were documentation/README only. The principal checkout had no tracked modifications.
- Tested source checkpoint: `62597cdb9077bc7b674c827ba0bf9c24ae30ea2e`; simulation input digest: `5a4b6c91588bc1365a3b94d15f9a1e10bd321736c6eca2fa3bcdc8460203522e`. The reusable detached worktree was `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, registered at this exact baseline, with no tracked or untracked changes. Ignored files were only Python bytecode and `.pytest_cache`.
- Two registered worktrees remained: the principal checkout and the reusable audit worktree. Two stashes and five tags were preserved. RPC-084 and RPC-085 external evidence checksum manifests verified before execution. No new worktree or directory under `~/REPOSITORIES` was created.
- Actual-process preflight: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3; modules imported from the audit worktree using absolute `PYTHONPATH`; config and data roots resolved inside that worktree; `MPLBACKEND=Agg`; OpenBLAS/OMP/MKL each one thread; digest matched the accepted value. Details: external `preflight.log`.
- Existing CI: baseline run [48778355626](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48778355626) passed on the tested SHA. At handover preparation the current documentation-only `main` run [48779925660](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48779925660) also passed. PR #36 remains merged at `9d07f5eb462bdb222eab6cacfc424b5ffd964207`.
- Post-push CI for documentation handover `eb70bf59a95b0f09e03778e7c918b718566b6778`: [run 48784099638](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48784099638) completed successfully, 630 passed and 4 known warnings in 46.95 s. The external `handover-ci.log` retains its workflow output.

## Executed commands and regression evidence

The audit ran from the reusable worktree with the pre-existing principal `.venv/bin/python`, explicit worktree `PYTHONPATH`, `MPLBACKEND=Agg`, and single-thread numerical-library environment variables. Key commands and outcomes:

```text
git switch --detach 62597cdb9077bc7b674c827ba0bf9c24ae30ea2e
env PYTHONPATH="$PWD/software/src" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 /home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python software/tests/plan_input_snapshot.py "$PWD"
# exit 0; 2,998,205 bytes; SHA-256 542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7

env PYTHONPATH="$PWD/software/src" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 timeout 600 /home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python -m pytest -q software/tests
# exit 0; 630 passed, 4 known ChargeClosureDomainWarning warnings, 119.62 s
```

Probe entrypoints and argument contracts are retained as `p01_p02_p03_harness.py` (`ROOT`, `ART`), `p04_p05_p06_p08_p09_harness.py` (`ROOT`, `ART`), `p07_p08_p09_probe.py` (`ART`, `ROOT`), `p12_memory_probe.py`, `p13_p15_probe.py`, and `p16_probe.py`. Their individual `.exit` files and outputs are retained beside them. The initial shell command strings for P01–P03 and P04–P06 were not captured at launch; the scripts, exact fixture paths, full P06 assertion traceback and resulting files are retained, so those invocations can be reconstructed but are not represented here as an exact terminal transcript. Later probe and packaging commands used the absolute existing `.venv/bin/python` and the explicit environment described above.

The current plan snapshot is byte-identical to retained RPC-084 `plan_after.log`: 29 proposals, 545 experiments (337 2D and 208 3D). No separate `py_compile` was run because no Python source was modified. The complete pytest suite was run once; no retry or warning suppression was used.

## P01–P16 dispositions

All fixtures, scripts, logs, exit codes and machine-readable outcomes are retained outside the repository in `/home/csoneira/rpc-eqs-audit-artifacts/rpc086-62597cdb9077bc7b674c827ba0bf9c24ae30ea2e/`. Unless stated otherwise, these are bounded disposable fixtures, not production data.

| ID | Outcome and disposition |
| --- | --- |
| P01 | **Confirmed wrong completed-run reuse.** Two real tiny runs shared point ID and physical fingerprint but used 0.001 s and 0.002 s stops. Replacing the target’s valid point payload with the source payload then resuming returned `reused=true`; the target region was marked completed at 0.002 s while its point ended at 0.001 s after one step. High-priority execution identity defect. |
| P02 | **Confirmed declared/effective numerical identity divergence.** Changing actual `dt_initial/min/max` from 0.001 to 0.0005 while retaining the same declared `ProposalPlan.numerical_policy` produced four fresh steps versus two under the original configuration. The matching region resume accepted the original point as reusable and completed. High-priority wrong numerical result acceptance. |
| P03 | **Confirmed wrong campaign member accepted.** A valid 1.0 Hz/cm² point was copied into a completed same-ID 2.0 Hz/cm² target. Eager and streaming region readers and common derived analysis accepted it; target and loaded physical fingerprints differed, and the derived point retained the source fingerprint. High-priority analysis membership/provenance defect. |
| P04 | **Partial synthetic reproduction.** A real tiny checkpoint’s axes were shifted by 1e-5 m and 2e-5 m without changing shapes; payload checksums were recalculated. The checkpoint loader accepted it and the driver returned from resume. The fixture did not represent a solution generated on a second real mesh, and the resulting completion status was not captured before a later P06 assertion aborted the harness. Mesh-coordinate rejection is therefore not independently established for a real alternate-mesh solve. |
| P05 | **Injected interruption; fail-closed marker behavior observed.** A valid tiny point was saved, then the first replacement `np.savez_compressed` call raised a synthetic `OSError`. The replacement path unlinks the old manifest before payload writes; after interruption, the fixture retained `final_state.npz` and `diagnostics.npz` but had no `manifest.json`. This prevents false completion, while loss of the previous committed marker makes recovery/availability non-atomic. Byte-for-byte preservation of the old payload was not captured in the retained output; no data-loss claim is made. |
| P06 | **Path-containment defect source-confirmed; destructive runtime path unverified.** `PhaseSpaceRegion` accepted `../../p06-victim`, and `Path.resolve()` showed the joined point path leaves `points/`. The isolated harness intercepted `shutil.rmtree`, but the intended branch was not reached because the disposable `points/` parent did not exist; its mock target was empty, the victim sentinel remained intact, and the fake executor stopped the run. CLI raw run-ID joining also lacks equivalent validation by source inspection. No destructive operation escaped the fixture. |
| P07 | **Confirmed derived-provenance verification gap.** With only a disposable derived manifest’s analysis-input digest changed to a synthetic analysis-only revision value, `load_stored_point` still loaded all derived arrays after checksum validation. No analysis source was edited; this demonstrates the reader does not bind reuse to the current analysis implementation, not a measured scientific change. |
| P08 | **Confirmed permissive parser/control inputs.** `json.loads` accepted duplicate keys (last value wins) and `NaN`; `WallClockStop(True)` and an invalid string `target_policy` were accepted. Operation-event boolean time, unknown nested keys and every scalar conversion were not tested. |
| P09 | **Conservative policy, not a defect.** A same-revision/same-digest run matched; changing only the revision while holding the digest fixed did not. The exact-revision rule is conservative provenance behavior with documentation-commit resume friction. |
| P10 | **Packaging boundary gap.** An offline, no-dependency wheel build succeeded (`mrpc_spacer_field_simulation-0.1.0-py3-none-any.whl`, 666,297 bytes). It contains bundled configuration resources; extracted wheel imports, config discovery and plan-only resolution succeeded (29 proposals, first proposal 9 points). It contains no measurement CSVs; installed-style `repository_data_root()` resolved to an absent external `data/` directory. The wheel therefore does not provide external scientific datasets, and no supported data-root installation contract was found. No install was performed. |
| P11 | **Verification gap.** Project metadata requires Python >=3.10; local Python 3.10.12 completed the full suite. `.github/workflows/physical-fast.yml` tests Python 3.11 only. No broader interpreter, platform or dependency-version matrix was run. |
| P12 | **Eager analysis loads all temporal arrays.** The canonical analyzer calls `load_stored_region` with history and snapshots enabled; common summary and mesh-map paths use final states, though campaign hooks can require temporal data. A synthetic three-point store with 4,194,304 uncompressed history bytes per point loaded 12,583,104 bytes in both modes. Eager peak RSS was 97,424 KiB; streaming peak RSS 94,200 KiB. This small bounded run indicates roughly 3.15 MiB peak difference, not a campaign-scale benchmark. |
| P13 | **Confirmed orchestration digest-drift acceptance by mock.** Two fake point executions with digests A and B were persisted under a region manifest with digest A; the run returned complete and region status was `completed`. Mocked executor/saver only; no physical simulation or production store. |
| P14 | **Manual validation workflow scope mismatch confirmed; no dispatch.** Current Abbrescia workflow runs native `abbrescia_alice`, while documented literature reference is `abbrescia_alice_direct_electrode`. Carboni workflow runs `carboni_high_rate`. Historical workflow listings include failed runs on earlier main and study/refactor SHAs; they do not establish validation for this tested source checkpoint. No expensive workflow was dispatched. |
| P15 | **Confirmed same-output concurrent-writer inconsistency by deterministic mock.** Two interleaved fake runs targeted one output directory with 0.001 s and 0.002 s stop policies. Both returned without errors; final region status was completed at 0.002 s while its point manifest came from writer A at 0.001 s. External disposable store; no uncontrolled physical computations. The result establishes the absence of an effective same-path writer guard under this interleaving. |
| P16 | **Confirmed CSV validation gaps.** Pandas mangled duplicate `x,x` headers to `x,x.1`; the loader accepted both while metadata declared only `x` and `label`. A nonnumeric token was rejected when `allow_missing` was false, but accepted when true and returned unchanged as an object/string value (not converted to NaN). External metadata/CSV fixtures only. |

## Systematic boundary matrix

| Boundary | Evidence and remaining limit |
| --- | --- |
| Config parsing/inheritance | P08 duplicate/non-finite JSON and stop-type probes; all 29 proposal plans resolved in the pinned snapshot. Unknown nested-key rejection and every conversion path remain untested. |
| Resolved plan and physical/numerical identity | P01–P03, P13 and exact catalog snapshot. Missing/extra fixed-parameter maps, between-point config mutation and all coordinate mappings were not exhaustively exercised. |
| Resource roots and distribution | P10 wheel/config/data probe; checkout roots were confirmed in preflight. Alternate installed layouts and explicit external-data-root deployment remain unverified. |
| Run/point ownership and path containment | P06 source-level unsafe component and resolved path; destructive branch was not reached. Symlinks, absolute IDs, dot IDs and actual CLI writes were not attempted. |
| Initialization, seed and operations | Existing regression suite passed. No new seed interpolation or operation schedule execution was run; seeded resume remains unsupported per prior accepted contract. |
| Stop/checkpoint compatibility | P01, P04 and P08. P04 used synthetic checksum-valid changed axes; real alternate-mesh continuation and all controller-state fields remain unverified. |
| Interruption, corruption and replacement | P05 injected write error left no commit marker. Disk-full, permission failure, mid-write process kill and recovery of a previously committed result were not exercised. |
| Writer ownership | P15 deterministic interleaving produced a completed mixed store. Crash recovery and timing-CSV row integrity under concurrent writes were not separately measured. |
| Primitive/derived provenance and analysis membership | P03 and P07 confirmed mismatches accepted; P13 mocked run/point digest divergence. Other legacy schemas and explicit reinterpretation paths were not audited exhaustively. |
| Selective/streaming reads | P12 measured a small three-point history store; canonical analyzer remains eager. Large campaigns were intentionally not loaded. |
| Scientific data formats | P16 duplicate headers and nonnumeric/allow-missing behavior; other CSV encodings, delimiter/quoting cases and reference tables remain untested. |
| Installation and CI | P10 offline wheel; P11 Python contract; P14 manual workflow scope. No clean target install, alternate OS, dependency matrix or validation dispatch. |
| Resource bounds | P12 only; no large allocation or benchmark sweep. |
| Local artifact retention/recovery | All raw probe scripts/logs/fixtures and outputs are external, hashed, and retained at the path above. No production result directory was touched. |

These are bounded findings, not proof of bug absence or a complete release acceptance. P01–P03, P07–P08 and P13, P15–P16 demonstrate concrete mismatched-input acceptance. P04, P06, P10–P12 and P14 have the stated scope limitations; P05 and P09 are not classified as confirmed wrong scientific outputs.

## Retained evidence and handover

The external artifact directory includes probe source, stdout/stderr and exit files; synthetic point/checkpoint/path/CSV/history fixtures; environment and CI snapshots; wheel and extracted contents; catalog JSON; and full pytest output. `SHA256SUMS` covers every retained file except itself. The catalog matches RPC-084 byte-for-byte. The P04/P05/P06 combined harness exited 1 at the explicit P06 interception assertion; the full traceback is retained. The P07–P09, P12, P13/P15, P16, catalog, package and full-suite commands exited 0.

Only documentation handover files are authorized on principal `main`: this report, the pending RPC-085 interaction record, this turn’s separate interaction record, and the <2,000-character continuation. No source corrections were made. Next owner: **CHATGPT**, to review these findings and decide the next bounded correction/test packet on its authorized development branch.
