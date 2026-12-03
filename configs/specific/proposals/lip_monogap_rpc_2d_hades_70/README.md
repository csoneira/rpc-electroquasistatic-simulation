# Dedicated HADES comparison at 70 Hz/cm²

This proposal runs the three coating layouts at 1, 5 and 100 MΩ/□ with
the 2 m × 2 m campaign geometry and charge closure. The initial voltage
is prepared uniformly across the nine cases by interpolating between
archived 10 and 100 Hz/cm² endpoint arrays in log rate. Each point then
evolves at 70 Hz/cm² and independently satisfies the configured
equilibrium cut. The earlier saved-profile estimates use linear-rate
interpolation and remain a separate result.

From the checkout, with the original point stores available locally:

```bash
OPENBLAS_NUM_THREADS=1 python3 software/orchestration/run_hades_70.py \
  --output results/lip_monogap_rpc_2d_hades_70/NEW_RUN_ID
```

The runner validates source manifest hashes and endpoint physical
configuration before loading each seed. The two campaign WORLD labels
are reconciled for seed validation. The prescribed feed voltages are
reapplied when initializing each point. Results include signed terminal
currents, coating and gas-field metrics and comparison with the
archived estimates. Choose a new output directory for each run.

[Archived direct results](../../../../results/hades_reference_70_hz_cm2/direct/)
