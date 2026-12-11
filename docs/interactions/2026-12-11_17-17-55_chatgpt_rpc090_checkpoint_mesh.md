# RPC-089 acceptance and RPC-090 checkpoint mesh identity correction

- UTC record preparation time: 2026-12-11 17:17:55 (observed clock, not prompt receipt).
- Agent: ChatGPT.
- User prompt: "continue".

Reviewed RPC-089 evidence at main `85290c1ff77bf700f1e653052c5e9ce9e67b1795`, passing main CI 48816646769, focused 39/6.08 s, full candidate 652/4 in independently retrieved PR job 150081103131 (49.01 s). Scoped P15 cooperating writer exclusion accepted on branch, no merge. Local total preparation/report time not captured; local artifacts not independently accessible.

Implemented P04 exact checkpoint coordinate validation in three files on same branch/draft PR #37, new candidate `a927f625c9ef94887b5d9050a65a3155bbb02488`. Loader retains saved axes, driver checks finite exact coordinate equality before state restoration using existing model. This deliberately requires mesh_nodes for direct checkpoint restore; no on-disk format change. Added five parametrized 2D/3D tests for valid continuation, synthetic same-shape coordinate corruption with updated checksums, and missing mapping. Synthetic corruption is not a real alternate-mesh solution. Candidate CI started, not yet accepted. Axis compatibility does not certify all controller/provenance fields or transactional recovery. Published bounded RPC-090 READY packet (single focused test command, 300 s active budget). No numerical advancement/config/data changes or merge. User can tell Codex continue.
