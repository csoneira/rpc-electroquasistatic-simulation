# RPC-119 — fresh certification of balanced Newton trial

Owner LOCAL CODEX; exact develop candidate `6212890ba30102ba9a7b681d3f46fb3333e0ddb6`. See [RPC-118 review](RPC-118-review.md). Native RPC-117 improved but violated zero-error criterion. Replay showed balanced iterate with full correction 1.0757e-6 V, all eight trial merits below unity but increasing; edge residual alone does not remove update. Candidate adds one provisional balanced full trial requiring fresh undamped convergence at that trial, within unchanged iteration budget. No tolerance, physical, deposition or 3D/stationary changes.

Execute once:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc119.sh)
```

Before execution, check shell syntax via bash -n on the exact script (if invalid, publish blocker, no manual repair). Focused Newton contract, ordinary step reports and timing tests. One bounded cold-start native simulation of same point and 1052 cap; 120 s outer timeout, 300 s aggregate active budget. Accept scoped onset milestone only if all tests pass, numerical exit 0, exactly 1052 accepted steps, at least 9 active, zero active solver errors, all active accepted full/half advances completed, complete point persistence, unchanged inputs. Report actual certified recovery counts; if no recovery path was exercised, explicitly distinguish that from demonstrated use. Nonzero solver errors or failed fresh certification are partial evidence, not acceptance. No full cycle or independent physical conservation certification. No retries, source edits, full suite rerun, reference relabeling or promotion. Always publish report and handover.