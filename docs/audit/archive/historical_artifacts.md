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

## Mariana presentation exports

Main retains the historical presentation collection except for the fourteen large SVG exports listed in the [RPC-082 inventory](../reports/RPC-082-svg-inventory.tsv). Their exact blobs remain in the existing preproduction tag and pinned commit `53a092b75b5c439c57c612283fcb604ba8fefde6`; the selected files total 217,874,253 bytes (207.78 MiB). This reduces current working-tree size only. Git history, tags, and the remaining 63 collection files are unchanged.

For full presentation or LaTeX reproduction, retrieve the complete collection from the pinned revision outside the production checkout. With an empty destination directory in `DEST`:

```bash
git archive 53a092b75b5c439c57c612283fcb604ba8fefde6 \
  docs/legacy/publication/mariana_presentation_results/ |
  tar -x -C "$DEST"
```

The collection's [README](../../legacy/publication/mariana_presentation_results/README.md) records the same instructions. The historical presentation links the selected SVGs to individual GitHub blobs at the pinned commit to avoid inline-loading them from current main.
