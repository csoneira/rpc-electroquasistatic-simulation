# Development, testing and releases

Adopted 2026-12-14 at the user's request, following Alberto Fernández Suárez's recommendations on RPC-EQS development and maintenance. This is the current normative branch and versioning policy. Historical audit instructions referring to temporary development branches are superseded. On 2026-12-14 the user selected `develop` in place of `development`; historical records retain original branch names.

## Permanent branches

| Branch | Role |
| --- | --- |
| `develop` | All product implementation, exploratory work, corrections, tests, configuration and corresponding documentation. Small coherent commits. |
| `test` | Consolidated release candidates; validation and integration evidence. No independent product fixes. |
| `main` | Accepted, stable product snapshots; official tagged releases. Coordination and interaction records now live on develop. Historical administrative records remain preserved. |

Keep these three permanent branches. Do not routinely create or delete feature branches. Use bounded sequential ChatGPT/Codex ownership from the authoritative develop handover. Never force-push, reset, rewrite published history or circumvent repository permissions.

## Promotion

1. Implement changes in develop, including relevant unit tests, model regression tests and affected user documentation. Check the exact revision and preserve scientific provenance. Commit only coherent verified changes. Routine develop verification runs locally via bounded Codex packets; reuse accepted exact-source evidence. Hosted regression CI runs on test/main pushes, non-draft PRs targeting test/main, and manual dispatch.
2. Open a develop → test pull request when the batch is mature. Review the diff, exact source revision and CI; use a squash promotion to keep test's product history concise. Confirm the promoted product tree matches the reviewed develop snapshot, allowing only known historical coordination/archive differences. Preserve develop history and producing revisions.
3. Validate the exact test candidate: software unit/contract tests, model-reference comparisons, stored-result integrity, relevant distribution/manual checks, and targeted end-to-end execution when needed. Expensive research studies remain explicitly authorized, not automatic. A failed gate returns the task to develop; fix there and promote again. Do not weaken tests or adjust reference values merely to pass.
4. For a release, select its version, finalize package metadata, release notes and compatible reference artifacts on develop *before* final promotion. Release preparation is itself a product change. Test the final versioned snapshot, not an earlier revision. With explicit user approval, merge test → main using a history-preserving merge commit, verify the integrated product tree and post-merge CI, then tag the verified main commit. Never tag an unverified or failed release.
5. After release, reconcile the permanent branches with main: fast-forward test if possible; merge main into develop when necessary (preserve develop history and any authorized work). No rebase or force. Resolve conflicts explicitly and verify product identity before starting the next batch. Do not make test runs or handovers depend on a synchronized principal checkout. All new coordination records live on develop.

The rules are a project policy, not a claim that server-side branch protection is enabled. Promotion gates must be independently verified by the responsible agent. Existing CI is retained; no tests are removed or weakened.

## Local-first verification (2026-12-16)

ChatGPT prepares scientific design, code, tests and bounded execution packets. Codex executes the exact authorized revision in the registered local audit worktree using the existing validated environment, preserves raw evidence externally, publishes a compact result to develop and stops. Prefer focused regressions during development; run the complete suite locally at coherent checkpoints. Benchmark repeated runs on the same recorded hardware, environment and thread settings. GitHub Actions retains the cross-version suite for test/main pushes, non-draft promotion PRs and explicit manual dispatch. Distribution checks retain their path scope, main push and manual dispatch, and run on non-draft PRs targeting test/main. Manual scientific study workflows and documentation publication are unchanged. Do not trigger hosted CI merely to review an intermediate commit. Draft promotion PR checks may show skipped; they are not acceptance evidence. Verify exact successful gates before promotion, never relax existing reference or provenance checks. Workflow revisions propagate to test/main only by authorized promotion; do not move those branches just to change triggers.

## Verification categories

- **Software-based:** focused unit tests for functions/classes/modules, configuration validation, numerical contracts, CLI/GUI and persistence interfaces. Use the existing pytest suite; Python unittest-compatible tests are also acceptable. Prioritize important behavior rather than blanket coverage.
- **Model-based:** compare against accepted analytical benchmarks or previous genuine numerical reference results. Use the Example 01 reference/relocated analysis test and CLI/GUI reproduction evidence as the introductory example. Declare observables, units, inputs, mesh, times, tolerances and provenance. Same-environment exact reproduction is evidence, not a universal tolerance. Changed physics requires reviewed evidence and a genuinely regenerated reference, not silent replacement.
- **Integration:** combine planning, geometry, mesh, solver, raw store, analysis, documentation and distribution as applicable. Preserve current CI and distinguish regression verification from experimental validation, convergence and scientific certification.

## Semantic Versioning 2.0.0

Follow [SemVer 2.0.0](https://semver.org/). The declared user-facing compatibility surface is the documented CLI/Make commands and options, GUI workflows, accepted proposal/configuration schemas and units, persisted result and manifest formats, supported analysis entry points, and documented Python APIs. Internal implementation details are not public merely because they are importable.

| Increment | Meaning | Example |
| --- | --- | --- |
| MAJOR | Incompatible change to the declared public contract | 1.4.2 → 2.0.0 |
| MINOR | Backward-compatible functionality or deprecation | 1.4.2 → 1.5.0 |
| PATCH | Backward-compatible correction | 1.4.2 → 1.4.3 |

While major is zero, the project is in initial development; SemVer does not promise a stable public API. Project convention: use 0.MINOR.0 for substantial or incompatible pre-1.0 changes (document incompatibilities explicitly), and 0.MINOR.PATCH for compatible fixes. Do not declare 1.0.0 until the public contract and intended supported scope are accepted. A stable software release does not certify unresolved physics.

- `pyproject.toml` [project].version is the package-version authority. Use immutable annotated Git tags `vX.Y.Z` for official releases. Optional prerelease Git tag `vX.Y.Z-rc.N` maps to the Python package spelling `X.Y.ZrcN`; keep prerelease/release identity explicit. Never move or reuse a released tag.
- Each release note records version, date, exact Git revision/tag, changes, compatibility/migration implications, verification, limitations and reference provenance. A version number does not replace Git revision, simulation-input digest, resolved physical fingerprint or payload hashes.
- Read the current package version from pyproject.toml on the relevant branch, and the official released version from the immutable tag on main. Preserve v0.1.0-preproduction as historical baseline. Preserve the historical v0.2.0 numerical milestone tag (its package metadata was 0.1.0). The first release under this policy is prepared as 0.3.0; it becomes official only after final acceptance, integration and tagging. See [changelog](../../CHANGELOG.md).
- The simulation-input digest currently includes pyproject.toml. A version-only edit therefore changes it. Generate a genuine compatible reference under the final package metadata and review numerical comparisons before release. Never relabel old manifests, bypass strict provenance, or pretend a version-only change proves changed physics.

## Code and documentation

Prefer small, single-purpose functions, clear names, explicit units and concise docstrings for purpose, invariants, assumptions, nonobvious algorithms and public interfaces. Do not require exhaustive boilerplate for trivial implementation details. Keep configuration parameters understandable, validate dependent conditions and report actionable errors. Avoid proliferating independent software copies.

Maintain the user manual with each user-facing change, using executable named examples and genuine reference results. Keep installation, CLI, GUI, analysis and output-format instructions synchronized with the supported software. Avoid premature claims or obsolete instructions. The authoritative source remains this repository, with version tags identifying released snapshots.

No change to the 14 open scientific limitations is implied by these organizational rules.
