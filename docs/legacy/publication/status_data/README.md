# Status-demonstration data

This directory stores compact numerical outputs used by the project-status documents prepared for discussion with Mariana Petris at IFIN.

The archived demonstration is a deliberately hybrid benchmark:

- three 0.3 mm gas gaps at 3 kV/gap, so the nominal gas field is 100 kV/cm;
- 0.35 mm resistive plates, representative of the multigap geometry used in this project rather than the single 3 mm plate of the historical Lippmann–Riegler timing-RPC benchmark;
- three 2 mm disk spacers with staggered centers at 40.0, 22.5 and 57.5 mm;
- glass relative permittivity 8 and resistivity `1e12 ohm cm`;
- the 0.3 mm Lippmann–Riegler microscopic `q(E)` curve, mapped from the documented approximately 970 mbar microscopic calculation to 1013 mbar by equal reduced field `E/p`;
- incident fluxes of 300 Hz/cm² and 10 kHz/cm².

The purpose is to illustrate that the tabulated Lippmann--Riegler mean-charge closure can drive the heterogeneous multigap EQS model and produce a spatially resolved response around staggered spacers. The archived calculation ran for a fixed 120 s; it did not stop on equilibrium. Its stored field/charge means are unweighted averages over mesh columns and should not be interpreted as physical width averages. See the article's [`results_provenance_audit.md`](../../article/results_provenance_audit.md) before using these summaries quantitatively.

The stored summary table is:

- `lippmann_like_staggered_mrpc_equilibrium_metrics.csv`

The historical filename says “equilibrium”, but the file contains fixed-time endpoint summaries and unweighted mesh-column means. Do not treat it as a width-averaged equilibrium dataset.

The historical inputs and driver are archived at:

- `legacy/configs/studies/lippmann_riegler_demo/lippmann_like_staggered_mrpc_demo.json`
- `legacy/validation/run_lippmann_like_staggered_mrpc_demo.py`

The archived driver still expects the config at its pre-move path and uses an earlier runner API; it is provenance material, not a currently reproducible production command.

## Interpretation limits

This is **not yet a calibrated prediction for a specific built DFH/IFIN MRPC**. It is an illustrative bridge between the validated Lippmann–Riegler planar closure and the heterogeneous multigap problem.

The archived field-map figures show the qualitative effective-gap-field profile and broad spatial modulation. The CSV arithmetic means are not physical gap averages because the x mesh is nonuniform; pointwise extrema immediately at sharp disk-spacer edges are also mesh/contact-model sensitive. Recompute weighted observables from saved field data before using numerical spatial summaries.
