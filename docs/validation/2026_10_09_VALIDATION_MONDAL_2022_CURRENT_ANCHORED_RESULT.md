# Mondal 2022 GIF++ — independent-current-anchored validation

## Question

Can the measured loss of muon efficiency with irradiation rate in RPC-P3 be explained quantitatively by the macroscopic resistive voltage drop alone, once the source current is constrained independently of the efficiency-vs-rate data?

This note uses no Fig. 11 point to normalize the deposited-charge source.

## Independent experimental constraints

Primary publication:

- M. Mondal et al., *Performance of a prototype bakelite RPC at GIF++ using self-triggered electronics for the CBM experiment at FAIR*, NIM A 1025 (2022) 166042, arXiv:2201.00661.

Additional same-chamber source:

- Mitali Mondal, PhD thesis, *Development of Resistive Plate Chambers for muon detection system of the CBM Experiment at FAIR*, 2022, Chapter 5-6.

For RPC-P3 the sources report:

- one 2 mm gas gap;
- two approximately 2 mm HPL electrodes;
- nominal bulk resistivity about `4e10 ohm cm`;
- GIF++ gas `R134a/i-C4H10/SF6 = 95.2/4.5/0.3` with 60% relative humidity;
- eight incident-photon-flux settings: 18, 40, 59, 87, 128, 187, 275 and 403 kHz/cm2;
- maximum chamber current density `16.7 nA/cm2` at 9.9 kV under about 403 kHz/cm2 photon irradiation;
- MuCh-XYTER threshold 50 fC; the authors explicitly state that the threshold was chosen to keep frequent threshold crossings from consuming the usable self-triggered bandwidth;
- the ASIC is quoted as accepting about 10 million samples/s for 128 channels with one e-link;
- the measured rate-capability observable is the muon efficiency, with a hit accepted inside a +/-25 ns time window around the trigger correlation peak.

The thesis additionally reports a mean **induced signal charge** of about 77 fC for RPC-P3 at 9.8 kV using MANAS/MANU readout in a cosmic-ray measurement. That quantity is not identified with the EQS deposited charge: it is an induced readout charge, measured with a different electronics chain and a slightly different gas mixture.

The GIF++ thesis description states that the angular-correction filters are designed to make the photon distribution uniform over a plane, with the flux changing primarily with distance from the source rather than x-y position. Therefore a factor-three discrepancy cannot simply be assigned to an intentionally strong lateral irradiation gradient without additional evidence.

## Current anchor as an unconditional incident-gamma source

Using the full reported current density as a conservative photon-induced source current gives

```text
q_gamma,eff = j / Phi_gamma
            = 16.7 nA/cm2 / 403 kHz/cm2
            = 0.0414392 pC / incident gamma.
```

This is an unconditional effective source charge per **incident gamma**. It is not the charge of one detected avalanche.

At the reported nominal resistivity, the same current corresponds to the planar electrode drop

```text
DeltaV = j * rho * t_total
       = 16.7 nA/cm2 * 4e10 ohm cm * 0.4 cm
       = 267.2 V.
```

At the 9.9 kV current-anchor operating point this implies an effective gap field of about 48.164 kV/cm.

## Field dependence used for the forward prediction

The repository Lippmann-Riegler `q(E,g)` LUT is native only to 0.1-0.3 mm gaps; its 2 mm branch is explicitly provisional. Here its **field-dependence shape only** is used. The 2 mm LUT is multiplied by one normalization factor such that it reproduces the independent 16.7 nA/cm2 / 403 kHz/cm2 current anchor at the anchor effective field.

Numerically:

```text
raw 2 mm LR value at anchor field = 0.164919 pC
current-derived q_gamma,eff        = 0.0414392 pC/gamma
normalization factor               = 0.251270
```

No efficiency-vs-rate datum is used to determine this factor.

The nonlinear 9.5 kV calculation uses the production EQS source Jacobian and Newton/backtracking continuation.

## Result

At the highest 403 kHz/cm2 photon setting, the independent-current-anchored calculation predicts

