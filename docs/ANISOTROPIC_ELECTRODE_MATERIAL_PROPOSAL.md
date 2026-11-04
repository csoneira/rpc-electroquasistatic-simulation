# Anisotropic electrode material study

**Status:** proposed future work; anisotropic material tensors are not yet a demonstrated production capability.

## Original request

> using a material for the electrode that has non isotropic conductance in the parallel direction (x,y) than in the depth, vertical, electrode to electrode direction (z). in other words: A POTENTIAL ELECTRODE MATERIAL THAT COULD HAVE DIFFERENT RESISTIVITY IN DIFFERENT DIRECTIONS, SO FOR EXAMPLE IN THE VERTICAL THE CONDUCTIVITY IS LOWER, SO WE PREVENT DISCHARGES, AND IN THE TRANSVERSAL IS HIGHER, SO WE DISSIPATE CHARGE MORE EFFECTIVELY. THIS COULD BE SIMULATED IN MY SOFTWARE BECAUSE THE CONDUCTIVITY AND CAPACITNACE ARE SPATIALLY DEFINED; create as well a proposal for this.

## Proposed study

### Purpose

Assess whether an electrode material with direction-dependent electrical properties can limit through-thickness current while allowing charge to spread laterally. The intended material has higher resistivity in the electrode-normal direction `z` and lower resistivity in the electrode plane `(x,y)`. The study would compare this anisotropic electrode with an isotropic reference under the same detector geometry, applied voltage, irradiation, and gas/spacer model.

The primary question is how this anisotropy changes the distribution and time evolution of electrode potential, gas-gap field, leakage current, deposited-charge response, and relaxation. Any claim that it prevents discharges must be tested separately against a defined breakdown or discharge criterion; the existing ohmic EQS model alone does not predict discharge inception or propagation.

### Physical model

For a material whose principal conductivity axes align with the detector coordinates, use a tensor constitutive law

\[
\mathbf J_{\rm cond}=\boldsymbol\sigma\mathbf E,
\qquad
\boldsymbol\sigma=
\begin{pmatrix}
\sigma_{\parallel}&0&0\\
0&\sigma_{\parallel}&0\\
0&0&\sigma_{z}
\end{pmatrix},
\qquad
\sigma_{\parallel}>\sigma_z.
\]

The corresponding resistivities are `rho_parallel = 1/sigma_parallel` and `rho_z = 1/sigma_z`, so the proposed material has `rho_z > rho_parallel`. If dielectric response is also anisotropic, represent it independently with a permittivity tensor `epsilon`, rather than assuming that conductivity and permittivity share the same anisotropy ratio. The EQS discretization must assemble directional conductive and capacitive couplings from these tensors.

The present production WORLD is two-dimensional in `x-z`, with `y` suppressed. It can represent the comparison `sigma_x = sigma_parallel` versus `sigma_z`; it cannot resolve variation along `y` or distinguish `sigma_x` from `sigma_y`. The first study should therefore assume in-plane isotropy, `sigma_x = sigma_y = sigma_parallel`. A three-dimensional model would be required to study separate in-plane principal directions or finite lateral current paths in both `x` and `y`.

### Important physical distinction

Higher in-plane conductivity spreads charge laterally. It does not by itself remove charge from the electrode. Net evacuation requires a defined path to a supply contact, edge, or other physical boundary. Likewise, lower through-thickness conductivity may limit a particular leakage path, but it can also slow voltage recovery, alter the stored charge, and increase or redistribute the gas field. Whether it reduces discharge risk depends on the full geometry, contacts, voltage supply, field enhancement, material strength, and discharge physics.

The study should therefore report **redistribution**, **current to each boundary**, and **field changes** as separate observables. It should not equate lateral spreading with charge dissipation or treat a reduction in bulk current as proof of discharge suppression.

### Required model capabilities

Spatially assigned scalar material properties are not sufficient for anisotropy: each cell currently needs directional constitutive data and the solver needs to use them in the appropriate face fluxes. Before the campaign, audit and, if needed, implement the following within the canonical WORLD and EQS path:

