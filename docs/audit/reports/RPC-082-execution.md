# RPC-082 execution report

Date: 2026-12-11. Starting commit: `03ecfcdb4a2de3d91a58f5e978ae20790c5cd14d` (main, synchronized with origin/main). Validation ran in the principal checkout at `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation`, as authorized by RPC-082. The single reusable detached audit worktree at `/home/csoneira/.local/state/rpc-eqs/audit-worktree` remained untouched at `9b5e5f4d1f67829755351e7ca543299b702679ae`.

## Archive and dependency gates

Copied the authorized inventory to the external evidence directory. All 14 entries matched their recorded blob IDs and sizes in starting main and both pinned archive commits (`53a092b75b5c439c57c612283fcb604ba8fefde6` and `322e0f6410cbe76d3d6c034eb00b927d57295975`). Their combined uncompressed size is 217,874,253 bytes (207.78 MiB). Tag refs and peeled commits were retained.

Ran the packet's full tracked-text search (`git grep -I -n -F -f "$ART/reference_patterns.txt" HEAD -- .`): 125 raw matches, exit 0. Excluding the 14 inventory rows left 111 reviewed matches in 12 files. Fifteen matches are in the audit packet; the remaining matches are in historical registers/checklists, article LaTeX/build logs, five direct links in the historical presentation, and legacy generators/workflow. The legacy generator paths point to obsolete output locations. A separate search of active source, orchestration, tests, GUI, benchmarks, configs, data, `.github`, `docs/article`, and `docs/library` returned no matches (exit 1, expected for no matches). No active dependency was found.

## Changes and verification

Removed exactly the 14 inventory paths with `git rm -- "$path"`. The collection now has 63 files; all 62 other files besides the edited README retain their starting blob IDs. Every removed target is absent from the current worktree, and its archived blob and size still verify in both pinned commits. No scientific source, test, configuration, input, result, tag, stash, or legacy workflow was edited.

Updated only the collection README, historical archive index, five selected figure links and archive note in the historical presentation, this report, and `CONTINUATION.md`. Historical LaTeX, logs, registers, and generators remain intact. Starting tracked blob size was 254,471,673 bytes; the staged tree is 36,604,891 bytes, a net reduction of 217,866,782 bytes. The selected SVG deletions account for 217,874,253 bytes; documentation adds a net 7,471 bytes.

Preflight command:

```bash
env PYTHONPATH="$ROOT/software/src" MPLBACKEND=Agg "$ROOT/.venv/bin/python" -c 'import os,sys; from pathlib import Path; import mrpc_sim,mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; root=Path(sys.argv[1]).resolve(); d=simulation_code_digest(); print(sys.executable,sys.version,os.environ["PYTHONPATH"],os.environ["MPLBACKEND"],mrpc_sim.__file__,mrpc_analysis.__file__,project_configs_root(),d,sep="\n"); assert Path(os.environ["PYTHONPATH"]).resolve()==root/"software/src"; assert all(Path(m.__file__).resolve().is_relative_to(root/"software/src") for m in (mrpc_sim,mrpc_analysis)); assert Path(project_configs_root()).resolve()==root/"configs"; assert d==sys.argv[2]' "$ROOT" 3f15854dffafd679b963c76f264ef877344cd9a5597ad846fe90a7b56ad89719
```

Preflight passed with Python 3.10.12, imports from this checkout, `configs/` as the config root, and the expected simulation digest. No Python source changed, so no syntax compilation was applicable.

Full suite ran once with exit 0:

```bash
env PYTHONPATH="$ROOT/software/src" MPLBACKEND=Agg timeout 600 "$ROOT/.venv/bin/python" -m pytest -q software/tests
```

Result: **609 passed, 4 warnings in 110.75s**. All four are the known `ChargeClosureDomainWarning` warnings in the Abbrescia finite-mesh plateau tests. No production simulation was run.

External logs, status snapshots, inventory, and match review are retained under `/home/csoneira/rpc-eqs-audit-artifacts/rpc082-03ecfcdb4a2de3d91a58f5e978ae20790c5cd14d/`. Existing scientific result paths remain present. The test run created/updated ignored Python and pytest caches; no result-generation command ran.

## Handover

Commit `f2df0b76d08efc7f608f94ec59a3caa3b42da7a0` was pushed to main; local `main` and `origin/main` agree, and the worktree is clean. GitHub Actions EQS regression run [48761667555](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48761667555) completed successfully for that commit. Status: EXECUTED. Next owner: CHATGPT.
