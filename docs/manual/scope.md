# Scientific scope

The simulator solves a coupled nodal electroquasistatic system of the form

```text
C dV/dt + G V = I_dep(V)
```

where the deposition term depends on irradiation and a phenomenological charge-deposition closure. This is a macroscopic electrical model, not an event-by-event avalanche simulation.

## Established reference scope

Representative direct-electrode 2D and bounded passive 2D/3D reference workflows have been verified. The software regression and representative numerical-equivalence checks establish preservation of the tested implementation behavior, not experimental validity of every available study.

## Modular microphysics (v0.5.0 candidate)

The physical charge response now uses absolute electric field, with SI field knots and physical derivatives. Normalized-field charge configurations are not supported; migrate only with an explicitly justified physical calibration. The modular input, deposition-profile, physical-kernel and output interfaces have scoped numerical verification, including independent planar/disk-excluded supports. External kernel and descriptor evaluations are explicit, not general implicit solver callbacks or new default runtime modes. Restricted tabulated disk endpoint integration is offline; excluded receiving mass is unassigned, not a validated spacer transport or sidewall-deposition law. Consult the [release plan](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/d0b1d9d338bfaf4864dcbaf15ee492f83efafa05/docs/release/V050_CONVERGENCE.md) and [full scientific limitations](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/d0b1d9d338bfaf4864dcbaf15ee492f83efafa05/docs/research/SCIENTIFIC_LIMITATIONS.md) for the exact scope.

## Important limitations

- One compact native finite-feed 2D cycle has passed independent discrete conservation and matched three-level temporal verification using experimental grouped split storage and growth settings. General finite-feed operation, other switching waveforms and default-policy accuracy remain experimental.
- Active 3D operation has not been established by the passive 3D verification.
- Mesh and domain convergence, particularly contact peak fields and line-end effects, require further study.
- Charge-closure calibration and extrapolation have a restricted validity domain.
- A fixed-time result does not by itself establish equilibrium.
- Electromechanical feedback and microscopic gain, efficiency and breakdown physics are not established by this electrical model.

Use finite-region metrics and profiles rather than assuming raw contact maxima are continuum-converged. Interpret results within the validated geometry, closure and operating conditions.

The repository's scientific limitations and readiness records provide the detailed, revision-specific evidence. This introductory manual does not supersede them.
