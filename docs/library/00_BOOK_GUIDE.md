# RPC electroquasistatic simulation: scientific reference book

This book gathers the physical model, numerical principles, scientific evidence, research questions, literature, and lessons learned while developing an electroquasistatic RPC simulator. Its purpose is to serve as a durable source of study and scientific context. It is not a user manual for a particular software revision and does not define the present repository layout, configuration schema, command-line interface, or active run status.

Older source documents remain archived under [`../legacy/`](../legacy/README.md). An archival register records where source documents were moved; it is migration bookkeeping, not a chapter of the scientific reference.

For the living, revision-specific register of unresolved scientific questions and evidence gates, see [research](../research/README.md). The reference book remains a durable scientific synthesis rather than the active work register.

## Reading order

1. [Scientific scope and experiment logic](01_EXPERIMENT_LOGIC_AND_SCOPE.md) — model boundary, experiment concepts, and evidence discipline.
2. [Physical model](02_PHYSICAL_MODEL.md) — electroquasistatic equations, materials, geometry, irradiation, charge transfer, and HV feed.
3. [Numerical formulation and interpretation](03_NUMERICAL_METHODS_AND_INTERPRETATION.md) — conservative discretization, nonlinear evolution, dimensionality, and numerical checks.
4. [Tutorial: from Maxwell to the distributed RPC model](04_TUTORIAL_FROM_MAXWELL_TO_RPC.md) — derivation and physical reasoning.
5. [Verification, validation, and evidence](05_EVIDENCE_AND_LIMITATIONS.md) — what project calculations establish and where their limits lie.
6. [Research questions and lessons from development](06_RESEARCH_PROGRAM.md) — spacer registration, extension questions, and durable conclusions.
7. [Bibliography and data provenance](07_BIBLIOGRAPHY_AND_PROVENANCE.md) — literature context, evidence classes, and provenance principles.
8. [Bibliography verification report](08_BIBLIOGRAPHY_VERIFICATION.md) — identifier and metadata audit, method, and remaining citation exceptions.

## Scientific status language

- **Demonstrated** means that a calculation exercised a stated model path.
- **Verified** means that its numerical solution was checked against mathematical properties, analytic limits, conservation, or an independent numerical solution.
- **Validated** means that model predictions were compared with independent physical evidence under documented assumptions.
- **Proposed** means that the calculation or comparison remains future work.

These labels are not interchangeable. A successful run, a planned study, a proposal, or a visually clear map is not by itself verification or validation.

## Scope and maintenance

The book preserves durable scientific reasoning and material findings, including negative results and limitations. Exact software paths, command syntax, runtime settings, machine-specific performance numbers, transient repository structure, and point-in-time proposal status are excluded because they become stale and are not the objective of this reference. The executable software has its own operational documentation.

The book is a faithful synthesis, not a claim that every historical calculation is correct or publication-ready. Historical numerical results are retained only when their assumptions and limitations are stated. Bibliographic metadata checks do not replace full-text review of the exact claim for which a source is cited.
