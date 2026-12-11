# RPC-088 acceptance and RPC-089 writer exclusion correction

- UTC record preparation time: 2026-12-11 15:23:45 (observed clock, not prompt receipt).
- Agent: ChatGPT.
- User prompt: "continue".

Reviewed RPC-088 execution evidence at main `f8891f4d225b49f96df7d881312fe51e38a67d74`, passing main CI 48802424753, focused 52/9.06 s, full candidate 648/4 in independently retrieved PR job 150031980848 (47.96 s). Scoped P06 path-safety tests accepted on branch, no merge. Local total preparation/report time not captured; local artifacts not independently accessible.

Implemented P15 cooperating writer exclusion in three files on same branch/draft PR #37, new candidate `f6de364ba8685ac28eb8449ac8e932abf605c7ad`. Nonblocking Unix advisory directory lock on resolved run parent held throughout execution protects region/point output and shared timing CSV. Deliberate design decision: sibling runs sharing one parent now serialize by rejection, not waiting; explicit failure and descriptor-based release without stale lock markers. Added four test cases for same/sibling nested execution, failure release, separate-process exclusion/release. Candidate CI started, not yet accepted. No claim of protection against uncooperative writes, reader races, network filesystem limitations, hostile path mutation or transactional replacement. Published bounded RPC-089 READY packet (single focused test command, 300 s active budget). No solver/config/data modification or merge. User can tell Codex continue.
