# Mondal 2022 GIF++ experimental-validation source audit

## Scope

This branch prepares an experimental validation of the repository's canonical EQS rate-loading model against:

M. Mondal, T. Dey, S. Chattopadhyay, J. Saini, Z. Ahammed, **Performance of a prototype bakelite RPC at GIF++ using self-triggered electronics for the CBM Experiment at FAIR**, *Nucl. Instrum. Meth. A* 1025 (2022) 166042, DOI `10.1016/j.nima.2021.166042`, arXiv:`2201.00661`.

The paper is used as the primary source. The purpose is to predict the rate-induced effective gas-voltage loss with the production EQS model and then map that voltage through the independently measured low-rate efficiency-versus-HV response.

## Directly reported chamber and operating inputs

From Sections 2–5 of the paper:

| Quantity | Reported value | Use in this branch |
|---|---:|---|
| Chamber | single-gap bakelite RPC | direct |
| Active/chamber size | about 30 cm × 30 cm | direct; only needed for total-current scaling |
| Gas gap | about 2 mm | direct |
| Electrode material | double-layer linseed-oil-coated HPL phenolic resin (bakelite) | direct |
| Electrode thickness | about 2 mm each | direct |
| Bulk resistivity | about 4×10^10 ohm cm at room temperature | direct |
| Gas | R134a:iC4H10:SF6 = 95.2:4.5:0.3 | direct metadata; not yet microscopic transport input |
| Relative humidity | 60% | direct; paper states this was used to stabilize HPL resistivity |
| Readout threshold | 50 fC | direct; important for interpreting efficiency |
| Muon beam | about 100 GeV/c | direct |
| Muon flux without gamma source | about 60 Hz/cm² | direct |
| GIF++ photon fluxes | 18, 40, 59, 87, 128, 187, 275, 403 kHz/cm² | direct, but **not** used as RPC avalanche rate |
| Efficiency definition | RPC hit within ±25 ns of timing peak / trigger count | direct |
| Low-rate efficiency | reaches about 95% at 9.0 kV; plateau roughly 9–10 kV | direct textual statement |
| Rate point at 9.5 kV | >90% near 6 kHz/cm² strip-hit rate; about 83% near 10 kHz/cm² | direct textual statement |
| Photon-flux endpoint at 9.5 kV | efficiency decreases about 92% → 67% from 18 → 403 kHz/cm² photon flux | direct textual statement |
| Dark current density | 0.07 nA/cm² at 10 kV | direct |
| Maximum current density with muon + highest photon flux | 16.7 nA/cm² at 9.9 kV and about 403 kHz/cm² photon flux | direct |

## Crucial rate-variable distinction

Mondal et al. explicitly state that converting incident GIF++ photon flux into charged-particle rate in the RPC gas requires detailed knowledge of photon interactions in the intervening materials. They therefore use **strip hit rate** as a proxy for the actual charged-particle rate when comparing to CBM requirements.

Accordingly this branch keeps separate names:

- `photon_flux_Hz_cm2`: incident GIF++ gamma flux;
- `strip_hit_rate_Hz_cm2`: measured readout-strip hit rate;
- `event_rate_Hz_cm2`: the rate entering `j = Phi*q_dep` in the EQS model.

The initial validation sensitivity study deliberately sets `event_rate_Hz_cm2 = strip_hit_rate_Hz_cm2` and labels this as a **proxy assumption**, not an experimentally established one-to-one mapping. A strip-hit rate can count multiple strips from one avalanche/cluster and therefore cannot by itself identify an unconditional charge per physical incident event.

## Quantities not directly specified well enough for a unique prediction

### Deposited charge per actual RPC event

The production model requires an unconditional mean deposited charge per modeled event,

`j = Phi * q_dep(E_eff)`.

The Mondal paper does not provide a directly usable unconditional `q_dep` versus field. The reported 16.7 nA/cm² current point is associated with the highest **incident photon flux** and a different HV (9.9 kV); it cannot be divided by the 9.5 kV strip-hit rate without additional assumptions about photon conversion, cluster multiplicity, thresholding, and charge response.

Therefore the first simulation is a constant-`q` sensitivity scan. No value is silently fitted to the measured efficiency loss.

### Bakelite permittivity

The stationary voltage-loss result is controlled by conductivity/resistivity and the imposed current source; the dielectric constant affects transients, not the final DC operating point. Because the paper does not report a chamber-specific dielectric constant, this branch does not claim a measured transient timescale.

### Gas conductivity

The initial stationary validation uses zero passive gas conductivity so that rate-induced voltage loss is isolated from the separate measured dark-current/leakage mechanism. The measured dark current is retained as an experimental diagnostic rather than hidden inside the avalanche source.

## Experimental curves required for quantitative validation

The numerical values should be digitized from the published curves rather than guessed from raster images.

### Required 1: Fig. 8, low-rate efficiency versus applied HV

Digitize every red data point from **Fig. 8** into:

`data/experimental/mondal_2022/efficiency_vs_hv.csv`

Columns:

```text
hv_V,efficiency_percent,efficiency_uncertainty_percent
```

The uncertainty column may be blank/NaN if no error bars are recoverable.

At the low-rate condition the resistive voltage drop is negligible on the scale of the HV scan, so this curve is used as the empirical response `epsilon_exp(V_gap)`.

### Required 2: Fig. 11, efficiency versus strip-hit rate at 9.5 kV

Digitize every red data point from **Fig. 11** into:

`data/experimental/mondal_2022/efficiency_vs_hit_rate.csv`

Columns:

```text
hit_rate_Hz_cm2,efficiency_percent,efficiency_uncertainty_percent
```

This is the primary experimental rate-capability comparison because the paper itself uses strip-hit rate as the proxy for charged-particle rate.

### Optional: Fig. 10

Fig. 10 contains efficiency versus **incident photon flux** at 9.2, 9.5, 9.7 and 9.9 kV. It is useful as a secondary cross-check, but it is not the preferred primary validation axis until photon flux is mapped to an RPC event rate.

## Intended validation logic

Primary forward comparison:

1. solve the Mondal geometry with the canonical nodal EQS model at 9.5 kV;
2. calculate `V_gap_eff(rate)` for explicit `q_dep` assumptions;
3. fit/interpolate the independently measured Fig. 8 curve;
4. predict `efficiency(rate) = epsilon_exp(V_gap_eff(rate))`;
5. compare against the digitized Fig. 11 measurements.

Complementary inverse comparison:

1. use the monotonic rising part of Fig. 8 to map measured efficiency back to an equivalent voltage;
2. compare `V_eff_inferred(rate)` to `V_gap_eff_EQS(rate)`;
3. do not invert points on/above the fitted efficiency plateau, where the inverse is ill-conditioned.

## Scientific status

Until the two digitized data files are supplied, this branch can validate the chamber geometry implementation and the EQS voltage-drop calculation, and can quantify sensitivity to `q_dep`. It **cannot yet claim experimental efficiency validation**.
