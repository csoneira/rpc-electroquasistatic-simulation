# RPC-099 | 2026-12-14

Status: **MERGED — post-merge verification pending**. Owner: CHATGPT. No local READY task. User authorized PR #39 merge. Exact candidate b57093883d5341f3fe710a81367af75335c276a9 merged as ee057b7947e69dddbb2056801f010e08ddaa5017; complete tree union 1,325 entries, no unexpected or protected-path changes. [Integration report](../reports/RPC-099-integration.md).

- Root now five conventional files; MkDocs docs/website, build backend software/packaging, Make implementation software/orchestration. Candidate CI all passed: 695 tests/4 warnings on both Python versions, 234 exact resources plus source bytes in both wheel types at both setuptools versions, strict docs build.
- Exact merge distribution CI 49264312615 passed; regression 49264312696 and documentation 49264312595 pending at inspection. ChatGPT to verify those, including Pages deployment. No local tests/simulations; no scientific validation changes. pyproject digest changes as designed.
- refactor/root-tooling-layout fully merged but retained (no deletion authorization). User may clean FF main after closeout; preserve stashes/tags/worktrees/results. RPC-098C closed.