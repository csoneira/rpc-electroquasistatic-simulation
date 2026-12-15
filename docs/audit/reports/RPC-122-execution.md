# RPC-122 retained split shutdown diagnostic

Candidate: `6eba1ae9f83b1731032735b4de5e9120352a568e`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc122-2026-12-15_13-19-28`.

state=BLOCKED; preflight_and_evidence_exit=1; numerical_exit=1; elapsed=3s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at 6eba1ae Correct balanced Newton recovery test preconditions without changing solver
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 9fc66764c7566db6b559e08c92ff4d246ed22e0727f59ec17ddeab972a1fb57a
version = "0.3.0"
Traceback (most recent call last):
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc122-2026-12-15_13-19-28/shutdown.py", line 28, in <module>
    check(before, "31958d9ac35a27b92d1f0d9da235f702d595ed14f180416d252c3a02790248eb")
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc122-2026-12-15_13-19-28/shutdown.py", line 27, in check
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, str(path)
  File "/usr/lib/python3.10/pathlib.py", line 1126, in read_bytes
    with self.open(mode='rb') as f:
  File "/usr/lib/python3.10/pathlib.py", line 1119, in open
    return self._accessor.open(self, mode, buffering, encoding, errors,
FileNotFoundError: [Errno 2] No such file or directory: '/home/csoneira/rpc-eqs-audit-artifacts/rpc046-aaa9bf9-20261209/shutdown/ramp_002_before.npz'
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  ./run-exit.txt
f4e6a348fc94e0818feb8d7abd0a5345e59a4805e0f77e3adf6baf7a7d977c16  ./run.log
741771667f6e9c109e702e42c8c84f9b59d05d434e12b5b687279706dd899fe4  ./shutdown.py
```

Diagnostic only; no native split cycle or independent spatial verification implied.
