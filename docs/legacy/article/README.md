# Article workspace

[`paper_scheme.tex`](paper_scheme.tex) is the current manuscript source for TeXstudio. The focused prior-art and novelty boundary are documented in [`literature_comparison.md`](literature_comparison.md), and the archived numerical claims are audited in [`results_provenance_audit.md`](results_provenance_audit.md). Remaining figure and publication tasks are tracked in [`todo.md`](todo.md). The earlier Markdown version is archived under [`DONE/`](DONE/README.md).

Figures used by the draft are under [`figures/presentation/`](figures/presentation/). The finite 2D campaign outputs and supplementary plots are indexed in [`results_2d/`](results_2d/README.md). Keep rendered PDFs and LaTeX auxiliary files in `build/`; an existing PDF is retained there as a previous render and may not match the latest `.tex` source.

To render from this directory with pdfLaTeX:

```bash
pdflatex -output-directory=build paper_scheme.tex
```

In TeXstudio, set the compiler/output directory to `build/` if you want generated files kept in that folder.
