# Maintaining the prototype user manual

The public-facing documentation source is `docs/manual/`. Only that directory is included in the MkDocs build. Internal audit reports, interaction archives, manuscripts, historical evidence, configurations and results are not copied into the website.

## Local preview

Use a separate documentation environment to avoid changing simulation dependencies:

```bash
python3 -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install -r docs/requirements-docs.txt
python -m mkdocs build --strict
python -m mkdocs serve
```

Run these commands from the repository root. Generated HTML in `site/` and the documentation environment are ignored by Git.

## First GitHub Pages deployment

The repository is private. GitHub Pages availability depends on the GitHub plan, and a Pages site can be public even when its source repository is private. Confirm that the curated manual is suitable for the intended audience. Do not change repository visibility just to enable Pages.

After approving the documentation PR, enable **Settings > Pages > Build and deployment > Source > GitHub Actions**. The workflow `.github/workflows/deploy-documentation.yml` validates pull requests and publishes only from main, with the GitHub Pages artifact deployment mechanism. If Pages was enabled after the first main build, run the Documentation workflow manually from main.

Expected project URL: https://csoneira.github.io/rpc-electroquasistatic-simulation/

Verify successful build and deploy jobs and the actual published URL before describing the site as live.

## Content edits

Edit the Markdown files in `docs/manual/`. Navigation is defined in `mkdocs.yml`. Adding a page may require adding its navigation entry; normal content updates do not need simulation code or workflow changes. No site build runs a scientific calculation.
