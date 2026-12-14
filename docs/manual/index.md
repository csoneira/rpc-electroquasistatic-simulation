# RPC Electroquasistatic Simulation

A proposal-driven 2D and 3D electroquasistatic simulator for resistive plate chambers (RPCs) and multigap RPCs (MRPCs).

This prototype user manual introduces the supported workflow. It is intentionally short and will be expanded as the scientific and user documentation develops.

## What the simulator does

The model describes macroscopic electrical redistribution within a detector stack, including resistive and dielectric materials and irradiation-dependent charge deposition.

The workflow is organized around four stages:

```text
Define a proposal and resolve its fixed experiments
                     |
                     v
       Simulate each resolved physical WORLD
                     |
                     v
          Persist primitive simulation results
                     |
                     v
           Analyse the stored results
```

**Simulation advances physics; analysis never does.**

## Start here

| Task | Guide |
| --- | --- |
| Install and inspect the simulator | [Getting started](getting-started.md) |
| Understand the scientific inputs | [Defining a study](proposals.md) |
| Execute a proposal or resume a run | [Running simulations](runs.md) |
| Locate outputs and rerun analysis | [Results and analysis](analysis.md) |
| Run the introductory example | [Example 01: Irradiation and recovery](example-01.md) |
| Understand what has been verified | [Scientific scope](scope.md) |

This manual does not imply validation of every available proposal. Read the scientific scope before interpreting results.
