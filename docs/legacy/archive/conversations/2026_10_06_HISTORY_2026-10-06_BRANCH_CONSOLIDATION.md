# Branch consolidation record — 2026-10-06

## Canonical branch

`main` is the canonical integration branch for the project.

This record documents the deliberate consolidation of the three development lines that existed before the merge:

1. `feature/finite-gas-spacer-conductivity`
2. `feature/alice-250um-charge-model`
3. `refactor/deposited-charge-closure`

The goal was not to choose one historical branch wholesale. The newest compatible physics was retained and older branches were merged semantically where direct replay would have reintroduced superseded code.

## Finite gas/spacer conductivity branch

This branch was a strict descendant of the previous `main`, so it was fast-forwarded directly. It contributes the current production baseline, including finite gas and spacer conductivity, Lippmann-Riegler `q(E,gap)` machinery and validation, HV reaction-current reconstruction, Carboni production-EQS workflows, registry infrastructure, publication/reference material, and the current project handoff.

## ALICE 250 µm empirical-charge branch

This branch had diverged from an older `main`, so a blind merge would have overwritten newer physics. Its unique additions were ported onto the newer baseline and then recorded as a two-parent merge commit.

Retained novelties include:

- `alice_250um_empirical`, an absolute-field deposited-charge closure based on digitized ALICE-TOF measurements;
- `configs/validation/physics/test_physics_charge_models.json`;
- the 18-point 250 µm HV/charge-model regression;
- absolute-field charge-closure comparison plots and nominal-charge-versus-HV plots;
- ALICE-specific physics and scan tests;
- explicit provenance and interpretation notes in `docs/publication/ALICE_250UM_EMPIRICAL_CHARGE.md`.

The existing passive zero-source limit, tabulated low-field policy, finite-conductivity support, and Lippmann-Riegler LUT were retained rather than replaced by the older ALICE branch versions.

## Deposited-charge refactor branch

This branch represented an older implementation of the conceptual separation

\[
\Phi \rightarrow q_{\rm dep}(E) \rightarrow j=\Phi q_{\rm dep} \rightarrow \text{EQS}.
\]

Its direct code paths and configuration names had subsequently been superseded by `src/mrpc_sim/rate_loading.py` and the newer production solver, so those older files were not replayed over current code.

The non-superseded ideas were retained explicitly:

- `q_dep` is the unconditional mean transferred/deposited charge per incident particle, not merely a triggered-event conditional mean;
- the current scalar closure assumes no hidden explicit flux/history dependence at fixed field;
- custom deposited-charge models can be registered without changing the EQS solver;
- when no analytic derivative is supplied, the rate-loading layer can construct a numerical derivative for the Newton Jacobian.

These semantics are recorded in `docs/publication/DEPOSITED_CHARGE_SEMANTICS.md`, and the dynamic registration behavior is covered by an automated test.

## Conflict-resolution rule

When historical branches disagreed, the resolution order was:

1. preserve the newest production EQS and material model;
2. preserve validated physics and reference datasets;
3. add genuinely new constitutive closures and tests;
4. preserve conceptual insights from older refactors without restoring obsolete APIs;
5. make assumptions and provenance explicit in documentation.

This document is a consolidation record, not a substitute for the live code. The current `main` tree and its tests remain the executable source of truth.
