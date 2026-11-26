# Santonico–Cardarelli 1981 RPC reproduction

This case reproduces the active electrical stack of the original RPC introduced by
R. Santonico and R. Cardarelli, *Nucl. Instrum. Methods* **187** (1981) 377–380,
DOI `10.1016/0029-554X(81)90363-3`.

## Source-supported construction

The historical prototype is represented as:

- active area: 85 × 13 cm²;
- one 1.5 mm gas gap;
- two 2 mm Bakelite/HPL electrodes;
- Ar/isobutane 50:50 at atmospheric pressure;
- operating voltage about 10 kV;
- Bakelite bulk resistivity reported at order 10^10–10^11 Ω·cm for the first prototype;
- conducting paper on the HV side, about 1 MΩ/□;
- copper foil on the grounded outer electrode;
- 3 mm PVC between the HV foil and pickup strips;
- streamer-mode operation.

The canonical x-z simulator models the 13 cm transverse width explicitly. The
85 cm chamber dimension is the implicit out-of-plane direction. The external
conducting paper and copper foil are represented by the canonical Dirichlet
electrode surfaces at the outer Bakelite faces. The 3 mm PVC/readout package is
construction context and is not part of the active rate-loading EQS solve.

## Explicit modelling assumptions

The 1981 publication does not provide a field-dependent deposited streamer-charge
closure suitable for the present Step-1 interface. This case therefore **does not
reuse an avalanche q(E) LUT**. It uses a constant 500 pC deposited charge per
event as an explicit representative streamer-charge assumption.

Bakelite relative permittivity is set to 5.0 as a modelling assumption. The rate
campaign scans both 10^10 and 10^11 Ω·cm so the large historical resistivity
uncertainty remains visible rather than being absorbed into a fit.

This reproduction therefore tests the macroscopic EQS/rate-loading consequence
of the historical geometry and material range. It is not a microscopic streamer
simulation and should not be interpreted as an independent prediction of
streamer charge or efficiency.

## Run locally

First inspect the resolved campaign without solving anything:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/santonico_cardarelli_1981_scans.json \
  --scan santonico_cardarelli_1981_rate \
  --plan-only
```

Run the canonical simulator:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/santonico_cardarelli_1981_scans.json \
  --scan santonico_cardarelli_1981_rate
```

Then generate the requested geometry map, final potential map at 50 Hz/cm² and
10^11 Ω·cm, and rate-performance plot:

```bash
python scripts/studies/analyze_santonico_cardarelli_1981.py
```

Outputs are written under:

```text
legacy/PAST_RESULTS/phase_space/santonico_cardarelli_1981_rate/
results/analysis/santonico_cardarelli_1981/
```

The analysis step consumes the completed persisted campaign and does not rerun
physics.
