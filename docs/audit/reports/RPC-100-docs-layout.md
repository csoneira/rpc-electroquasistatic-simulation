# RPC-100 | Documentation organization and cleanup

2026-12-14 UTC. User requested organizing docs and moving the awkward top-level scientific limitations file, explicitly requested integration into main and synchronization. This is administrative documentation work; no separate source-development branch or Codex packet.

## Disposition

- docs/README.md is now the sole visible top-level documentation file, an index describing every directory and its purpose.
- Move the living scientific register from docs/SCIENTIFIC_LIMITATIONS.md to docs/research/SCIENTIFIC_LIMITATIONS.md; preserve entire text, all SL-01–14 statuses, priorities, evidence and criteria. Only relative links to release, library and audit change by one parent level. Verified reverse link transformation recovers original text exactly.
- Add research, debrief and release indexes, improve article, library and audit navigation. Update root README, READINESS, AGENTS, CHATGPT_START_HERE and discovered links in RPC-086 and RPC-094 acceptance. Remove stale root README reference to nonexistent article/TODO.md; direct readers to actual manuscript index and research register.
- Keep article and debrief TeX, PDFs, Markdown corrections and figure sources. Remove these 17 regenerable LaTeX build intermediates from the tracked tip and ignore them for future builds. Original blobs remain in parent Git history; no history rewrite or scientific file deletion.
  - `docs/article/paper.aux`
  - `docs/article/paper.log`
  - `docs/article/paper.synctex.gz`
  - `docs/debrief/project_overview.aux`
  - `docs/debrief/project_overview.fdb_latexmk`
  - `docs/debrief/project_overview.fls`
  - `docs/debrief/project_overview.log`
  - `docs/debrief/project_overview.synctex.gz`
  - `docs/debrief/project_overview_slides.aux`
  - `docs/debrief/project_overview_slides.fdb_latexmk`
  - `docs/debrief/project_overview_slides.fls`
  - `docs/debrief/project_overview_slides.log`
  - `docs/debrief/project_overview_slides.nav`
  - `docs/debrief/project_overview_slides.out`
  - `docs/debrief/project_overview_slides.snm`
  - `docs/debrief/project_overview_slides.synctex.gz`
  - `docs/debrief/project_overview_slides.toc`
- Keep library as revision-independent scientific book, research as living register, release as revision-specific readiness, audit as technical evidence and coordination, interactions as append-only history, legacy as historical material, manual as public content, website as site tooling. Retain all these categories rather than merging distinct responsibilities.
- Historical text naming old paths remains untouched; old external links to the register must use the new path or historical revision. No root redirect stub; the docs index explains relocation. Search-based cross-reference review and changed-document link validation are scoped, not exhaustive historical link verification.

## Prior checkpoint and scope

RPC-099 exact merge ee057b7947e69dddbb2056801f010e08ddaa5017: post-merge regression 49264312696 passed (both Python versions), distribution 49264312615 passed, documentation 49264312595 build and deploy succeeded; deployment job 151566122574 reported success and environment URL https://csoneira.github.io/rpc-electroquasistatic-simulation/. Previous main c426986 CI 49264533348 passed. No browser-render verification performed here. No open PRs at review. refactor/root-tooling-layout fully merged (main ahead 3, behind 0, merge base b57093883d5341f3fe710a81367af75335c276a9); retained because deletion not specifically authorized. No new source, scientific config, data, result, tests, packaging or public-site content changes. No local execution; user can fast-forward clean checkout once after main publication. Local ignored files, stashes, tags, worktrees and scientific evidence not inspected or modified by ChatGPT.
