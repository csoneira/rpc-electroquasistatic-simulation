# Article workspace

[`paper_scheme.tex`](paper_scheme.tex) is the current manuscript draft for TeXstudio. Additions made during drafting are enclosed in square brackets. The earlier Markdown version is archived under [`DONE/`](DONE/README.md).

Figures used by the draft are under [`figures/presentation/`](figures/presentation/). Keep rendered PDFs and LaTeX auxiliary files in `build/`; an existing PDF is retained there as a previous render and may not match the latest `.tex` source.

To render from this directory with pdfLaTeX:

```bash
pdflatex -output-directory=build paper_scheme.tex
```

In TeXstudio, set the compiler/output directory to `build/` if you want generated files kept in that folder.
