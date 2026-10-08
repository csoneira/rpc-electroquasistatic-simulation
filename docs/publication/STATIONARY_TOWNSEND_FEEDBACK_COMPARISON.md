# Stationary Townsend-feedback comparison: metallic PPC vs Pestov-like counter

## Purpose

This case tests whether a finite stationary continuous-avalanche branch can be obtained from the existing Lippmann-Riegler avalanche-charge closure plus a reduced secondary-feedback law, without prescribing a critical field and without introducing an avalanche-activity time-evolution equation.

The test is deliberately a reduced mechanism validation. It does **not** claim that the effective secondary coefficient used here is a calibrated microscopic second Townsend coefficient.

## Feedback law

The Lippmann-Riegler lookup supplies the mean avalanche/event charge `q_LR(E)`. Define the effective reproduction number

\[
R(E)=\gamma_{\rm eff}\left[\frac{q_{\rm LR}(E)}{e}-1\right].
\]

For a literal single-electron Townsend avalanche with `q=eM`, this reduces to the classical form

\[
R=\gamma(M-1).
\]

Here `q_LR` is an event-level simulated charge closure with upstream primary-ionization and space-charge physics already folded in, so `gamma_eff` is explicitly an effective branching parameter.

A stationary avalanche activity `A >= 0` must satisfy

\[
A\,[R(E)-1]=0.
\]

Thus a nonzero continuous-avalanche branch requires

\[
R(E_*)=1.
\]

The critical field is therefore predicted by the combination of `gamma_eff` and the LUT:

\[
q_{\rm LR}(E_*)=e\left(1+\frac{1}{\gamma_{\rm eff}}\right).
\]

No `E_c` is supplied to the solver.

## Metallic chamber

For the ideal metallic PPC, the voltage source pins

\[
E=E_0=V_{\rm HV}/d.
\]

If `R(E0)<1`, the zero-activity branch is stable. If `R(E0)>1`, the zero-activity branch is unstable and a finite nonzero stationary avalanche would require `R(E0)=1`, which is impossible while the field remains pinned. The reduced avalanche model therefore reports

\[
R(E_0)>1 \quad\Rightarrow\quad \text{no finite nonzero stationary avalanche branch}.
\]

This is the stationary signature of runaway; the model does not attempt to predict the subsequent streamer/spark current.

## Pestov-like resistive chamber

For the registered Pestov-like detector, the local stationary electrical balance is

\[
I_{\rm gap}=\frac{V_{\rm HV}-E d}{R_{\rm plate}}.
\]

The avalanche current is

\[
I_{\rm gap}=A_{\rm patch}\,A\,q_{\rm LR}(E).
\]

On the positive stationary branch, `R(E*)=1`, so

\[
I_* = \frac{V_{\rm HV}-E_*d}{R_{\rm plate}},
\]

and

\[
A_* = \frac{I_*}{A_{\rm patch}q_{\rm LR}(E_*)}.
\]

Thus a finite resistance selects a finite activity/current amplitude once the feedback law selects the critical field.

## Nominal comparison

Parameters:

- gap: 0.1 mm;
- local patch: 1 mm2;
- applied voltage: 1200 V (`E0=120 kV/cm`);
- Pestov glass: `rho=1e9 ohm cm`, 1 mm thickness;
- pressure-mapped Lippmann-Riegler LUT at 1013 mbar;
- nominal `gamma_eff=1e-5`.

At 120 kV/cm the LUT gives

\[
q_{\rm LR}=0.0293871858\;\mathrm{pC},
\]

and therefore

\[
R(120)=1.83419>1.
\]

The value of `gamma_eff` that would place the threshold exactly at 120 kV/cm is

\[
\gamma_{\rm eff,crit}=5.4519864\times10^{-6}.
\]

For `gamma_eff=1e-5`, the predicted `R=1` field is

\[
E_*=115.4487544\;\mathrm{kV/cm}.
\]

