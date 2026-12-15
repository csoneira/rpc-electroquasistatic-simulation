# RPC-124 controlled split shutdown diagnostic

Candidate: `6eba1ae9f83b1731032735b4de5e9120352a568e`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc124-2026-12-15_13-29-22`.

state=BLOCKED; preflight_and_evidence_exit=1; numerical_exit=1; elapsed=3s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at 6eba1ae Correct balanced Newton recovery test preconditions without changing solver
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 9fc66764c7566db6b559e08c92ff4d246ed22e0727f59ec17ddeab972a1fb57a
version = "0.3.0"
RPC124_INPUTS {"state": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/failed_iterate.npz", "sha256": "ab58656f100b40f3f191eaecc88eee302427495a4b75f0696cc226e632ef211c"}, "C": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_C.npz", "sha256": "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"}, "G": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_G.npz", "sha256": "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"}}
Traceback (most recent call last):
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc124-2026-12-15_13-29-22/shutdown.py", line 55, in <module>
    assert np.array_equal(model.nominal_fixed_V(), [0., 2000.])
TypeError: 'numpy.ndarray' object is not callable
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  ./run-exit.txt
1a28ce2b35db81f3e89da1b056445a9477280d7421776b32a3ac989438448d7c  ./run.log
eb27c3dea7c6b8514bab50713f7239ec7f25d50e1af6d9d1405af08250fe2a71  ./shutdown.py
```

Diagnostic only; no native split cycle or independent spatial verification implied.
