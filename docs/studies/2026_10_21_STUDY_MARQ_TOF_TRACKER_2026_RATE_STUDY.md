# J-PARC MARQ TOF-tracker MRPC rate study

## Purpose

This study asks a narrow question: for the soda-lime-glass TOF-tracker MRPC
developed for the J-PARC MARQ program, at what **local hit rate in Hz/cm²** does
bulk-resistive loading begin to produce a significant gas-field loss?

The MARQ beam/reaction rate is not itself the MRPC local flux. The campaign is
therefore deliberately parameterized in local `rate_Hz_cm2` so that a future
GEANT or measured hit-density map can be compared directly with the simulated
rate-response curves.

## Source-backed detector configuration

The geometry is based on the published MARQ TOF-tracker prototype:

- single stack;
- 5 gas gaps;
- 0.26 mm gap thickness;
- six 0.40 mm soda-lime glass plates;
- 500 x 1000 mm² active area;
- 520 x 1020 mm² glass plates;
- 5 mm readout-strip pitch;
- R134a:isobutane:SF6 = 90:5:5;
- T-9188 carbon-tape HV electrode with surface resistivity of order 1e7 ohm/square;
- gas-gap spacing provided by 260 um fishing line in the published 2025 prototype.

Primary references:

1. N. Tomida et al., *Prototype TOF-tracker MRPC for timing and position
   measurement in the J-PARC MARQ experiment*, Nucl. Instrum. Meth. A 1077
   (2025) 170517, DOI 10.1016/j.nima.2025.170517.
2. R. Koike, RPC2024, *TOF-tracker MRPC prototype*.
3. N. Tomida, RPC2026, *Development of MRPCs for J-PARC and muography*.

The RPC2026 abstract also reports new printable PET HV electrodes,
double-sided-adhesive-tape gas spacers and a glass-only gas sealing technique.
The detailed RPC2026 slide deck was not available through the public
contribution page when this study was prepared.

## Explicit modeling assumptions

The following quantities are **not** claimed to be measured MARQ inputs.

### Applied voltage

The campaign uses 13 kV total across the five-gap stack, implemented as
`voltage_per_gap_V = 2600`. This is the documented operating scale of the
closely related MARQ carbonless five-gap prototype. Replace this value if the
exact TOF-tracker operating point from the RPC2026 presentation becomes
available.

### Bulk glass resistivity

A single MARQ bulk-resistivity measurement was not recovered. The scan therefore
uses

- 3e11 ohm cm,
- 6e11 ohm cm,
- 1.3e12 ohm cm,
- 3e12 ohm cm.

This is a sensitivity study, not a claim that every MARQ glass sheet lies in
that interval.

### Deposited avalanche charge

The canonical production `lippmann_riegler_qEg_lut` closure is used. The MARQ
0.26 mm gap lies inside the native 0.2--0.3 mm LUT gap range, which avoids the
large-gap extrapolation problem present in some historical RPC studies.
However, the LUT source/gas physics is not a MARQ-specific microscopic
measurement. The resulting rate threshold should therefore be interpreted as a
macroscopic EQS estimate conditional on this closure.

### Spacer geometry

The published prototype uses fishing lines, and RPC2026 reports adhesive-tape
spacer developments. Their complete transverse layout was not recovered.
Consequently the rate campaign is intentionally planar: the active width is
500 mm, the implicit out-of-plane depth is 1 m (matching the 500 x 1000 mm²
prototype active area), and no local spacer region is inserted.

This is appropriate for the first bulk-rate-capability question. It does **not**
predict local field distortions adjacent to a fishing line or tape spacer.

## Campaign

The scan is defined in:

```text
legacy/configs/studies/marq_tof_tracker_2026/marq_tof_tracker_2026.json
legacy/configs/marq_tof_tracker_2026_scans.json
```

It contains 32 points:

```text
rate_Hz_cm2 =
  0.013, 10, 30, 100, 300, 1000, 3000, 10000

rho_ohm_cm =
  3e11, 6e11, 1.3e12, 3e12
```

Each point runs to 20 s. This is intended to be long compared with the
order-of-second dielectric relaxation scale of the highest-resistivity
soda-lime sensitivity points, but convergence must still be checked from the
stored execution diagnostics before treating the final state as stationary.

## Run

Plan the campaign first:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_scans.json \
  --scan marq_tof_tracker_2026_rate \
  --plan-only
```

Run it:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_scans.json \
  --scan marq_tof_tracker_2026_rate
```

Resume an interrupted campaign with:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_scans.json \
  --scan marq_tof_tracker_2026_rate \
  --resume