- A positive-definite conductivity tensor for electrode materials, initially diagonal and aligned with `x`, `y`, and `z`.
- Independent permittivity-tensor support if dielectric anisotropy is part of the candidate material description. Keep `sigma` and `epsilon` independently configurable and measured.
- Correct finite-volume assembly of normal conductive and displacement fluxes across cell faces, including material interfaces and nonuniform mesh widths.
- Configuration and provenance fields for principal-axis orientation, `sigma_parallel`, `sigma_z`, optional `epsilon_parallel`, `epsilon_z`, units, and measurement source.
- Current and charge diagnostics resolved by direction and boundary, with conservation checks when lateral current reaches a contact or domain edge.
- Validation against analytic layered/anisotropic resistor-capacitor problems and the isotropic limit. Setting `sigma_parallel = sigma_z` and `epsilon_parallel = epsilon_z` must recover the existing isotropic results within established numerical tolerances.

Do not approximate anisotropy by changing the scalar conductivity of whole geometric regions unless an explicit layered microstructure is being homogenized and its effective tensor has been independently justified.

### Geometry and boundary conditions

Use a fixed detector stack, spacer geometry, mesh, gas, and external-HV feed across the material comparison. Apply the anisotropic tensor only to the electrode material region under study. Document the material principal-axis orientation relative to the detector plane and the HV contacts.

The electrical contacts must be explicit. Compare at least the boundary arrangement relevant to the intended detector: for example, a defined edge contact or the existing geometric HV-feed route. Contact placement determines whether higher in-plane conductivity spreads charge toward a drain, merely redistributes it locally, or changes the source-to-electrode voltage drop. Keep contact geometry and source impedance fixed while varying material anisotropy.

### Scan design

First validate the tensor solver with a modest anisotropy-ratio scan

\[
\mathcal A_\sigma=\frac{\sigma_{\parallel}}{\sigma_z}>1.
\]

Use two controlled sweeps so the result does not depend on an arbitrary scalar normalization:

1. Hold `sigma_z` fixed and increase `sigma_parallel` to measure the effect of lateral spreading.
2. Hold `sigma_parallel` fixed and decrease `sigma_z` to measure the effect of through-thickness isolation.

Include the isotropic case as a shared reference. Only after the single-operating-point solver checks pass should the study expand over relevant applied-HV and uniform-flux ranges. Keep candidate material values tied to measured or explicitly hypothetical data; report the conductivity and permittivity tensors, temperature, frequency/timescale range, and measurement uncertainty.

### Measurements and analysis

For each material tensor and operating point, compare:

- electrode potential maps and through-thickness voltage drops;
- effective gas-gap field profiles, spatial percentiles, and field changes near spacers and contacts;
- lateral and vertical conductive-current components, including current delivered to each external contact;
- deposited-charge loading and its feedback on the field;
- equilibrium and transient recovery, including relaxation times and amplitudes where temporal runs are available;
- charge/current balance and sensitivity to mesh, contact representation, and domain size.

If discharge suppression is a target, define an observable that the model can support. A first reduced-order comparison may report field-based risk proxies over finite, physically resolved regions. A quantitative discharge claim requires an additional validated breakdown/inception model and should be treated as a later extension.

### Execution stages

1. **Material-data specification:** identify candidate anisotropic materials and obtain directional conductivity and, if relevant, permittivity measurements over the temperature and timescale range of interest.
2. **Constitutive and solver audit:** establish which tensors the current code can represent. Implement directional face coefficients only if absent, preserving the existing scalar path as the isotropic special case.
3. **Numerical validation:** verify analytic anisotropic slabs/networks, interface flux continuity, charge/current conservation, mesh convergence, and recovery of the isotropic reference.
4. **Controlled detector comparison:** run the two one-coordinate sweeps at fixed geometry and operating point; inspect fields and directional currents before launching broader campaigns.
5. **Operating-plane study:** if the controlled results are sound, scan the selected HV and flux ranges and analyze interactions between material anisotropy, rate loading, and spacer geometry.
6. **Discharge-risk assessment:** only after defining and validating a discharge criterion, determine whether any predicted reduction in field/current corresponds to lower discharge risk.

### Scope

This proposal concerns an effective anisotropic material description in the existing x-z EQS detector model. It does not specify a particular commercial material, guarantee that anisotropy prevents discharges, resolve a three-dimensional contact network, or model discharge plasma. Those claims require material data, additional physics, and validation beyond assigning spatial material properties.
