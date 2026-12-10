# Historical study artifacts

The former `legacy/PAST_ARTIFACTS/` directory is no longer tracked at the tip of main. It is preserved in the existing annotated tag [v0.1.0-preproduction](https://github.com/csoneira/rpc-electroquasistatic-simulation/tree/v0.1.0-preproduction/legacy/PAST_ARTIFACTS), which points to commit `53a092b75b5c439c57c612283fcb604ba8fefde6`. The archived directory tree object is `6112f68ad585243c31d433e013d294cd58a8c01d`, containing 177 files (24725438 bytes). No history rewrite, tag movement or deletion of archived Git objects was performed. The tag is the verified scientific baseline; subsequent housekeeping does not change it.

The archive contains selected boundary, spacer geometry/material and MARQ study products, including manifests, raw arrays and figures. It is historical evidence, not a required production input. Older notes may reference the original path; interpret that path relative to the tagged revision. Retrieve only when needed, preferably outside the production checkout:

```bash
git fetch origin --tags
mkdir -p "$HOME/rpc-historical-artifacts"
git archive v0.1.0-preproduction legacy/PAST_ARTIFACTS/ |
  tar -x -C "$HOME/rpc-historical-artifacts"
```

This does not modify the working tree or sparse-checkout configuration. New simulation outputs belong in results/<proposal>/<run>/; keep important raw validation artifacts backed up separately. A full checkout of current main no longer needs a sparse-checkout exclusion for this directory. The old objects still occupy Git history storage; this change removes their working-tree footprint, not their historical storage cost.

The [frozen RPC-001–041 handover](CONTINUATION_RPC001_RPC041.md) and [superseded legacy agent notes](LEGACY_AGENTS.md) retain their original bytes and historical instructions. They are not active guidance.
