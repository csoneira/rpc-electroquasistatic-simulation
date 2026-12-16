# RPC-142: instrumented native baseline for temporal refinement

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-141 review](RPC-141-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc142.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc142.sh)
```

150s native wall budget,180s outer driver,300s aggregate. Verify 46 input hashes, 1 GiB free evidence space, original config, C/G and axes/indices. Repeat RPC140 only to acquire missing baseline observables. Same cold start, split grouping1S, growth .01, unchanged acceptance/physical/recording controls. Retain all raw advances and 17 common-time authoritative split samples, finite and phase-local accepted half-step terminal charges, separate impulses, fields and energy. Require exact primitive-array and controller-grid reproduction of RPC140 retained evidence, 414 accepted/1242 returned, all four events,11000s endpoint. Save compact hashed manifest and actual checkpoint if partial. Report full_cycle_completed and reproduction_pass separately. No additional branch, retries, source/default/tolerance changes, independent all-advance or temporal convergence claim, release or production mutation. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.