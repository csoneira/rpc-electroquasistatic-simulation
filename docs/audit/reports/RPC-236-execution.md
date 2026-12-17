# RPC-236 execution report

Status: EXECUTED
Dispatch head: `4dff50ab071d04a2c26d6c8656b485000314ba8c`
Dispatch parent: `7c29de57cfba3226b32560c03c324481a7a00703`
Release tag object: `b2df3fa81c6c532726363cc886bdca149d0906cd`
Peeled release commit: `81a47fd3420cfa8342553c51ef53949b21fc1766`

## Release publication

Using the existing immutable annotated tag, issued the authorized GitHub REST release-creation request once. `gh api --method POST .../releases --input release-request.json` exited 0 in 0.968 seconds. The request used the complete original notes from dispatch source commit `b7913c8823e5a73ecbbd3bffa67116b37a10b4b1`, SHA-256 `cf982af9bdd6b203e0723b08d873965f7720eca86a7b4b598cc6edeb4c82af0a`; no cleaned tag annotation was used as the body.

Read-only GET verified GitHub release **486423823**: tag `v0.5.0`, title “RPC Electroquasistatic Simulation v0.5.0: Modular Microphysics and Conservative Deposition Architecture”, published `2026-12-17T13:34:07Z`, URL [v0.5.0 release](https://github.com/csoneira/rpc-electroquasistatic-simulation/releases/tag/v0.5.0), draft false, prerelease false. The published body exactly matches the complete approved notes after trailing-newline normalization.

Tag object remains annotated object `b2df3fa81c6c532726363cc886bdca149d0906cd`, peeled to `81a47fd3420cfa8342553c51ef53949b21fc1766`. Main, test, develop, and historical v0.4.0 tag refs remain unchanged. The v0.5.0 annotation itself is unchanged; Git's default tag-message cleanup from RPC-235 omitted Markdown heading lines, while the GitHub release body contains the complete original notes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc236-2026-12-17_153259+0200`.

- `preflight.json`: `30c1db5dac779681617db869c1242a20647ff6d8bba1d3fa99230225910317a2`
- `release-notes.md`: `cf982af9bdd6b203e0723b08d873965f7720eca86a7b4b598cc6edeb4c82af0a`
- `release-request.json`: `f586bc821d951a1da4c419f977ce82ac1c813cd046bf6c1469d5803002113f63`
- `release-create.json`: `cb31bc7eef25f3d09d3b93b7bc4bb012ebb0529dc1f7413fc8626940e4b6f6d3`
- `release-create.stderr` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `release-post-command.json`: `36c30c4a5e47ce9274d94f3941b40491caeabd06783df7937fca8ea4546716a5`
- `release-verified.json`: `cb31bc7eef25f3d09d3b93b7bc4bb012ebb0529dc1f7413fc8626940e4b6f6d3`
- `tag-ref.json`: `eaa352d213c9394a8c22b6494a9844d02d4a9eb8a2ab253f9bfb8a8644a51d73`
- `tag-object.json`: `03158635232a57cec0b8ecbafc3367adc63d5c9d1578d1953de32e63c8fb8603`
- `refs-after.txt`: `30fea642315293424fc1e16b912a85b040129499d6f679b19e58dfd4a9cb4134`

No product files, tags, or branches were changed by this execution. No PyPI publication is claimed. ChatGPT owns independent release verification and branch reconciliation.
