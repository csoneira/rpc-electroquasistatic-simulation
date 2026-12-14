# RPC-099 | Root tooling integration

2026-12-14 UTC. User explicitly authorized merging PR #39 and reported successful local fetch and fast-forward to the previous main tip. Merged the exact verified candidate b57093883d5341f3fe710a81367af75335c276a9 via GitHub normal merge, after converting the draft to ready. Merge ee057b7947e69dddbb2056801f010e08ddaa5017, parents 98786e2990203b9dcc076a160027fa0e19473ed9 and b57093883d5341f3fe710a81367af75335c276a9; tree 201668c038a566e25e01dd06ee75f7677119b1f7.

## Acceptance evidence

Compared complete non-tree entries (path, type, mode, object SHA) from common base d314290393a816d479fc811fd62b103f0013dd48, pre-merge main and candidate. Seven main-only administrative changes, 19 candidate path changes, no overlaps. Exact merged tree union verified: 1,325 entries, zero unexpected differences. No changes in configs/, data/, results/, software/src/, software/tests/ or legacy/. Make implementation and documentation requirements byte-identical to their prior locations. Root files now .gitignore, MANIFEST.in, Makefile, README.md, pyproject.toml; MkDocs tooling under docs/website, packaging backend under software/packaging, Make implementation under software/orchestration. The explicit in-tree PEP 517 backend preserves scientific input bundling. Existing fingerprint includes pyproject.toml, so checkout digest changes conservatively; exact producing-revision resume policy remains.

Candidate CI:
- Regression 49263366002, Python 3.11 job 151562726136: 695 passed, 4 warnings, 52.08 s. Python 3.10 job 151562726716: 695 passed, 4 warnings, 57.71 s. Actual logs inspected.
- Distribution 49263365987: both current setuptools >=68 (151562725951) and minimum setuptools 68.0.0 (151562726311) successful. Direct and source-distribution rebuilt wheels each contain 234 exact canonical resources and matching Python source bytes, verified in logs.
- Documentation 49263366006 strict build success, PR deploy correctly skipped.

Post-merge exact revision workflows checked once after tree verification: Distribution 49264312615 completed/success; Documentation 49264312595 and regression 49264312696 in progress. Do not claim final deployment or post-merge regression acceptance until verified. No local execution or new scientific runs needed. This is organizational/software packaging validation, not new scientific validation.

## Remaining administrative work

PR #39 closed/merged; remote branch inventory main and refactor/root-tooling-layout (no others). Candidate branch is now fully included in main; branch removal not explicitly authorized by this merge approval. No branch deletion performed. User can synchronize principal checkout with clean normal fast-forward after this docs-only closeout, preferably after post-merge verification. User's previous local synchronization was self-reported, not directly observable. Do not create another local task merely to check CI, update a report or archive an interaction; ChatGPT owns remaining remote verification.
