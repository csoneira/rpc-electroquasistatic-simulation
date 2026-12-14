# RPC-107 — Independent acceptance review

Candidate `9ff2284fe507107cf285c1de26344db8a68f419c` (development/user-examples; draft PR #40). Producing revision `078495071ed6d5a5cc718b275f7444d13443b6e6`; simulation-input digest `857a8ceadcb49389cbc0be306104f5c47d56028ac3d24cef26a54e0ef58922dc`. Reviewed remote [execution evidence](RPC-107-execution.md). Status: LOCAL_ACCEPTANCE_PASSED_CI_PENDING.

## Evidence

- Original genuine CLI and two subsequent GUI runs reproduce the same four primitive NPZ payloads. The final reference refresh changed only the two manifests; verified via actual commit diff. Both refreshed manifests carry the new digest, and the region records one completed point.
- Nine focused tests passed locally (six protection cases, three geometry/confirmation cases); 29 × 28 mesh; GUI preview, plan, one confirmed full 200 s run, timeline and ordinary analysis passed. Active execution including publication 28 s; GUI simulation child approximately 12.6 s; GUI workflow approximately 19.7 s.
- Compared potential history (514 × 812), ten snapshots, final state, x/z axes and selected adaptive diagnostics: exact array equality, maximum absolute difference zero. Raw hashes unchanged after analysis. Current histories not recorded; no claim about unpersisted currents, trial fields, experimental validation or universal bitwise reproducibility.
- Verified tutorial and documentation navigation at candidate. Snapshot figure uses the ten measured numerical values, not an interpolated history. Distributed reference is protected against simulation/resume at the reserved path; normal analysis permitted. Other proposals retain existing write behavior.
- Main and candidate diverge only as expected for a separate development branch and intervening coordination history; PR remains draft. No merge or release authorized.

## Final CI at review

| Workflow | Run | Status |
| --- | --- | --- |
| EQS regression suite | 49288202451 | in_progress |
| Distribution checks | 49288202570 | completed / success |
| Documentation | 49288202413 | completed / success |
| EQS regression suite | 49288192391 | in_progress |

Local acceptance complete; final EQS CI must complete successfully before candidate acceptance. No repeat local execution authorized.

## Maintenance

Stored reference compatibility is strict: new simulation-input digests require a genuinely regenerated reference and reviewed numerical comparison, never a manually relabelled manifest. Retain the reference analysis integrity test in ordinary CI. Future scientific examples should reuse the named-proposal/tutorial/reference pattern; numerical tolerances require separate convergence or cross-platform evidence. Preserve the 14 open scientific limitations. No general production-readiness or experimental-validation certification.

## Final acceptance and integration (2026-12-14)

All four exact-candidate CI workflows subsequently completed successfully: distribution 49288202570, documentation 49288202413, EQS PR 49288202451 and push 49288192391. Candidate accepted. User explicitly authorized merge and closure. PR #40 was marked ready and merged using a merge commit (not squash or rebase) at `92649bcea002bf9fb2d18791841f4f66a868ce0d`, preserving both producing revisions and all coordination history. Independently verified closed/merged PR and remote main; differences from accepted candidate are coordination and interaction documentation only. Post-merge CI is separate from the successful candidate checks; its status at closure is recorded below. No new release or tag, branch deletion, production-data change or experimental validation. All 14 scientific limitations remain open as previously registered. No outstanding execution packet for this phase.

- Distribution checks 49288727691: in_progress
- EQS regression suite 49288727637: in_progress
- Documentation 49288727385: queued
