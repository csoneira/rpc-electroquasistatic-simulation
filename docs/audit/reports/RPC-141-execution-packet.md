# RPC-141: independent sampled conservation across native cycle

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-140 acceptance](RPC-140-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc141.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc141.sh)
```

90s driver timeout,300s aggregate budget. Verify 41 exact hashes, native configuration, C/G and mesh/index identity. Reconstruct configured model only, no electrical solves or time advancement. Certify 30 retained full/half advances across five phases using exact edge currents and freshly evaluated deposition, original free/terminal tolerances and BE energy identity including terminal/deposition work (relative defect<=1e-6). Independently certify two actual HV impulses and unchanged split pairs at two flux-only transitions. Map all414 attempts/1242 advances; report phase counts, growth restrictions, timing and final stored energy/max voltage. Report all_sample_certificates_pass separately from exit. No certification of unretained states, equilibrium, microphysics closure or whole-cycle temporal accuracy. No retries, repeated integration, source/tolerance changes, new performance work or release. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.