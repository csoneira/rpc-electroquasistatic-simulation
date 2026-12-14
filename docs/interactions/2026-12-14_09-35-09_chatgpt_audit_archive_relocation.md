# Audit archive relocation guidance

- UTC record preparation time: 2026-12-14 09:35:09 (observed clock).
- Agent: ChatGPT.
- User prompt: intends to save rpc-eqs-audit-artifacts in another directory for future reference and asks whether that is acceptable.

Confirmed that relocating the complete archive outside the visible home directory and repository is appropriate. Preserve directory structure and checksum manifests, record the new location privately, verify the copy before removing the original if moving across filesystems, and preferably maintain a separate backup. Normal simulator, regression and MkDocs operation do not require the historical audit archive. Old audit reports and standalone reproduction commands may reference the former absolute path and require adjustment if reused. The user will perform relocation; no destination specified, no local operation performed or verified, no deletion authorized. Repository main at ca7447d5f9013daf03cba3c736e04a974e486873; RPC-097 and earlier audit/housekeeping closeouts remain CLOSED. No Codex task.