```

Analyze the completed persisted results:

```bash
python scripts/studies/analyze_marq_tof_tracker_2026.py
```

The analysis script never reruns or advances the physics.

## Outputs

Canonical campaign store:

```text
legacy/PAST_RESULTS/phase_space/marq_tof_tracker_2026_rate/
```

Generated analysis:

```text
results/analysis/marq_tof_tracker_2026/
```

Expected files include:

```text
geometry_map.png
final_potential_1000Hz_rho_1.3e12.png
rate_performance.png
rate_performance.csv
field_loss_thresholds.csv
```

`rate_performance.png` normalizes the mean final gas field at each resistivity to
the lowest-rate point at that same resistivity. Horizontal markers at 5% and
10% field loss make the practical rate-capability scale visible without
pretending that field loss is identical to electronics efficiency loss.

## Completed campaign: 2026-10-14

The first full production campaign was completed on branch
`results/marq-tof-tracker-2026` at commit
`94d83ec2e4160b394c3949a681f1246d359f9470`, generated from implementation
revision `b69dd8ec00aba4c0e86cc642e6fa2be91d9d6e3d`.

Compact committed evidence is promoted under
`legacy/PAST_ARTIFACTS/marq_tof_tracker_2026_rate_study/`. The exact original raw campaign
commit remains reachable through the annotated tag
`archive/marq-tof-tracker-2026-results-2026-10-14`.

All 32 planned phase-space points completed successfully and the persisted
results were analyzed without rerunning the physics.

### Mean gas-field loss

The table below reports the mean final gas-field change relative to the
corresponding 0.013 Hz/cm² point at the same bulk resistivity.

| rho [ohm cm] | 30 Hz/cm² | 100 Hz/cm² | 300 Hz/cm² | 1 kHz/cm² | 3 kHz/cm² | 10 kHz/cm² |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3e11 | -0.022% | -0.072% | -0.212% | -0.674% | -1.796% | -4.313% |
| 6e11 | -0.043% | -0.142% | -0.415% | -1.268% | -3.078% | -6.380% |
| 1.3e12 | -0.093% | -0.303% | -0.860% | -2.416% | -5.037% | -9.172% |
| 3e12 | -0.210% | -0.670% | -1.789% | -4.303% | -7.804% | -12.132% |

For the `rho = 1.3e12 ohm cm` sensitivity point, which is useful as a
conventional-soda-lime reference scale, the model therefore predicts:

- negligible bulk loading at 30--100 Hz/cm²;
- less than 1% mean-field loss at 300 Hz/cm²;
- about 2.4% loss at 1 kHz/cm²;
- about 5.0% loss at 3 kHz/cm²;
- about 9.2% loss at 10 kHz/cm².

### First sampled field-loss thresholds

The first sampled points satisfying the 5% and 10% loss criteria are:

| rho [ohm cm] | first sampled >=5% loss | first sampled >=10% loss |
| ---: | ---: | ---: |
| 3e11 | >10 kHz/cm² | >10 kHz/cm² |
| 6e11 | 10 kHz/cm² | >10 kHz/cm² |
| 1.3e12 | 3 kHz/cm² | >10 kHz/cm² |
| 3e12 | 3 kHz/cm² | 10 kHz/cm² |

These are discrete scan thresholds, not interpolated physical turn-on points.

### Current-density / charge-feedback interpretation

The stored current densities show the expected nonlinear negative feedback from
the field-dependent `q(E,g)` closure. For example, at `rho = 1.3e12 ohm cm`,
the mean current density rises from about 0.039 nA/cm² at 30 Hz/cm² to about
1.01 nA/cm² at 1 kHz/cm² and 2.10 nA/cm² at 3 kHz/cm². Dividing the current
density by the incident rate gives an effective deposited-charge scale that
falls as the field sags. This reduces the resistive loading compared with a
constant-charge estimate.

This behavior is a consequence of the adopted production closure and should not
be interpreted as a direct MARQ avalanche-charge measurement.

### Numerical-status caveat

The campaign used a fixed-time stop at 20 s; it did **not** stop on an explicit
equilibrium criterion. For the highest-resistivity point (`3e12 ohm cm`) and
`epsilon_r = 7`, the simple dielectric relaxation estimate
`tau = rho * epsilon` is about 1.86 s, so 20 s corresponds to roughly 10.8
relaxation times. This makes the endpoint plausibly close to equilibrium, but
the stored diagnostics should still be inspected before labeling every endpoint
strictly stationary.

## Scientific conclusion

Within this canonical EQS model, the MARQ TOF-tracker does **not** show a bulk
rate-capability problem unless the **local detector hit density** reaches the
kHz/cm² regime.

For local rates in the tens of Hz/cm², the predicted resistive field loss is
negligible over the full resistivity scan. At several hundred Hz/cm² the loss is
still modest. Around 1 kHz/cm², measurable loading appears but remains moderate
for the 1.3e12 ohm cm sensitivity point. The first clear several-percent losses
occur at a few kHz/cm², with the pessimistic 3e12 ohm cm case degrading more
strongly.

Therefore the present calculation does **not** support treating the quoted MARQ
beam or total reaction rate as evidence of an MRPC rate problem. The decisive
missing experimental/simulation input is the maximum local TOF-tracker hit
density `Phi(x,y)` in Hz/cm². A MARQ GEANT hit map or measured occupancy map
should be compared directly with these curves.

The practical interpretation is:

- tens of Hz/cm²: no bulk-rate concern in this model;
- several hundred Hz/cm²: small loading, worth quantifying but not alarming;
- around 1 kHz/cm²: measurable but still moderate field reduction;
- several kHz/cm²: rate capability becomes a genuine design/performance issue;
- around 10 kHz/cm²: substantial field loss for conventional high-resistivity
  soda-lime glass.

This conclusion applies to the planar bulk-rate model. It does not include local
field perturbations near fishing-line or adhesive-tape spacers, detailed HV
sheet-resistance transport, electronics thresholds, or an experimentally
measured MARQ-specific avalanche-charge closure.

## Interpretation rule

Do not compare the MARQ 30 Mcps beam rate or the total reaction rate directly to
these curves. The relevant quantity is the maximum local detector hit density
`Phi(x,y)` in Hz/cm².

Once a MARQ hit map is available, compare its hottest region with the simulated
curves. If the local occupancy remains in the tens of Hz/cm² regime, bulk
resistive loading should be small in this model. If local peaks approach the
several-hundred-Hz/cm² to kHz/cm² range, the simulated field loss becomes the
quantity to inspect quantitatively.