The metallic chamber is therefore supercritical and has no finite nonzero stationary avalanche branch.

For the Pestov-like chamber the required voltage drop is about 45.5125 V. With the registered local resistance `R_plate=1e10 ohm`, the finite stationary branch is

\[
I_*=4.55125\;\mathrm{nA},
\]

\[
A_*=2.84064\times10^7\;\mathrm{Hz/cm^2}.
\]

The two detectors therefore behave differently under the same `q(E)`, `gamma_eff`, gap and applied voltage solely because the resistive chamber can lower its local gap field.

## Gamma sensitivity

The archived scan `reference_data/stationary_townsend_feedback_gamma_scan.csv` contains the exact values used below.

| gamma_eff | R(120 kV/cm) | predicted E* [kV/cm] | metallic PPC | Pestov-like chamber |
|---:|---:|---:|---|---|
| 3e-6 | 0.5503 | 125.3045 | zero activity stable | zero activity stable |
| 5.5e-6 | 1.0088 | 119.9301 | no finite nonzero stationary branch | finite R=1 branch |
| 1e-5 | 1.8342 | 115.4488 | no finite nonzero stationary branch | finite R=1 branch |
| 3e-5 | 5.5026 | 108.3941 | no finite nonzero stationary branch | finite R=1 branch |
| 1e-4 | 18.3419 | 101.7932 | no finite nonzero stationary branch | finite R=1 branch |

## Model scope and multiscale architecture

The discharge-feedback problem should be treated as a multiscale closure problem rather than by embedding a full streamer/spark calculation inside the slow EQS solver.

The project therefore separates two roles.

### Fast gas-discharge layer

The fast microscopic or reduced gas model is evaluated at a frozen macroscopic field. Its task is to provide constitutive information such as

\[
\boxed{
\mathcal F_{\rm fast}(E,\text{gas},\text{surface})
\longrightarrow
\{q(E),\;K(E),\;R_{\rm fast}(E),\ldots\}.
}
\]

Here:

- `q(E)` or the more general deposition operator `K(E)` determines how much charge is deposited onto detector surfaces by an event;
- `R_fast(E)` is a local reproduction/stability observable measuring whether a seed avalanche dies (`R_fast<1`), is critical (`R_fast=1`), or is self-reproducing (`R_fast>1`).

The present stationary test uses

\[
R_{\rm fast}(E)
=\gamma_{\rm eff}\left[\frac{q_{\rm LR}(E)}{e}-1\right]
\]

as a reduced exploratory closure. A future microscopic implementation may replace this with a more complete reproduction law including ion-induced secondary emission, photon feedback, metastables, detachment, or other mechanisms. The slow EQS architecture does not need to change when that closure is upgraded.

### Slow electroquasistatic layer

The slow solver remains

\[
\boxed{
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V
=\mathbf I_{\rm dep}.
}
\]

It evolves electrode and dielectric potentials, resistive voltage drops, deposited surface charge, and long recovery/relaxation times. It is not intended to resolve the sub-nanosecond avalanche multiplication, streamer head, plasma channel, spark temperature, or detailed discharge-current waveform.

The fast closure is therefore used by the slow model as an effectively instantaneous constitutive/stability test relative to the slow resistive timescale:

\[
\boxed{
\text{slow field state}
\rightarrow
\text{fast deposition/stability closure}
\rightarrow
\text{slow EQS update}.
}
\]

This is conceptually the same separation already used for the avalanche-charge or deposition closure: the slow model does not track every electron and ion microscopically; it consumes the net result of that fast physics.

## What instability means in this model

A supercritical fast closure does not mean that the EQS solver predicts the subsequent streamer or spark in microscopic detail.

Instead, if an ideal metallic chamber has

\[
R_{\rm fast}(E_0)>1,
\]

with its field pinned by the voltage source, the avalanche-only state is classified as unstable and there is no finite nonzero stationary avalanche branch within the reduced model. This is the appropriate stopping/validity statement:

