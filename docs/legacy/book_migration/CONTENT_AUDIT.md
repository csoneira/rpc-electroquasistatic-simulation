# Scientific book content audit

**Audit date:** 2026-11-25  
**Scope:** content of `docs/library/`, compared with the archived scientific, model, validation, proposal, publication, and tutorial notes.

## Decision

The book is intended as a faithful synthesis of durable scientific reasoning and project lessons, not a byte-for-byte replacement for the old documentation and not a record of one software revision. It should be usable as the primary reference for the physical model, the numerical ideas, the evidence produced during development, and the unresolved research questions. It is not sufficient as an operational guide to configure or run a particular version of the software.

The migration/source register was removed from the book and retained here as archival bookkeeping. The book's first chapter was recast as scientific scope and experiment logic; its numerical chapter now describes numerical principles rather than source files and current module ownership.

## Durable source material retained in the book

- Electroquasistatic approximation, Maxwell relaxation, multilayer modes, conductive and displacement current, and passive energy/passivity checks.
- The distinction between source-terminal voltage and detector-electrode voltage, finite feed paths, open-circuit behavior, and what an omitted supply model means physically.
- Charge-closure semantics, the difference between conditional and unconditional event charge, (q(E,P,g)), data provenance, and the assumptions involved in converting multigap charge to a one-gap value.
- Conservative source-to-receiver deposition matrices, species-resolved signed charge accounting, spacer interception, nonlocal response, and the future interface to microscopic avalanche calculations. The book explicitly says that this extensibility is not a completed external-microphysics coupling.
- 2D-versus-3D interpretation, nonuniform-grid weighting, mesh/time convergence, field statistics, numerical residuals, and validation hierarchy.
- Historical passive, planar, multigap, experimental-comparison, spacer, microgap, material, patterned-electrode, gas-flow, and mechanical study findings, with assumptions and maturity labels.
- Bibliographic records and the unresolved literature/citation questions identified during development.

## Important correction added during this audit

The archive's spacer-alignment review recorded that Akindinov et al. (2004) explicitly tested standard, non-staggered zigzag, and staggered zigzag fishing-line arrangements in ALICE MRPC-strip prototypes. The book now includes that prior art and its scope: global efficiency/time-resolution curves were broadly similar, while local scans found a small line-correlated efficiency loss in the non-staggered zigzag configuration that was absent in the staggered and standard arrangements. This is detector-response evidence, not a measurement of transient EQS fields or electrode charge relaxation. The distinction is central to a fair novelty claim.

The book also now states without ambiguity that the project has **not** yet demonstrated a scientifically complete, converged multigap irradiation prediction. The historical three-gap calculation exercised a local field-dependent source but did not establish a trustworthy multigap result; older aligned/staggered results remain conditional sensitivity studies.

## Content deliberately excluded from the scientific book

The following were not silently lost; they remain in the archive or operational software documentation because they describe a particular implementation state rather than durable scientific knowledge:

- Paths and responsibilities of Python modules, orchestration scripts, tests, GUI entry points, and analysis scripts.
- Exact proposal/configuration schemas, parameter names, current file locations for charge tables, command syntax, output paths, and transient directory diagrams.
- Machine-specific timings, memory values, solver crossovers, mesh point counts, and runtime-stop details. These are engineering benchmark records, not enduring scientific conclusions; retain them in the performance archive when useful.
- One-off plotting instructions, setup screenshots, generated files, old command transcripts, and detailed inventories of moved files.
- Statements that a particular proposal, pipeline, or backend is “currently active,” “production-ready,” or implemented in a named source path. Such statements go stale and should be maintained in software documentation if still needed.

The book retains general numerical lessons from performance work—cost grows steeply with node count, normalize metrics to a stated problem size, record peak memory, and benchmark matched physical setups—but not transient benchmark numbers.

## Remaining limits and possible additions

The book is not proof that every source in the legacy tree has been independently re-read. The bibliography audit identifies remaining exceptions, including exact primary-source documentation for historical L3 spacer registration and the IEEE thin-glass conference author byline. Some workshop citations remain incomplete. These are stated in the bibliography chapter/report rather than guessed.

The project-specific scientific results are summarized with caveats, but raw arrays, figures, and detailed provenance remain archival records rather than being duplicated into the book. Before publication, every numerical claim should be traced back to its source data and exact resolved experiment, and primary papers should be checked claim by claim. The historical results do not establish the intended high-rate staggered-spacer conclusion.

## Content checks performed

- Searched all active book chapters for source paths, Python filenames, Make commands, active proposal/configuration state, and current module claims; removed those implementation-specific passages from the book.
- Checked all relative Markdown links within the book: nine files checked, zero broken local targets.
- Reviewed the spacer-alignment source against the ALICE MRPC prototype paper and kept its observed detector response separate from the project's unmeasured EQS mechanism.
- Confirmed that the archive register is outside the book and that the documentation index no longer describes the book as an operational guide to the current repository state.
