# RPC-228 execution report

Status: EXECUTED
Dispatch BASE: `c2d5392badf5ad9cc2e3e421918959d03f194859`
Versioned producing commit: `e110d13dd5cb80e5c2ac69d73ce4bd1333992079` (parent BASE)
Package: `0.5.0`
Simulation input digest: `6ca925c1df807e7a3758d6186887079d731f81790687edd7c01265bed2839bcd`
Stable baseline: `v0.4.0` -> `590f34362e1714c8fc4c6d3914689ab5237ec5ae`

## Execution and provenance

The registered detached worktree was clean at dispatch BASE. The local producing commit changed only `pyproject.toml` from 0.4.0 to 0.5.0. Simulation source, tests and configuration matched frozen RPC-227 candidate `8a90f61230e7f2e731463ea848e8da9bcbe9f1df`; the digest was independently calculated from Git input blobs and matched explicit and default calculations. The six old managed reference files matched the stable v0.4.0 Git bytes and expected payload hashes.

Ran the unchanged CLI once at the versioned commit, with output external to the checkout. The command completed with exit 0; the driver plus its comparisons and strict relocated regression took 25.334 seconds. The generated manifest records the versioned producing revision and digest, fixed-time completion at 200 seconds, the same point, operation schedule, applied events, recording policy, initial source and effective solver settings. The existing `test_example_reference_analysis_is_portable_and_read_only` function passed against the genuine staged reference without altering its assertions.

## Numerical gates

All four NPZ payloads retained identical keys, shapes and dtypes. Arrays with exact equality remained exact. Differences were confined to the declared comparison bounds: maximum potential difference was `2.9967850423417985e-10 V` in final state, `4.2382453102618456e-10 V` in history and `4.0449776861350983e-10 V` in snapshots (each limit `1e-8 V`); maximum `max_gap_field_change_fraction` difference was `2.6077230652621353e-15` (limit `1e-12`). Time arrays and accepted step sizes were exact. The run retained 514 history states and ten exact snapshot times. Maximum central-history field difference was `4.2443086082736657e-13 kV/cm` (limit `1e-6`); all ten displayed table entries were unchanged. The driver marked numerical equivalence, strict relocation and publication approval true. Exact NPZ hashes changed because the tiny numerical differences are present; no equality claim is made for those payload bytes.

## Managed reference hashes

| File | Stable v0.4.0 SHA-256 | New v0.5.0 SHA-256 |
|---|---|---|
| `region_manifest.json` | `c8dbf2d8b6ee185ad858e975734583021b04ddda0fed215d6cde1a2bf69fc08e` | `4249f9baa56d249ccf0275137e0dd574dcf393be6a0a50eefbcfca04c9ce137e` |
| `points/planar_rpc_2d__p0001/manifest.json` | `95b09312abe6cbd18cd20f1a77995fee9fed653752070102f99eeb3d3f0cac83` | `d582fb8b5828ab7fd2a1bb0f49255f49973fd9f537b52c36b19b7ea15077b7f0` |
| `points/planar_rpc_2d__p0001/diagnostics.npz` | `e39f44667bcb4a099470959a12fe0f0ba810ad972523b72c8e256b940d048eda` | `7dbacc6e5063957a2bca4b1aa8559d5faaf6c27fb49d05bcd8fb50b9f23a7ef7` |
| `points/planar_rpc_2d__p0001/final_state.npz` | `fabd77adbaf81e1dacfd449cb47a84081eb7345b6076480ec02b642ca5b97cbb` | `4fbf09cf7a19ed28a8f1c6b5c25c90dbc69591556c5b15b3cadfc9ee46764791` |
| `points/planar_rpc_2d__p0001/history.npz` | `3b9f7a5346689e7f9b79d62b6bdc2689ac5d7519e5d5a3683ccb63d075a1613d` | `9eb856cd9133bb20221a88164477848812f84fdbdd6b374d812abedb9381c789` |
| `points/planar_rpc_2d__p0001/snapshots.npz` | `c85138fbc7102981b244bdd571019b172d39f13e3981597e502e037f1b181149` | `3cf3ba9b7344e659f2f5f91f04e9ff0efd054573ce83716c02a336b020d75a4f` |

## Evidence and scope

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc228-2026-12-17_133716+0200`. Driver exit 0; complete evidence hashes:

- `run.log`: `016b12287a55df9c3b5b5ab5b9ff0e34b6ba0fb2ee1cb78c638f96aa210407c5`
- `simulation.log`: `1b2fedaa39fef0c20f0cf65ba874e069c22edcba57082aa8dafc090ec1d686f4`
- `shutdown_summary.json`: `f89952b6dd8f66c86c0b5c57c16b7a207343a5bf7e5bff55140b3d3d486b0074`
- `versioned-input-manifest.json`: `c1a9066983e6dc504a0513dffd3a1b4ebc66effdeda36a40802841d8b891d300`
- `command.json`: `f510832d23b64074a5236b34d82422f2df89ca1fa89c5d83272f583d13b7a6e5`

The report, metadata, six managed files and Example 01 manual update are published atomically. No full suite, hosted CI, promotion, tag, tolerance change or additional simulation was performed. Full final-version regression and later promotion gates remain pending.
