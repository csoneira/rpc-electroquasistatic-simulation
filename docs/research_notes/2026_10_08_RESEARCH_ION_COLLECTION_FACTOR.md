# Discarded asymmetric ion-collection sensitivity study

## Status

**Scientific status: rejected as a physical production model.**

An exploratory development branch introduced a scalar `ion_collection_factor` and used it to reduce only the positive-ion-side interface current while leaving the electron-side current unchanged. The study was useful as a mathematical sensitivity experiment, but the implementation is non-conservative for every `f_ion < 1` and was intentionally **not merged into `main`**.

Production `main` continues to use the historical conservative equal-and-opposite interface source and does not expose this discarded factor as a physical model parameter.

## What was tested

The deposited-charge closure `q_dep(E_eff)` itself was left unchanged. The exploratory source used

\[
j_{\rm av}(x)=\Phi(x)q_{\rm dep}(E_{\rm eff}(x)).
\]

For a gap whose positive ions drift to the lower interface, the diagnostic assignment was

\[
j_{\rm lower}=+f_{\rm ion}j_{\rm av},\qquad
j_{\rm upper}=-j_{\rm av}.
\]

If the field reversed, the ion and electron sides were reversed as well. The intended numerical convention was:

- `f_ion = 1`: all modeled positive-ion charge reaches the ion-collection interface;
- `f_ion = 0`: none reaches that interface while the full electron-side charge remains;
- intermediate values scale only the positive-ion side.

## Why the implementation is not physically admissible

For one modeled avalanche, the interface charge assignment is effectively

\[
Q_e=-q(E),\qquad Q_i=+f_{\rm ion}q(E).
\]

The net charge deposited on modeled detector nodes is therefore

\[
Q_e+Q_i=-(1-f_{\rm ion})q(E).
\]

For every `f_ion < 1`, this is non-zero. The missing positive charge was not represented by any gas-space-charge state, transport equation, outlet flux, or external neutralization current. Describing it as an unresolved reservoir does not close the modeled charge balance.

This matters especially for floating intermediate electrodes: an asymmetric net source can drive common-mode plate-potential shifts simply because charge is being added to or removed from the modeled detector-node system without the compensating path being represented. Large differences seen in exploratory fixed-versus-floating sweeps are therefore mathematical sensitivity results, not detector predictions.

## What remains useful from the experiment

The diagnostic exposed a useful design question: if a *real* physical mechanism could prevent a fraction of avalanche positive ions from being collected on the local resistive cathode while transferring that charge through another explicit boundary or external circuit, the local resistive loading could be reduced.

That observation motivated a separate charge-conserving research idea: forced flow fast enough to export some positive ions through a nearby gas outlet before local cathode collection. In such an open-system model the missing local cathode current would be an explicit ionic outlet current rather than vanished charge.

For an open active-gap control volume,

\[
Q_e+Q_{i,\rm cathode}+Q_{i,\rm outlet}=0.
\]

See `docs/proposals/2026_10_08_PROPOSAL_FAST_GAS_ION_CLEARING_IDEA.md` for the transport criterion, feasibility scale, literature context and attribution of that idea.

## Historical validation lesson

The exploratory Riegler sweep also exposed an important numerical distinction at zero incident rate. The stationary zero-rate reference of a resistive EQS model is the long-time passive conductive equilibrium, not necessarily the capacitive `t=0` initialization. The discarded branch corrected its validation script accordingly before the physical interpretation of `f_ion < 1` was rejected.

That numerical lesson is independent of the rejected source model, but no ion-collection sweep code from that branch is part of production `main`.

## Implementation policy

The production EQS model must continue to apply conservative equal-and-opposite avalanche interface currents unless an explicit charge-conserving transport or external-current path is introduced and validated.

Do not reintroduce a scalar asymmetric collection factor as a physical recombination, ion-transport, or gas-clearing model. Any future model that reduces local cathode collection must explicitly represent where the remaining positive charge goes and how the complete electrical charge balance closes.
