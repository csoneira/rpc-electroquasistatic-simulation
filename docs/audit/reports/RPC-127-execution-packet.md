# RPC-127 — offline split-state storage precision diagnosis

Owner CODEX. Scientific candidate `6eba1ae9f83b1731032735b4de5e9120352a568e`, control develop. [RPC-126 review](RPC-126-review.md). One bounded arithmetic diagnostic, no solver calls:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc127.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc127.sh)
```

90 s driver timeout, 300 s aggregate active budget. Verify exact source/digest and six retained hashes. Use existing C/G and fixed/free indices only, no model construction or solve. Reproduce RPC126 ideal pass and combined failure from stored pairs; require node103 ratio 5.839688144304876 within 1e-9. Evaluate the five predetermined storage alternatives in the review, exact rational and longdouble charge, fixed terminals, flat group reference, rounded target agreement, voltage error and node103 incident errors. Preserve all candidate arrays and actual summary; report fsum agreement with nearest residual and existing rebase error if any. This is diagnostic only; do not adopt any candidate, execute a jump, advance time, repair source, relax tolerances or retry. A successful driver means measurements collected, not an accepted event. Publish evidence to develop via shared checker and expected parent; common UTC final footer. ChatGPT reviews results and designs any correction.