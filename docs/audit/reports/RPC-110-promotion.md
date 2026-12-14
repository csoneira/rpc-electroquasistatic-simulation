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

## Final CI and full-history figure refinement

Original merge 0323872426e7ff18f1b76841f6797d6e483a144e passed all post-merge CI (49297675654 distribution, 49297675518 docs, 49297675590 EQS). Before tagging, user requested denser Example 01 field plot. Retrieved actual reference NPZ bytes through GitHub at accepted development revision; decoded ZIP/NPY with CRC validation of all members. Verified history shape 514×812, 29×28 axes, central nodes x=15 mm z=3.0/3.3 mm, all 514 chronological finite states spanning 0–200 s, range 28.571293709959015–99.99999999926649 kV/cm, all ten snapshots matched history and RPC-109 numerical evidence. Source blob IDs history 553152bb7672f3fe1bc24eef32608200eda91e81, final 963955b7e7ae0757d40a1fc06ff7402dbcd7c217, snapshots ad793fb9c777d5e26ed942b1f5a5b15c15d22eac. No invented samples, interpolation to extra time points, simulation or raw-data changes. Replaced only SVG polyline with 514 actual field coordinates; retained ten snapshot markers, fixed HV/flux panels and nominal 100 kV/cm reference. Updated caption and changelog. Rendered appearance not independently inspected.

Reconciled development via merge 97d0aa2cdb164b66215f44b98ad00324c99fe840 preserving both histories and verified main product tree; test fast-forwarded to a5807028e29841f5afbef8a8abe8343031df01cb. New development 1b079b36ac2040c58e321f8f15627a722c3a9ff6; actual diff only CHANGELOG.md, docs/manual/example-01.md and docs/manual/figures/example-01-gas-voltage.svg. Verified remote SVG contains 514 vertices. Opened PR #43 → test. Exact new CI required before promotion; previous merge is superseded as prospective release-tag target. No tag yet. User's v0.2.0 authorization remains. After final documentation integration and main CI, use bounded annotated tag packet and reconcile branches. CI snapshot [{"id":49298970334,"name":"EQS regression suite","event":"pull_request","status":"in_progress","conclusion":null},{"id":49298970574,"name":"Documentation","event":"pull_request","status":"completed","conclusion":"success"},{"id":49298903798,"name":"EQS regression suite","event":"push","status":"in_progress","conclusion":null}].
