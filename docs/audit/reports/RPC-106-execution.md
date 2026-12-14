# RPC-106 execution

Source candidate: `cfcd6d23997910a31d7fa7b90601d269a8504721`. Current candidate: `cfcd6d23997910a31d7fa7b90601d269a8504721`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc106-2026-12-14_12-27-12`.

state=PARTIAL/BLOCKED; execution=2; archive=0; worktree_status=0; reference_publication=0; elapsed=5s; candidate=cfcd6d23997910a31d7fa7b90601d269a8504721

Execution log:

```text
From https://github.com/csoneira/rpc-electroquasistatic-simulation
   26debb9..cfcd6d2  development/user-examples -> origin/development/user-examples
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
Previous HEAD position was 26debb9 Restore RPC-103 candidate tree with execution report
HEAD is now at cfcd6d2 RPC-106: handle absent HV feed in 3D mesh and honor GUI execution confirmation
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 3fd5e43d649a6c335bf439064298915890e38b5533586d06167ced07b39d9616

==================================== ERRORS ====================================
_________ ERROR collecting software/tests/test_example_gui_contract.py _________
../../../lib/python3.10/site-packages/pluggy/_caller.py:197: in __call__
    return self._hookexec(
../../../lib/python3.10/site-packages/pluggy/_manager.py:183: in _hookexec
    return self._inner_hookexec(hook_name, methods, kwargs, firstresult)
/usr/local/lib/python3.10/dist-packages/pytest_asyncio/plugin.py:338: in pytest_pycollect_makeitem
    _preprocess_async_fixtures(collector.config, _HOLDER)
/usr/local/lib/python3.10/dist-packages/pytest_asyncio/plugin.py:194: in _preprocess_async_fixtures
    for fixtures in fixturemanager._arg2fixturedefs.values():
E   AttributeError: 'FixtureManager' object has no attribute '_arg2fixturedefs'
=============================== warnings summary ===============================
../../../lib/python3.10/site-packages/matplotlib/projections/__init__.py:63
  /home/csoneira/.local/lib/python3.10/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed (e.g. as a system package and as a pip package). As a result, the 3D projection is not available.
    warnings.warn("Unable to import Axes3D. This may be due to multiple versions of "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
ERROR software/tests/test_example_gui_contract.py - AttributeError: 'FixtureM...
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 warning, 1 error in 1.88s
```


Final status:

```text
```

Hashes:

```text
35b9a8c26152101b90fdfcf678f0c45c65582c129b90da027cbafc451173e441  /home/csoneira/rpc-eqs-audit-artifacts/rpc106-2026-12-14_12-27-12/execution.log
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc106-2026-12-14_12-27-12/archive.log
bf3f5fbd561593b407e8662c02c75bcdb6e50b2babfc2b2054074d41ac6f26e4  /home/csoneira/rpc-eqs-audit-artifacts/rpc106-2026-12-14_12-27-12/outcome.txt
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc106-2026-12-14_12-27-12/final-status.txt
```

CI on any refreshed reference remains for ChatGPT to verify. No merge or release.
