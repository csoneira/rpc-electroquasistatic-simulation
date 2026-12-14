# Audit artifact retention question

- UTC record preparation time: 2026-12-14 09:33:24 (observed clock).
- Agent: ChatGPT.
- User prompt: asks whether rpc-eqs-audit-artifacts is needed in the home directory.

Reviewed RPC-095-inventory, RPC-096-acceptance, RPC-093-acceptance and CLOSED RPC-097 handover at main 9528a91c7b3c3471ab5dbaa2166b9d598f2420d8. Explained that external audit artifacts are not runtime or MkDocs dependencies, but some are unique scientific verification evidence. Last measured RPC-095 inventory was 230,562,111 logical bytes, predating subsequent evidence additions. RPC-053 unique production evidence ~84.1 MB; RPC-092 ~48.2 MB; RPC-086 ~45.4 MB; RPC-052 ~8.7 MB; RPC-084 ~6.2 MB. Candidate redundant package/source captures and repeated plan logs not yet verified disposable. Recommend retaining the archive in an organized external backup/archive location rather than visible home directory, maintaining original references through an index or compatibility symlink if needed, verifying checksums and backup before any removal. No local filesystem access, no new cleanup or move authorized or executed. No active Codex task. Prior audits and documentation deployment remain closed.
