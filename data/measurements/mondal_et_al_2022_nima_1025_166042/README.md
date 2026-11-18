# Mondal 2022 GIF++ digitized data

This directory contains experimental evidence from M. Mondal et al., NIM A
1025 (2022) 166042, arXiv:2201.00661. It is analysis/validation input and is
never consumed by `mrpc_sim`.

`metadata.json` records the citation, quantities, units, and known caveats.
The repository does not document the digitization method used for the two
figure-derived efficiency curves, so the metadata leaves it unknown.

Do not enter visually guessed points into the production CSV files. Keep the original digitization export if available and record the digitization tool/version in the commit message or a short note.

## Required file 1: `efficiency_vs_hv.csv`

Digitize all red points in Fig. 8, the low-rate muon efficiency versus applied chamber voltage.

```text
hv_V,efficiency_percent,efficiency_uncertainty_percent
8400,12.3,
...
```

Use voltage in **V**, not kV. Use efficiency in **percent**. If the publication does not provide readable error bars, leave the uncertainty field blank.

## Required file 2: `efficiency_vs_hit_rate.csv`

Digitize all red points in Fig. 11, the muon efficiency versus strip-hit rate at an applied HV of 9.5 kV.

```text
hit_rate_Hz_cm2,efficiency_percent,efficiency_uncertainty_percent
5500,91.5,
...
```

Use hit rate in **Hz/cm2**, not kHz/cm2.

## Optional file: `efficiency_vs_photon_flux.csv`

Fig. 10 can later be digitized for all four HV series. Suggested format:

```text
photon_flux_Hz_cm2,hv_V,efficiency_percent,efficiency_uncertainty_percent
18000,9200,...,
18000,9500,...,
...
```

This curve is secondary because the paper explicitly warns that incident photon flux is not equal to charged-particle rate in the gas.

## Current anchor and photon-flux settings

`independent_current_anchor.csv` records the reported 9.9 kV, 403 kHz/cm2,
16.7 nA/cm2 operating point used by the independent-current-anchored study.

`photon_flux_settings.csv` records the eight published photon-flux settings.
Pairing those settings row by row with the eight Fig. 11 strip-hit-rate points
is an inferred ordered-attenuator association, not a directly published
point-to-point mapping. That assumption remains explicit in the metadata and
validation output.

## Analysis policy

The rate-loading model uses an event-rate variable in `j = Phi*q_dep`. For the first comparison, Fig. 11 strip-hit rate is used as the experimental proxy for that variable, and this approximation must remain visible in figures and reports.

The low-rate Fig. 8 curve is used as the empirical detector-response function. The preferred validation direction is forward:

`EQS V_gap(rate) -> measured low-rate efficiency(V) -> predicted efficiency(rate)`.

Inverting efficiency back to voltage is only a complementary diagnostic and is rejected near the fitted plateau where the inverse is poorly conditioned.
