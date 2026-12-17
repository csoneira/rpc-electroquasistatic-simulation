# RPC-227 — reconcile frozen input provenance, then consolidated regression

Owner CODEX. Dispatch only from live handover #179 READY. Exact candidate fetched develop publishing packet, parent b7573e6324a61e8d00f9a8e458ea0c0cb73e87dc. [RPC-226 review](RPC-226-review.md); [release plan](../../release/V050_CONVERGENCE.md). Changes restricted to audit/release documentation and read-only audit preflight script. No simulation inputs, tests, metadata or references changed. The earlier RPC-225 digest is disputed; do not treat it as reconciled by changing the expected string alone.

Use registered detached audit worktree, /usr/bin/python3 3.10.12, verify remote owner/sequence, parent, authorized ancestry and clean tracked/untracked/ignored state. Fetch without pruning; switch only detached worktree, preserve principal checkout/stashes. Set PYTHONDONTWRITEBYTECODE=1, PYTHONPATH to absolute worktree software/src, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, MPLBACKEND=Agg, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Use absolute verified worktree root, current package 0.4.0, fresh external evidence $HOME/rpc-eqs-audit-artifacts/rpc227-<Bucharest timestamp>. Record interpreter, numpy, scipy, pytest, environment and exact argv/cwd/exit/duration. Execute once:

```sh
"$PY" -B docs/audit/tools/rpc227_preflight.py "$PWD" > "$ART/preflight.json" 2> "$ART/preflight.stderr"
```

Require exit 0 and all JSON checks true. Script independently hashes Git blobs with the documented digest framing and ordering, compares frozen/blocked/current input identities, all checkout bytes and input sets, default/explicit digest and resource/import locations, and requires independent reproduction of RPC-226 observed digest bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a. Inspect manifest. If any check fails or script errors, BLOCKED, no pytest, no repair. Preserve evidence and report exact discrepancy. Do not edit historical RPC-225 report. If all checks pass, execute the previously unstarted complete regression once, no exclusion or fail-fast:

```sh
"$PY" -B -m pytest -q -p no:cacheprovider software/tests > "$ART/pytest.log" 2>&1
```

Record full summary, failing node IDs and trace, explicit Example 01 provenance disposition, exit, duration, input digest, SHA-256 of preflight JSON/stderr, pytest log and command records. No extra tests, retries, installs, repair, reference regeneration, hosted CI, promotion or scientific campaigns. Default 300 s aggregate active budget; at review point do not kill active writer; preserve exact state per protocol. Publish RPC-227-execution.md, unique exchange in docs/interactions and sequence 180 EXECUTED/PARTIAL/BLOCKED/INTERRUPTED as appropriate, owner CHATGPT, report-only expected-parent commit using shared checker and actual timestamp. Full nonzero test exit PARTIAL; collection/preflight failure BLOCKED. ChatGPT classifies all evidence before next gate.
