# RPC-086 completion and bounded execution-identity correction

- UTC record preparation time: 2026-12-11 12:50:10 (current clock, not prompt receipt).
- Agent: ChatGPT.
- Checkpoint: RPC-087.

## User prompt

"codex ended. 30 min!!!!!!!!" User expressed frustration with excessive checkpoint duration and indicated Codex completed.

## Answer summary

Reviewed RPC-086 actual execution report, remote main `a35d7cbbb8e3a9df25bfdfb7f976c0615499b7ae` and passing CI 48784459201. Full suite took 119.62 s; no total phase breakdown available. Real fixtures confirm P01 wrong endpoint reuse, P02 declared/effective numerics mismatch, P03 wrong campaign member accepted. Other P04–P16 findings remain separately scoped. Implemented candidate `f8a8ee04891c0f74840da2b62bc6f209ce4e16a7` on fix/rpc-087-execution-identity, draft PR #37; four new regression tests, no scientific solver/config/data changes. New exact resolved execution identity binds run and point; declared numerical policy must agree with actual cfg, bound analysis/reuse rejects wrong member. Historical unbound region reading retained; resume refused. Candidate not accepted until focused and CI verification.

Published shorter RPC-087 packet with aggregate 300-second local active budget, one focused pytest timeout 120 s, no repeated full local suite, numerical equivalence, snapshot, broad diagnostics or CI polling. Updated persistent protocol and published both prior pending separate interaction records. User needs only tell Codex continue. No merge or release authorization.

## Limitations

GitHub review cannot inspect local artifacts directly; cause of excess duration is not independently known. Candidate full CI pending at preparation. Remaining production findings are not fixed or closed; exact execution identity is not a transaction/concurrency guarantee or proof of defect absence. No scientific scope expansion. 
