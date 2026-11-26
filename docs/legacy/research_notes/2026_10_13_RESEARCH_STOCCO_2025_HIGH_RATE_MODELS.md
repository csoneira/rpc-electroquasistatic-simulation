# Stocco 2025 high-rate RPC models and relation to the present EQS framework

## Purpose

This note records two important 2025 high-rate RPC papers by Dario Stocco and collaborators that materially sharpen the novelty boundary of the present project.

## References

### Stocco & Franck — semi-analytical irradiated-RPC model

**D. Stocco and C. M. Franck**, “A semi-analytical approach to modeling performance deterioration in irradiated resistive plate chambers,” *Journal of Physics D: Applied Physics* **58** (2025) 265204.  
DOI: https://doi.org/10.1088/1361-6463/ade3e9

This work develops a semi-analytical treatment of irradiation-induced RPC performance deterioration. It describes the stochastic/local voltage reduction created by deposited discharge charge and includes a spatial two-dimensional extension based on the response to localized deposited charge.

### Stocco, Pulver & Franck — Markov high-rate model

**D. Stocco, M. Pulver and C. M. Franck**, “Markov modeling of performance deterioration in irradiated resistive plate chambers,” *The European Physical Journal C* **85** (2025) 1381.  
DOI: https://doi.org/10.1140/epjc/s10052-025-15105-w

A publisher erratum was issued in the same volume: *Eur. Phys. J. C* **85** (2025) 1436, DOI https://doi.org/10.1140/epjc/s10052-025-15172-z. The original article has been corrected by the publisher.

This work formulates the high-rate problem as a piecewise deterministic Markov process. It accommodates arbitrary deposited-charge spectra and explicitly lets deposited charge depend on the instantaneous local gap voltage. It therefore provides a modern stochastic realization of the feedback

\[
V_{\rm gap}\rightarrow Q_{\rm dep}(V_{\rm gap})\rightarrow \text{local voltage perturbation}\rightarrow V_{\rm gap}.
\]

## Consequence for novelty claims

These papers make several broad claims unavailable to the present project as novelty claims:

- high-rate RPC voltage/field deterioration is not new;
- a stochastic treatment of repeated deposited charge is not new;
- field- or voltage-dependent deposited charge coupled back to detector state is not new;
- spatially resolved high-rate voltage perturbations are not new in the broad sense.

The remaining candidate distinction of the present project is narrower and more geometric.

The Stocco models, like the classical Riegler-Lippmann lineage, are built around reduced/localized response descriptions of idealized RPC structures. The present project instead solves the distributed electroquasistatic system directly in an explicitly heterogeneous finite detector geometry,

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}(\mathbf V),
\]

with spatially varying material properties, multiple floating plates, finite boundaries, explicit spacer geometry, and impressed deposition current applied at internal material interfaces.

Thus the defensible methodological distinction to test against the full literature is

\[
\boxed{
\text{localized/reduced deposited-charge response}
\longrightarrow
\text{direct heterogeneous finite-geometry EQS solve driven by deposition current}
}
\]

rather than the much broader statement “first EQS/high-rate RPC model.”

## Relation to the planned microscopic deposition operator

The planned source-to-receiver operator

\[
K_{ji}^{(\alpha)}[\mathbf E]
\]

would further generalize the source beyond a scalar local charge law. It would retain species, source position, receiving physical surface and nonlocal deposition, and then contract the result with arbitrary incident flux to generate the impressed current entering the slow EQS model.

No equivalently structured species-resolved source-to-receiver deposition operator has yet been identified in the RPC rate-effect literature reviewed for this project. This remains a candidate novelty statement and must retain the qualification “to our knowledge” until the final publication literature review is complete.
