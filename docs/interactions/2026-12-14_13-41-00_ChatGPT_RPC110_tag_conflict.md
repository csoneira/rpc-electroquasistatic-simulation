# ChatGPT interaction — RPC-110 recovery

UTC 2026-12-14 13:41 (conversation timestamp, minute precision; seconds placeholder 00).

User requested recovery via the official ChatGPT starting document and supplied previous handover describing PR #43, the 514-point Example 01 figure and planned v0.2.0 release.

Read remote protocol and handover from main `ecfadd7e6d9b05050d67332c63f8be34137c58ec`, release policy and RPC-110 report; verified branches, sole open PR #43, exact CI and tag refs. All three development checks passed. Discovered pre-existing annotated v0.2.0 tag (object d13509b0d60662914a658c68c3358841d96e6a88, target 322e0f6410cbe76d3d6c034eb00b927d57295975, 2026-12-03), older than the intended release and with package version 0.1.0. Current development 1b079b36ac2040c58e321f8f15627a722c3a9ff6 declares 0.2.0. Existing tag cannot be reused under policy. Recommended obtaining explicit approval for 0.3.0 and preparing genuine compatible reference because package metadata affects the simulation-input digest. PR #43 held open; no merge, tag change, source or data change, local test or new simulation. Published administrative report and replacement handover only. SVG visual rendering not independently checked. See [conflict report](../audit/reports/RPC-110-release-tag-conflict.md).