\[
\boxed{
\text{metallic supercritical state}
\Rightarrow
\text{avalanche-mode solution unstable; fast discharge physics required beyond this point}.
}
\]

For a resistive chamber, the slow EQS degrees of freedom can respond to deposited current by lowering the local gap voltage. The solver can therefore determine whether the macroscopic detector state moves back toward

\[
R_{\rm fast}(E)\le 1.
\]

This stabilizing/quenching action of the resistive electrode is precisely within the scope of the slow model because it occurs through the macroscopic voltage-drop and charge-relaxation dynamics that the EQS equations are designed to resolve.

The intended project claim is therefore not that the slow solver predicts the microscopic streamer or spark. The intended claim is:

> Microscopic or reduced fast-discharge physics supplies a local stability closure, while the electroquasistatic solver predicts whether electrode polarization and resistive voltage drop keep the detector inside, or return it to, the stable avalanche domain.

## Why an avalanche-activity ODE is optional rather than fundamental

For stationary stability analysis, no additional differential equation for avalanche activity is required. The condition

\[
A\,[R(E)-1]=0
\]

is sufficient to distinguish the zero-activity branch from a possible finite continuous-avalanche branch.

A dynamical equation such as

\[
\tau_{\rm fb}\dot A=[R(E)-1]A
\]

may still be useful if one explicitly wants the transient growth/decay time, overshoot, oscillation, or quench trajectory. In that case `tau_fb` introduces additional fast-timescale information. It should not be required merely to determine whether a stationary avalanche state exists.

The preferred hierarchy is therefore:

1. **stationary stability closure:** use `R_fast(E)` with the EQS electrical balance;
2. **optional reduced transient feedback:** add an activity state only when transient discharge growth is itself an observable of interest;
3. **microscopic streamer/spark calculation:** use a dedicated fast plasma/transport model if the post-instability discharge waveform or streamer physics is required.

## Relation to the microscopic deposition program

The deposition matrix `K` remains the principal coupling object that injects real deposited charge into the EQS right-hand side. A future microscopic calculation can, however, return both deposition and stability information from the same frozen-field calculation:

\[
\boxed{
\mathbf E_{\rm bg}
\longrightarrow
\left(K^{(\alpha)},\;R_{\rm fast},\;\text{diagnostics}\right).
}
\]

`K` changes the slow field through deposited charge. `R_fast` classifies whether the assumed avalanche operating state is locally admissible. The two outputs have different mathematical roles and should not be conflated.

This makes the proposed architecture modular: a phenomenological `R_fast` can be used now for mechanism validation, a literature-calibrated closure can replace it later, and eventually a Garfield++/fluid/PIC-derived stability map can be supplied without changing the underlying EQS solver.

## Interpretation and limitation

This is stronger than the earlier `E_c`-prescribed mechanism test because the critical field is no longer an input. It is obtained by solving `R(E)=1` from `q_LR(E)` and `gamma_eff`.

It is still not a first-principles breakdown prediction because `gamma_eff` has not yet been independently calibrated to a microscopic secondary-emission process, and `q_LR/e` is an event-level effective charge rather than a literal single-electron Townsend multiplication factor. The present closure must therefore remain labelled **effective/phenomenological**.

The appropriate claim is:

> Given the Lippmann-Riegler avalanche-charge closure and an effective secondary-feedback coefficient, the stationary model predicts the feedback threshold field. Above that threshold an ideal metallic PPC has no finite nonzero stationary avalanche solution, whereas a Pestov-like resistive electrode admits a finite self-regulated branch by lowering the local field to the predicted R=1 condition.

The broader project-level interpretation is:

> The detailed microscopic development of a streamer or spark is outside the intended slow-timescale EQS scope. Detecting loss of avalanche stability is not outside that scope: it should enter through a fast constitutive/stability closure whose output is evaluated on the slow field state. The EQS solver then predicts the macroscopic stabilizing role of resistive electrodes without pretending to resolve the fast discharge itself.
