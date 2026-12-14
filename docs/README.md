# Project documentation

- [User manual](manual/index.md): introductory operational guidance.
- [Website maintenance](website/README.md): MkDocs configuration, local preview and deployment.

The maintained scientific reference is the ordered book in [`library/`](library/00_BOOK_GUIDE.md). It gathers the physical model, numerical principles, research evidence, literature, and lessons from development. It is intentionally independent of the current code layout and operational instructions.

The current article manuscript is in [`article/`](article/README.md). The previous documentation tree and earlier article drafts are preserved in [`legacy/`](legacy/README.md). `legacy/junk/` contains material deliberately excluded from the maintained reference because it is obsolete, highly circumstantial, or a duplicate. A migration register in `legacy/book_migration/` records document disposition; it is not part of the scientific book.

## Scientific limitations and open research

- **[Scientific limitations and research backlog](SCIENTIFIC_LIMITATIONS.md)**: prioritized open scientific/numerical questions, evidence and proposed resolution criteria.

## Production and release preparation

- [Production reliability review (RPC-086)](audit/reports/RPC-086.md): operational failure-safety and provenance verification.
- [Interaction archive](interactions/README.md): one record per user-agent exchange.
- [Release readiness and bounded validation gates](release/READINESS.md)
- [Proposal register and scientific disposition](release/PROPOSALS.md)
- [Production architecture and code map](release/ARCHITECTURE.md)
- [Audit and development records](audit/README.md), including [agent protocol](audit/coordination/AGENTS.md), [current handover](audit/coordination/CONTINUATION.md), reports and historical archives.
