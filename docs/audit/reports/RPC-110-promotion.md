# RPC-110 — v0.2.0 development acceptance and promotion

## Independent review (2026-12-14)

Development candidate `3af88a148ec3ac0b9390134714dcf5d8ccfe980c`, producing revision `cfef78443fc88b5c2722639543b9f2b0adc63289`. RPC-109 [execution report](RPC-109-execution.md) confirms 38 s active execution, nine focused tests passed, GUI preview/plan/200 s run/timeline/analysis completed, exact numerical arrays and unchanged four NPZ hashes. The 20 s faulthandler traceback was a diagnostic stack dump during analysis, not a failed process; final exit 0. No physics or solver changes. The refreshed commit changes only two genuine manifests; both record digest `1638004ed4c4ddc601e3a30b3cc75be4ca6672ebd69b5eaea870d7afaf77eabb` and region completed one point. Six changed files versus test: changelog, version metadata, release policy/index, two manifests. No raw NPZ changes.

Opened development → test PR #41, exact head above, test base `a3818f3686340cb6dadf18e8473afbd1317bf8fe`. User authorized v0.2.0 and required promotions/tag. No merge until development and PR gates pass. Then squash promotion, verify exact test product tree and its CI; test → main merge preserving history, verify main product and CI before annotated tag. Reconcile all three permanent branches without rewriting history. Tag via bounded local Git packet because connector has no tag action. Preserve all scientific limitations.

## CI snapshot

- EQS regression suite (pull_request, 49294965759): in_progress
- Distribution checks (pull_request, 49294965771): completed / success
- EQS regression suite (push, 49294758013): in_progress

No new local simulations or tests necessary for this promotion unless evidence demands them.

## Documentation refinement before promotion

User requested separate complete GUI and CLI workflows and explicit time plots for irradiation and applied HV alongside gas-field response. Development `5a845cc6056c0e933ebad1da62ebb31997eb50ac` changes only manual, SVG and changelog. GUI controls checked against actual source; CLI instructions retained from verified workflow. Figure uses all ten actual central snapshot voltages from RPC-109, converted via E = |ΔV|/g with g=0.3 mm; kV/cm = V/30. Nominal 100 kV/cm, calculated irradiation plateau approximately 92.33 kV/cm. Three aligned axes display constant 3 kV, 0/600/0 Hz/cm² step program at actual applied events 20/120 s, and sampled central gap-averaged normal field; field connecting lines are guides only. No raw-data or simulation digest changes. PR #41 now points to new exact candidate; previous CI acceptance cannot substitute for new checks. CI at review: [{"id":49295538440,"name":"EQS regression suite","event":"pull_request","status":"in_progress","conclusion":null},{"id":49295538803,"name":"Documentation","event":"pull_request","status":"completed","conclusion":"success"},{"id":49295537961,"name":"Distribution checks","event":"pull_request","status":"completed","conclusion":"success"},{"id":49295529580,"name":"EQS regression suite","event":"push","status":"in_progress","conclusion":null}]. No additional simulation required for documentation-only change.

## Development-to-test promotion

All four exact development candidate workflows passed: documentation 49295538803, EQS PR 49295538440, distribution 49295537961 and EQS push 49295529580. PR #41 squash-merged successfully to test at `667f0ffc18aea879c1e16ddd84098b10ae8e3918`. Independently verified closed/merged PR and equality of the complete development/test tree `edd04047c38b16554a7293fde8186ee0b172e53f`. Development history and original producing revision remain preserved. Main-side differences are exclusively audit/interaction documentation. Opened PR #42 test → main; do not merge until exact test push and PR checks pass. No numerical changes, new runs or tags.

Test candidate checks at handover:

- Distribution checks (pull_request, 49297049882): in_progress
- EQS regression suite (pull_request, 49297047684): in_progress
- Documentation (pull_request, 49297047866): completed / success
- EQS regression suite (push, 49296989286): in_progress

## Test-to-main integration

All four exact test candidate workflows completed successfully (distribution 49297049882, documentation 49297047866, EQS PR 49297047684 and EQS push 49296989286). PR #42 merged at `0323872426e7ff18f1b76841f6797d6e483a144e` using a history-preserving merge commit under user authorization. Verified closed/merged PR, no open PRs, package version 0.2.0, complete development/test tree equality, and only audit/interaction documentation differences between accepted test and integrated main. No source, configuration or primitive payload changes introduced by integration. This exact merge commit is the intended release-tag target, subject to all post-merge CI passing. Retain the previous baseline tag. Tag and final permanent-branch reconciliation pending.

Post-merge CI at review: [{"id":49297675590,"name":"EQS regression suite","event":"push","status":"in_progress","conclusion":null},{"id":49297675518,"name":"Documentation","event":"push","status":"queued","conclusion":null},{"id":49297675654,"name":"Distribution checks","event":"push","status":"completed","conclusion":"success"}].
