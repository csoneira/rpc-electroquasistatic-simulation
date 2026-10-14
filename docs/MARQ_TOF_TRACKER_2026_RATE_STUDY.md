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
configs/marq_tof_tracker_2026.json
configs/marq_tof_tracker_2026_scans.json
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
python scripts/run_phase_space_region.py \
  --catalog configs/marq_tof_tracker_2026_scans.json \
  --scan marq_tof_tracker_2026_rate \
  --plan-only
```

Run it:

```bash
python scripts/run_phase_space_region.py \
  --catalog configs/marq_tof_tracker_2026_scans.json \
  --scan marq_tof_tracker_2026_rate
```

Resume an interrupted campaign with:

```bash
python scripts/run_phase_space_region.py \
  --catalog configs/marq_tof_tracker_2026_scans.json \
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
results/phase_space/marq_tof_tracker_2026_rate/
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

## Interpretation rule

Do not compare the MARQ 30 Mcps beam rate or the total reaction rate directly to
these curves. The relevant quantity is the maximum local detector hit density
`Phi(x,y)` in Hz/cm².

Once a MARQ hit map is available, compare its hottest region with the simulated
curves. If the local occupancy remains in the tens of Hz/cm² regime, bulk
resistive loading should be small in this model. If local peaks approach the
several-hundred-Hz/cm² to kHz/cm² range, the simulated field loss becomes the
quantity to inspect quantitatively.
