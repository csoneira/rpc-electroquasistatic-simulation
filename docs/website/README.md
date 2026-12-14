# Website maintenance

The public user manual lives in [`docs/manual/`](../manual/index.md). The MkDocs configuration and its dependencies live here, in `docs/website/`. Only the curated manual is published; the scientific reference, manuscripts, audit records, interaction archives, configurations and results are not included.

## Local preview

Run from the repository root, using a separate documentation environment:

```bash
python3 -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install -r docs/website/requirements.txt
python -m mkdocs build --config-file docs/website/mkdocs.yml --strict
python -m mkdocs serve --config-file docs/website/mkdocs.yml
```

Generated HTML in `docs/website/site/` and the documentation environment are ignored by Git.

## Deployment

The repository is public and GitHub Pages was enabled in RPC-097. The [Documentation workflow](../../.github/workflows/deploy-documentation.yml) validates pull requests and publishes changes to the manual or website infrastructure on main. The intended URL is https://csoneira.github.io/rpc-electroquasistatic-simulation/.

If a deployment must be repeated, run the Documentation workflow manually from main. Verify the build and deploy jobs and the published address.

## Content changes

Edit Markdown files in `docs/manual/`; navigation is in `docs/website/mkdocs.yml`. No documentation build runs a scientific calculation.
