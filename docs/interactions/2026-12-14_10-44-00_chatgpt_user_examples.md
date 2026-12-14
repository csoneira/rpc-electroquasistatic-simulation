# RPC-102 — Production-facing tutorial examples

- Timestamp: 2026-12-14 10:44 UTC (prompt minute from supplied local time 12:44 UTC+02:00; seconds unavailable).
- Agent: ChatGPT. Checkpoint: RPC-102.

## Prompt summary

Continue the interrupted conversation using the repository's official onboarding and authoritative state. Make the simulator easy to run and test for final users. Include a Geant4-style named example, available through GUI and CLI, with genuine precomputed results for immediate plotting/analysis and the ability to recreate geometry, mesh and full simulation. Include it in the user manual and keep proposals and results clean.

## Answer and actions

Read the official starting document, protocol, handover, release scope/proposals/architecture and scientific limitations; verified original main `f45f512e489ca7de903ac563aba2bc6f802c9f97`, successful CI 49267486472, no open PR and ChatGPT ownership at RPC-101. Reviewed Makefile, GUI, current manual and result-store/provenance architecture. Created branch `development/user-examples` and verified candidate `d699672134826332566a8b619563855c725e33b7` (seven changed files), draft PR #40. Candidate includes independent Example 01 proposal and physical/computational setup pair, readme, draft tutorial, narrow reference-run ignore exception and plan-only discovery regression; no solver or existing proposal/data changes. Example is a spacer-free planar single-gap direct-electrode 2D model, 3 kV, 0.3 mm gas, 3 mm glass, nominal 1e12 ohm cm, LUT, flux pulse 600 Hz/cm² from 20–120 s, fixed 200 s. These are selected teaching inputs, not measured validation; schedule newly chosen. Initial capacitive state is not assumed to be equilibrated.

The GUI and CLI use existing canonical orchestration. Reference results must be genuine, complete, relocatable and digest/checksum verified. Candidate CI 49268714265 and 49268777008 in progress at check; PR checks 49268776963/49268776945 succeeded. No local run, GUI launch, reference files or quantitative results produced by ChatGPT. Draft tutorial warns reference is pending. Main documentation-only handover authorizes bounded local Codex execution (RPC-102 execution packet); no merge or release publication, no source changes or production edits. Independent acceptance and public manual navigation remain pending.

## End-of-turn CI correction

Initial candidate CI 49268714265 and 49268777008 completed with failure. Python 3.11 push job 151581095581: 695 passed, 1 failed, 4 known warnings. The only failure was the exact old catalog-count expectation (29 versus 30); the new plan test passed. Suspended the first packet at main `23e11e63612e47678c0e82f900b4e76ff66869b3`; corrected the exact assertions to 30 proposals and 338 2D/208 3D fixed experiments, preserving the policy checks, at candidate `af8e75574e313d042d64b7127e8a6914ece41b53`. Reissued packet conditional on successful corrected-candidate CI; not yet executed. Draft PR #40 remains unmerged. No reference results, numerical execution or GUI walkthrough completed.
