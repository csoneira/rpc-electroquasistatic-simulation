# RPC-229 execution report

Status: EXECUTED
Candidate tested: `7d8e79f5312042f90ee3e0adfa16ce8a36d7826b`
Producer: `e110d13dd5cb80e5c2ac69d73ce4bd1333992079`
Packet base: `42e89a20f63f5b0056b86350cee82b0c1e14adad`
Package: `0.5.0`
Simulation input digest: `6ca925c1df807e7a3758d6186887079d731f81790687edd7c01265bed2839bcd`

## Promotion preflight

Stable `main`, `test`, and tag `v0.4.0` all resolve to `590f34362e1714c8fc4c6d3914689ab5237ec5ae`. The registered detached worktree was clean before and after the checks. The independent Git-input digest matched explicit and default calculations and the producer digest; source, tests, orchestration, configuration and package version match the producer. The six published managed reference files matched the RPC-228 SHA-256 values, and the producing manifest matched the versioned commit, digest, completion state, 200-second endpoint and 511 supersteps. Preflight made zero electrical-solver calls.

The unchanged plan snapshot tool produced exact stable-versus-v0.5.0 equality: **30 proposals, 546 points** on each side, no differing proposals. Both snapshot files have SHA-256 `ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353`.

## Full regression

After preflight passed, ran the complete `software/tests` suite once using `/usr/bin/python3` 3.10.12, NumPy 2.2.6, SciPy 1.14.1, and pytest 9.2.0. Exact command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests`. Result: **1,296 passed, 5 warnings**, exit 0; pytest duration 192.04 seconds and measured wall duration 192.869 seconds. The unchanged Example 01 strict relocated regression passed as part of the full suite. Warnings were one Matplotlib Axes3D availability warning and four charge-closure endpoint-extension warnings.

## Published reference SHA-256

| Managed file | SHA-256 |
|---|---|
| `region_manifest.json` | `4249f9baa56d249ccf0275137e0dd574dcf393be6a0a50eefbcfca04c9ce137e` |
| `points/planar_rpc_2d__p0001/manifest.json` | `d582fb8b5828ab7fd2a1bb0f49255f49973fd9f537b52c36b19b7ea15077b7f0` |
| `points/planar_rpc_2d__p0001/diagnostics.npz` | `7dbacc6e5063957a2bca4b1aa8559d5faaf6c27fb49d05bcd8fb50b9f23a7ef7` |
| `points/planar_rpc_2d__p0001/final_state.npz` | `4fbf09cf7a19ed28a8f1c6b5c25c90dbc69591556c5b15b3cadfc9ee46764791` |
| `points/planar_rpc_2d__p0001/history.npz` | `9eb856cd9133bb20221a88164477848812f84fdbdd6b374d812abedb9381c789` |
| `points/planar_rpc_2d__p0001/snapshots.npz` | `3cf3ba9b7344e659f2f5f91f04e9ff0efd054573ce83716c02a336b020d75a4f` |

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc229-2026-12-17_135312+0200`.

- `preflight.log`: `bc8412e74ad4e6c2742077941d3984d3946029cd64d6481ad167d79050133ef9`
- `promotion-preflight.json`: `6f71d3eba6ab1558235cf262e32dfdb4c7631692070e9466fbba151a8e315159`
- `baseline-plan.json`: `ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353`
- `candidate-plan.json`: `ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353`
- `final-input-manifest.json`: `c1a9066983e6dc504a0513dffd3a1b4ebc66effdeda36a40802841d8b891d300`
- `pytest.log`: `7cb16ebfae2636503ad40af98b3b42cec8c0d5a8b81c283d16a88fb3c4d73830`
- preflight `command.json`: `c757f6f3b6486a2830cfc4985aae2d631cd47864610bef0e29aa0987ed969ce8`
- `pytest-command.json`: `db2b04b0c280b05cc4f2e7e4c345de30d54b33744111df47f9ad13cf37f07756`

No CI, PR, promotion, or tag was created. ChatGPT owns independent review and any subsequent promotion authorization.