```text
Vgap(EQS)       = 9447.82 V
DeltaV(EQS)     = 52.18 V
predicted eff.  = 96.55 %
```

where the efficiency is obtained by passing `Vgap(EQS)` through the independently digitized low-rate Fig. 8 response.

The corresponding digitized Fig. 11 efficiency is approximately

```text
measured eff. = 65.02 %.
```

Inverting the low-rate Fig. 8 response gives

```text
Veff inferred from efficiency = 8679.94 V
apparent voltage loss          = 820.06 V.
```

The forward efficiency RMSE over the eight irradiation settings is about 17.73 percentage points.

## Robust upper-bound check independent of the LR shape

The conclusion does not depend on trusting the provisional 2 mm Lippmann-Riegler slope.

Take an intentionally extreme assumption: at 9.5 kV and 403 kHz/cm2, retain the entire `16.7 nA/cm2` current measured at the *higher* 9.9 kV operating voltage. With the reported `rho = 4e10 ohm cm`, the maximum Ohmic drop is still only 267.2 V:

```text
Vgap = 9500 - 267.2 = 9232.8 V.
```

The independently measured low-rate efficiency response gives approximately 96.3% efficiency at that voltage, still far from the measured approximately 65%.

Equivalently, to obtain the 820 V apparent shift with a current density no larger than 16.7 nA/cm2 would require

```text
rho >= 1.23e11 ohm cm,
```

about three times the reported nominal value.

Because the reported 16.7 nA/cm2 value was measured at 9.9 kV, while the rate-efficiency curve is at 9.5 kV, treating 16.7 nA/cm2 as available at 9.5 kV is already conservative: a lower applied voltage would normally not imply a larger avalanche current.

## Interpretation

The present evidence does **not** support interpreting the full Fig. 11 efficiency degradation as a direct measurement of effective gas-field loss through the simple global Ohmic model.

The electrical EQS model is consistent with the measured-current constraint; the problem is that the measured current and reported electrode resistance do not provide enough voltage drop to move the independently measured low-rate efficiency curve from approximately 96% to approximately 65%.

Possible additional contributions that should be investigated before claiming an EQS failure include:

1. the actual in-situ HPL resistivity under the exact GIF++ temperature/humidity conditions differing substantially from the nominal quoted value;
2. electronics/DAQ effects in the self-triggered MuCh-XYTER chain at high background rate;
3. threshold/time-window effects: the 50 fC threshold and +/-25 ns efficiency window make the reported efficiency an electronics-level observable, not a direct field probe;
4. microscopic/local effects not represented by a uniform planar macroscopic source, including space charge or recovery effects;
5. uncertainty in pairing the digitized Fig. 11 strip-hit-rate points with the eight published photon attenuation settings.

A strong point against a simple large x-y irradiation-gradient explanation is that the GIF++ angular correction filters are explicitly designed to produce an approximately uniform photon distribution over a plane.

## Charge-spectrum cross-check

The thesis mean signal charge of about 77 fC at 9.8 kV is useful evidence that RPC-P3 was operated at low readout gain. It should **not** be inserted directly as `q_dep`:

- it is an induced signal charge at the pickup/electronics;
- it is conditional on detected cosmic-ray signals and a 10 fC analysis cut;
- it was measured with MANAS/MANU electronics;
- some events saturated the electronics dynamic range;
- the gas composition differed from the GIF++ mixture.

Therefore it is retained as an independent qualitative charge-scale check, not as the EQS source normalization.

## Reproduction

The current-anchored study is implemented in:

`python scripts/validation/run_mondal_2022_current_anchored_gamma.py`

Key outputs are:

- `current_anchored_gamma_qE_scan.csv`
- `current_anchored_gamma_comparison.csv`
- `current_anchored_efficiency_vs_gamma_flux.png`
- `current_anchored_Veff_vs_gamma_flux.png`
- `current_density_field_sag_consistency.png`
- `current_anchored_gamma_qE.png`
- `current_anchored_gamma_summary.txt`

The branch workflow runs the baseline, generic field-dependent closures and this independent-current-anchored calculation together.
