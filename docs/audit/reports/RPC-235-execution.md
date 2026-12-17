# RPC-235 execution report

Status: PARTIAL
Dispatch: `b7913c8823e5a73ecbbd3bffa67116b37a10b4b1`
Main release commit: `81a47fd3420cfa8342553c51ef53949b21fc1766`
Main/test tree: `36eb80bfe6acd486ad1737f1194b4381acaa497d`
Tag: `v0.5.0`

## Preconditions

Authenticated Git and GitHub access succeeded. Main, test, and the historical `v0.4.0` tag matched the packet; main and test shared the verified tree. All three required main push workflows reported completed/success for the exact main SHA: regression run `50053280754`, distribution `50053280814`, and documentation `50053280382`. Before publication, local and remote `v0.5.0` tag refs were absent and the GitHub release lookup returned HTTP 404. The approved notes were extracted byte-for-byte from the dispatch commit, dated `2026-12-17`, SHA-256 `cf982af9bdd6b203e0723b08d873965f7720eca86a7b4b598cc6edeb4c82af0a`.

## Tag publication

Created and pushed an annotated, unsigned `v0.5.0` tag targeting exact main commit `81a47fd3420cfa8342553c51ef53949b21fc1766`. Remote tag object: `b2df3fa81c6c532726363cc886bdca149d0906cd`; peeled commit verified by Git and GitHub API. Historical `v0.4.0` object and peeled commit remain unchanged.

The tag annotation was created from the approved notes file. Git's default tag-message cleanup stripped Markdown heading lines beginning with `#`; no tag mutation was attempted after publication. The complete approved notes file remains preserved externally for the GitHub release body.

## GitHub release outcome

Release creation was attempted once with the packet's exact `gh release create ... --verify-tag ...` command. It exited 1 immediately: installed GitHub CLI is `2.4.0+dfsg1`, which reports `unknown flag: --verify-tag`. A post-attempt API lookup returned HTTP 404, so no GitHub release ID, URL, or publication timestamp exists. Per packet, the tag is preserved and the release command was not retried or replaced.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc235-2026-12-17_145313+0200`.

- `preflight.json`: `e63465508d071da8f078edd85c611e007c51a1e44bd5dbf8aac875c8f3c46b08`
- `release-notes.md`: `cf982af9bdd6b203e0723b08d873965f7720eca86a7b4b598cc6edeb4c82af0a`
- `tag-command.json`: `cb383648f2b31d0c242029b0750a1179261602d34ee2e11c632f04ffffa94fb7`
- `tag-ref.json`: `eaa352d213c9394a8c22b6494a9844d02d4a9eb8a2ab253f9bfb8a8644a51d73`
- `tag-object.json`: `03158635232a57cec0b8ecbafc3367adc63d5c9d1578d1953de32e63c8fb8603`
- `release-command.json`: `d608f964be035a0092467e2b5c52dd92fd23fa49d986acda857d2d33f9e1c812`
- post-attempt release 404 response: `c17104e5979743fef7f66227f0179e6659cb82440eb39a7ffa63bb09d14b02ec`
- `gh-version.txt`: `a821debdacc13180e3a5081a7160fac2fcb2f719549c942abee755255c161282`

No product bytes, branches, historical tags, or tag refs were changed after publication. ChatGPT owns deciding the next release-creation action for the already-published immutable tag.
