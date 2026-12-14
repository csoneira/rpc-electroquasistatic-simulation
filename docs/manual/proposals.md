# Defining a study

A proposal is the central configuration object. It identifies a scientific study and describes the fixed experiments to be resolved, executed and analysed.

## Concepts

| Concept | Meaning |
| --- | --- |
| Physical setup | Detector geometry, materials, charge closure and HV/irradiation programs |
| Computational setup | Dimension, mesh, numerical solver and stopping configuration |
| Abstract experiment | A paired physical and computational setup with variables to resolve |
| Fixed experiment | A fully specified combination of those variables |
| Phase-space region | The set of resolved fixed experiments |
| Run | A stored execution of some or all fixed experiments |

## Where inputs live

```text
configs/
  shared/
    physical/
    computational/
  specific/
    proposals/
      <proposal-id>/
        proposal.json
        setups/
          physical/
          computational/
```

The proposal defines the abstract experiments, fixed values or sweep axes, requested outputs and analysis entry points. Reusable defaults are in the shared configuration directories. Each fixed experiment resolves to its own WORLD and computational model.

Start by inspecting an existing proposal. Use a new study identifier for a modified scientific study rather than overwriting a reference configuration.

## Planning

```bash
make proposal-plan PROPOSAL=abbrescia_alice_direct_electrode DIMENSION=2D
```

Planning resolves the selected experiments without solving them. It is the appropriate first step before running a new configuration.

See [running simulations](runs.md) for execution controls.
