# RPC-116 — diagnostic repair and original Newton failure capture

Owner LOCAL CODEX; exact develop candidate `0290db7d4582f8d6007b449ea90e90306fa8b89a`. RPC-115 reproduced 100 s flux-on failure (1043 accepted steps in current implementation, dt 0.002 s, residual 1.268003e-4 A), but NumPy boolean serialization masked the underlying exception. ChatGPT committed recursive normalization using existing jsonable helper, explicit Python bool at 2D diagnostic source, and regression test. No numerical algorithm/tolerance/config changes. New source digest will invalidate the distributed v0.3.0 reference on develop; do not relabel or weaken test. Genuine compatible reference is required at the coherent v0.4.0 release candidate, not at every intermediate diagnostic edit.

Execute once:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc116.sh)
```

Read roadmap from origin/develop, not main: docs/research/DEVELOPMENT_ROADMAP.md. Run focused timing tests and one new candidate diagnostic, same native cold-start plan and 1052 accepted-step cap. This is a new revision and capture objective, not a repeat of RPC-115. Capture exception cause/context chain including _implicit_step, sparse operators, actual F, delta, trial and row tolerance ratios; retain arrays and hashes externally. Report original solver error and failed-attempt row, distinguish raw vs normalized balance and do not claim independent spatial certificate. No source edits, retries, tolerance changes, full suite rerun, additional simulations or promotion. Stop on any gate failure; always publish handover. 120 s outer simulation timeout, 300 s active budget. ChatGPT uses evidence for minimal numerical reproducer and correction.