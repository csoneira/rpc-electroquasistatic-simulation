# 1. Scientific scope and experiment logic

## 1.1 The problem

The project studies the slow electrical response of resistive plate chambers (RPCs), including multigap structures, under prescribed high-voltage and irradiation histories. Its scientific question is how conduction, dielectric storage, detector geometry, material interfaces, spacers, and deposited avalanche charge together determine the evolving potential and gas-gap field.

The model is electroquasistatic. It does not, by itself, simulate microscopic particle transport, avalanche fluctuations, readout signals, electromagnetic-wave propagation, breakdown, or mechanical deformation. Those require additional models and evidence. The distinction matters: a detailed field solution is not automatically a detector-efficiency or timing prediction.

## 1.2 What constitutes an experiment

An abstract experiment is defined by three connected ingredients:

1. **Detector physical model:** geometry and material properties, electrical contacts and feed, and the charge-deposition closure.
2. **Irradiation program:** spatial distribution and time dependence of incident particles.
3. **High-voltage program:** source-terminal conditions and their time dependence, together with the physical connection to the detector.

The abstract experiment also has computational choices that affect how it is represented and solved: dimensionality, spatial discretization, time integration, and convergence criteria. Physical and computational variables together define the experiment’s parameter space. A fixed experiment is one resolved point in that space. A proposal is the scientific request that selects one or more abstract experiments and fixed points, together with the observables needed to answer its question.

Geometry can therefore be a phase-space choice just as much as a scalar material property. A change from direct electrode bias to a remote source with finite feed, or from aligned to staggered spacer topology, changes the physical setup. A change in gap width can remain a parameter of one setup if the geometry is defined to support that variation. Fixed values are equally legitimate; not every property must be swept.

## 1.3 Simulation and analysis are distinct scientific operations

The simulation advances the primitive electrical state from specified initial and boundary conditions. Analysis interprets the resulting state history to calculate requested observables. This separation is scientific as well as organizational: a quantity should be stored during evolution only when it cannot be reconstructed reliably from the retained state and inputs, or when sampling requirements demand it.

Potential, geometry, material properties, boundary histories, source histories, and numerical provenance form the basis for later analysis. Electric field, effective gap field, reaction currents, and spatial statistics may be derived after the run when those inputs are sufficient. The requested outputs should follow the scientific question, not the convenience of a particular plotting routine.

## 1.4 A disciplined evidence chain

Every study should state the hypothesis, fixed conditions, swept variables, charge convention, spatial and temporal observables, and the evidence needed to distinguish competing explanations. A useful progression is:

1. Establish geometry, material assignments, contacts, and source/receiver charge accounting.
2. Verify passive response with deposition disabled, including the final stationary state and transient relaxation.
3. Verify a uniform planar irradiated limit against an independent calculation using the same charge closure.
4. Introduce one geometrical complication at a time, preserving matched controls.
5. Add realistic irradiation and source schedules, then quantify mesh, timestep, parameter, and model-form uncertainty.
6. Compare against independent measurements without reusing calibration points as validation points.

An initialization-only run can check that a proposed physical setup is constructible. It cannot validate transient evolution. A visually plausible map is evidence of neither numerical convergence nor physical accuracy.

## 1.5 Vocabulary used in this book

**Verification** asks whether the discretized equations are solved correctly. **Validation** asks whether the equations and inputs represent independent physical evidence. **Demonstration** means that a model path has been exercised, without implying convergence or validation. **Sensitivity study** measures how an output changes when a stated assumption or parameter changes. These terms are deliberately not interchangeable.

“Campaign” and “scan” may be used informally for a family of related experiments and its parameter exploration. They do not add a necessary conceptual level beyond a proposal containing abstract experiments and fixed points.
