# Status-demonstration data

This directory stores compact numerical outputs used by the project-status documents prepared for discussion with Mariana Petris at IFIN.

The current demonstration is a deliberately hybrid benchmark:

- three 0.3 mm gas gaps at 3 kV/gap, so the nominal gas field is 100 kV/cm;
- 0.35 mm resistive plates, representative of the multigap geometry used in this project rather than the single 3 mm plate of the historical Lippmann–Riegler timing-RPC benchmark;
- three 2 mm disk spacers with staggered centers at 40.0, 22.5 and 57.5 mm;
- glass relative permittivity 8 and resistivity `1e12 ohm cm`;
- the 0.3 mm Lippmann–Riegler microscopic `q(E)` curve, mapped from the documented approximately 970 mbar microscopic calculation to 1013 mbar by equal reduced field `E/p`;
- incident fluxes of 300 Hz/cm² and 10 kHz/cm².

The purpose is to demonstrate that a microscopic closure validated in the homogeneous planar limit can be inserted without modification into the heterogeneous multigap EQS model and can then produce a spatially resolved high-rate equilibrium around staggered spacers.

The stored equilibrium table is:

- `lippmann_like_staggered_mrpc_equilibrium_metrics.csv`

The calculation is reproducible with:

- `legacy/configs/studies/lippmann_riegler_demo/lippmann_like_staggered_mrpc_demo.json`
- `scripts/validation/run_lippmann_like_staggered_mrpc_demo.py`

## Interpretation limits

This is **not yet a calibrated prediction for a specific built DFH/IFIN MRPC**. It is an illustrative bridge between the validated Lippmann–Riegler planar closure and the heterogeneous multigap problem.

The most robust observables in this demonstration are the effective gap-field profiles, gap means and broad spatial modulation. Pointwise extrema immediately at sharp disk-spacer edges are mesh/contact-model sensitive and should not be overinterpreted without a contact-radius or three-dimensional study.
