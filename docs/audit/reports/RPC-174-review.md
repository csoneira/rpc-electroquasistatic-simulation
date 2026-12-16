# RPC-174 — electrode acceptance and finite-feed input equivalence

Reviewed exact develop 7f2171742676fe3fbf1d68ed034dea8823b5d940, no open PRs; main/test observed unchanged at 590f34362e1714c8fc4c6d3914689ab5237ec5ae. Exact push CI run 49772214103: Python 3.10 job 153333584635, 821 passed, 1 failed, 4 warnings in 56.70 s; Python 3.11 job 153333585199, same counts in 50.23 s. Both logs inspected. Sole failure test_example_reference_analysis_is_portable_and_read_only, existing strict Example 01 producing simulation-input digest mismatch. All 99 microphysics cases pass on both versions, including seven electrode cases. Accept the corrected physical frame partition in the tested scope, not full physical validation.

## Finite-feed review and implementation

The existing 3D region helpers give finite-y support for conductive leads, insulation, source housing and detector. Fixed terminal points use the configured detector tap y and actual prescribed nodes. The existing physical metadata allowlist omitted electrical_branch, electrical_role and terminal even though the authoritative finite-feed WORLD uses these to distinguish branches, enclosure and terminal roles. Retain those identifiers in the existing common exporter, for both dimensions. This can change the development geometry digest where such metadata exist; no release format or solver modification.

Two actual 3D regression cases reuse the small active_rate_hv_turn_on external_feed_with_spacers proposal, already exercised by the existing coarse external-feed mesh regression. Centered and 0.4 mm offset feeds check finite depths independently from config, source object membership, complete material/role raster classification from public descriptors, exact terminal point support, actual current command separation, stale-state rejection and flux SI conversion. A synthetic prescribed-node-consistent trial verifies binding only; it is not a converged solution and no transient simulation is executed. Two new cases prepared, not run; 101 microphysics cases total, 99 previously passed. No 2D finite-feed numerical acceptance or clipped-feed equivalence is claimed. No reference bypass, release change or production algorithm change.

## Next

Verify exact new CI. Correct actual adapter mismatches without weakening assertions. Advance geometry-independent stage 01 only after acceptance, preserving the signed effective gap field and distinct current/Jacobian activity masks. Receiver authentication, clipped-feed coverage, 2D finite-feed checks, automatic integration and reference regeneration remain open.
