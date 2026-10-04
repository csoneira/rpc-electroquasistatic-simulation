# Microscopic generation of the deposition matrix \(K\)

> **Purpose:** Collect the practical microscopic-simulation plan for obtaining the species-resolved deposition matrix used by the slow EQS model. This note complements **EQS_AND_DEPOSITION_MATRIX_FORMALISM.md**, which contains the Maxwell-to-nodal derivation and the mathematical definition of \(K\).

## 1. Target microscopic output

The slow EQS model does not need the full microscopic trajectory history as its coupling variable. It needs the real signed charge that ultimately crosses gas/material boundaries.

For source column \(i\), receiving surface bin \(j\), and species \(\alpha\),

\[
K^{(\alpha)}_{ji}
=
\text{mean receiving-surface charge density in }j
\text{ per incident particle in }i.
\]

The preferred physical units are

\[
\boxed{
[K^{(\alpha)}_{ji}]
=
{\rm C\,m^{-2}\,particle^{-1}}.
}
\]

The microscopic model therefore has one principal responsibility:

\[
\boxed{
\text{given a frozen background field and one incident particle, determine where each carrier species deposits its charge.}
}
\]

## 2. One incident particle is one microscopic event

The source unit should not be an artificial independent electron seed placed at each gas-mesh point.

One incoming particle creates correlated primary-ionization clusters along a track,

\[
\{(x_k,y_k,z_k,t_k,n_k)\}_{\rm primary}.
\]

Those clusters belong to the same event and can interact through the common avalanche space-charge field. They should therefore be evolved together.

For event \(m\) in source column \(i\):

1. choose the incident position \(x_0\) within the source bin;
2. generate the primary clusters along the full particle track;
3. evolve avalanche multiplication, attachment, diffusion and transport;
4. include the self-consistent avalanche space-charge field where the microscopic method permits it;
5. follow the relevant electron, positive-ion and negative-ion populations through their physically relevant collection stage;
6. record the material surface and receiving bin at which each carrier terminates.

The microscopic electric field is

\[
\boxed{
\mathbf E_{\rm micro}(\mathbf r,\tau)
=
\mathbf E_{\rm bg}(\mathbf r)
+
\mathbf E_{\rm SC}(\mathbf r,\tau).
}
\]

The slow background field \(\mathbf E_{\rm bg}\) is frozen throughout one microscopic event.

## 3. Relevant simulation components

A realistic implementation can combine tools according to their strengths.

### Primary ionization

TrackHeed or Geant4 can provide realistic primary-cluster positions, multiplicities and energy deposition along the incident track.

### Gas transport coefficients

Magboltz can provide quantities such as

\[
v_d(E),\qquad
\alpha(E),\qquad
\eta(E),\qquad
D_L(E),\qquad
D_T(E),
\]

and other transport information required by the microscopic avalanche model.

### Microscopic avalanche transport

Garfield++-style microscopic tracking can provide electron trajectories, ionization/attachment histories, avalanche size, arrival times and endpoint coordinates. Ion drift can be added for positive and, where relevant, negative ions.

### Self-consistent avalanche space charge

A particle-in-cell (PIC/PIC-MCC), fluid, or other self-consistent field method is the more direct route when the avalanche's own charge density must modify the field dynamically,

\[
\rho_{\rm av}
\rightarrow
\mathbf E_{\rm SC}
\rightarrow
\alpha,\eta,v_d,D
\rightarrow
\rho_{\rm av}.
\]

The microscopic method used for final production should be chosen according to the required fidelity and computational cost.

## 4. Minimal endpoint record

For construction of \(K\), the minimal useful per-carrier endpoint information is

\[
\boxed{
(\alpha,q,x_{\rm end},y_{\rm end},z_{\rm end},t_{\rm end},{\rm boundaryID}).
}
\]

Here \(\alpha\) identifies the carrier species and boundaryID identifies the glass/spacer/material surface on which it terminates.

The endpoint is then binned into receiving surface cell \(j\). For example,

- electron endpoint: add signed charge \(-e\);
- positive-ion endpoint: add \(+e\);
- negative-ion endpoint: add \(-e\).

This is the quantity relevant to the slow EQS source.

Induced Ramo/weighting-field charge and readout current are valuable detector observables, but they are **not** the deposition quantity to inject into the EQS model.

## 5. Monte Carlo estimator for one column of \(K\)

Let event \(m\) deposit signed species charge \(Q_{j,m}^{(\alpha)}\) in receiving bin \(j\). For \(N_i\) events in source column \(i\),

\[
\left\langle Q_j^{(\alpha)}\right\rangle_i
=
\frac{1}{N_i}
\sum_{m=1}^{N_i}
Q_{j,m}^{(\alpha)}.
\]

With receiving surface area \(A_j^{\rm surf}\),

\[
\boxed{
K_{ji}^{(\alpha)}
=
\frac{1}{A_j^{\rm surf}}
\left\langle Q_j^{(\alpha)}\right\rangle_i.
}
\]

For a finite source bin, incident positions should normally be sampled uniformly,

\[
x_0\sim U(x_i^-,x_i^+),
\]

so that the Monte Carlo directly estimates the source-bin-averaged conditional response.

The source-bin width is therefore genuine spatial coarse-graining, not an extra quantity to divide out of \(K\).

## 6. Conversion to the slow source

For source-bin flux \(\Phi_i\) and physical source area \(A_i\),

\[
R_i=\Phi_iA_i.
\]

Then the continuum/discrete-surface interpretation is

\[
j_j^{(\alpha)}
=
\sum_i
\Phi_iA_iK_{ji}^{(\alpha)}
\]

and

\[
I_j^{(\alpha)}
=
A_j^{\rm surf}
\sum_i
\Phi_iA_iK_{ji}^{(\alpha)}.
\]

The explicit construction of a continuous \(j\)-field is **not numerically required** if the coupling is already discretized consistently. One may go directly from \(K\) to the receiving-bin currents \(I_j^{(\alpha)}\), then assemble/project those currents onto the nodal right-hand side. The current-density form remains useful because it is the clean continuum interpretation and a mesh-robust diagnostic quantity.

After signed species summation and projection onto nodal degrees of freedom,

\[
\mathbf I_{\rm dep}
\]

enters

\[
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep}.
}
\]

The EQS state is not updated after every microscopic event. Many statistically independent particle events are accumulated at the same frozen background field to estimate \(K\), and one slow EQS step represents their mean effect.

## 7. Nonuniform source mesh

The dominant microscopic cost is approximately

\[
N_{\rm source\ bins}
\times
N_{\rm events/bin}.
\]

There is no reason for all source columns to have equal width.

Near spacers, where the background field bends strongly and deposition destinations can change quickly with incident position, source bins should be narrow.

Far from spacers, where the field and response vary slowly, source bins can be wider.

A more physical refinement indicator can be based on the local background-field structure, for example combinations of

\[
|E_x|,
\qquad
|\partial_xE_z|,
\qquad
|\partial_xE_x|,
\]

rather than only geometric distance from the spacer.

## 8. Source and receiver meshes should be independent

The source discretization controls resolution of incident-particle position.

The receiver discretization controls resolution of the deposited surface pattern.

These need not be identical:

\[
N_i\neq N_j.
\]

It can therefore be efficient to use relatively coarse source columns in bulk regions while retaining a fine receiving mesh to resolve the detailed deposition distribution.

## 9. Translational reuse in bulk regions

Far from the spacer, approximate translational invariance may hold:

\[
\boxed{
K_{ji}^{(\alpha)}
\approx
K_{\rm bulk}^{(\alpha)}(x_j-x_i).
}
\]

Then one or a small number of representative bulk kernels can be computed and translated, while explicit microscopic calculations are reserved for the spacer-perturbed region.

A useful conceptual decomposition is

\[
\boxed{
K
=
K_{\rm bulk}
+
\Delta K_{\rm spacer},
}
\]

with \(\Delta K_{\rm spacer}\) localized around the spacer influence region.

This can also provide a microscopic definition of spacer influence length from the spatial decay of \(\Delta K_{\rm spacer}\).

## 10. Adaptive Monte Carlo statistics

Different source columns need not use the same event count.

A practical strategy is:

1. run an initial moderate sample for every required source column;
2. estimate statistical uncertainty on the relevant deposited-current observables;
3. add events only in columns whose uncertainty is too large.

Spacer-adjacent columns may require more statistics because rare spacer hits, destination switching, or strongly skewed charge distributions can matter disproportionately.

The stopping criterion should be tied to the uncertainty propagated into the **macroscopic deposited current or field**, not merely element-by-element relative uncertainty in \(K\).

## 11. Reuse across slow EQS steps

Recomputing the complete microscopic response after every slow field step would be unnecessarily expensive.

For source region \(\Omega_i\), define a local background-field change measure such as

\[
\boxed{
\delta_i
=
\frac{
\|\mathbf E^{(n+1)}-\mathbf E^{(n)}\|_{\Omega_i}
}{
\|\mathbf E^{(n)}\|_{\Omega_i}
}.
}
\]

Recompute the microscopic response for source column \(i\) only if

\[
\delta_i>\delta_{\rm tol}
\]

or if another chosen local field descriptor leaves the interpolation domain.

This makes the microscopic calculation adaptive in both space and slow time.

## 12. Offline response database and interpolation

A longer-term acceleration strategy is to precompute a microscopic response database and interpolate during the slow simulation.

In undisturbed bulk regions, the response may be parameterized largely by a small set of variables such as the local normal field \(E_z\).

Near a spacer, the deposition response depends on a richer local field geometry. Candidate descriptors may include

\[
E_x,\quad E_z,\quad
\partial_xE_x,\quad
\partial_xE_z,
\]

or a compact representation of the complete local field patch.

The database/interpolator must be validated against explicitly recomputed microscopic events, particularly near spacer surfaces.

## 13. Useful diagnostics beyond \(K\)

The microscopic simulations should preserve diagnostic quantities that help validate the physics and guide mesh refinement:

\[
Q_e,\qquad Q_+,\qquad Q_-,
\]

maximum avalanche population,

\[
N_{\max},
\]

electron collection time, ion clearing time, lateral deposition width, charge spectra, and a measure such as

\[
\max
\left(
\frac{|\mathbf E_{\rm SC}|}{|\mathbf E_{\rm bg}|}
\right).
\]

A particularly useful spacer observable is

\[
\boxed{
P_{\rm spacer}^{(\alpha)}(i)
=
\frac{
\text{species-\(\alpha\) charge terminating on spacer surfaces}
}{
\text{total deposited species-\(\alpha\) charge}
}.
}
\]

Its variation with incident position provides a direct microscopic measure of the region in which the spacer changes carrier destinations.

## 14. Microscopic definition of an inter-event influence area

The present Poisson overlap argument uses an effective interaction area as a toy parameter. A microscopic simulation can replace that arbitrary area with a field-based definition.

For a residual ionic field perturbation, define

\[
A_\epsilon(t)
=
{\rm Area}
\left[
\frac{|\Delta E_{\rm ion}(\mathbf r,t)|}{E_0}
>
\epsilon
\right].
\]

For flux \(\Phi\), an integrated overlap measure is

\[
\boxed{
\Lambda_\epsilon
=
\Phi
\int_0^\infty
A_\epsilon(t)\,dt,
}
\]

with corresponding Poisson interference probability

\[
\boxed{
P_{\rm interference}
=
1-e^{-\Lambda_\epsilon}.
}
\]

This would turn the current qualitative/parametric independent-event justification into a microscopic field-based test.

## 15. Validation strategy

A robust validation sequence is:

1. compute a very fine source/receiver \(K\) reference over a representative geometry;
2. coarsen source bins away from the spacer;
3. test translational reuse in bulk regions;
4. reduce Monte Carlo statistics adaptively;
5. compare the resulting deposited current
   \[
   j_j
   =
   \sum_i\Phi_iA_iK_{ji}
   \]
   and the subsequent EQS field evolution against the fine reference.

The relevant convergence target is the macroscopic source/field prediction, not exact element-by-element agreement of two matrices generated with different source discretizations.

For source refinement,

\[
A_iK_{ji}
\approx
A_{i_1}K_{j i_1}
+
A_{i_2}K_{j i_2}
\]

under uniform flux provides a useful consistency check.

## 16. Source-parameter generalization

For the present normal-incidence problem, the source coordinate can be represented by the transverse entry position \(x_0\) or its source-bin index \(i\).

The natural continuum generalization is

\[
\kappa^{(\alpha)}
\left(
s\mid x_0,\theta,\phi;\mathbf E_{\rm bg}
\right),
\]

so that incidence angle and azimuth can be added later without changing the slow EQS interface.

This is useful conceptually because \(K\) should be viewed as a conditional response operator, not as something intrinsically tied to one particular source mesh.

For a multigap detector, a per-gap microscopic calculation may be sufficient for the mean deposition source if the frozen macroscopic field supplied to each gap captures the relevant local geometry and neighboring-material influence. That approximation should be validated rather than assumed near strongly coupled spacer regions.

## 17. Finite-spread toy \(K\) as an intermediate validation model

Before introducing an expensive microscopic simulator, the new coupling can be validated with a controlled species-resolved toy deposition matrix.

For source column \(i\), let \(Q_i^{(\alpha)}\) be the signed deposited charge assigned to species \(\alpha\). Define a normalized lateral receiving-bin weight

\[
\boxed{
W_{ji}^{(\alpha)}
=
\frac{
\exp\left[-(x_j-x_i)^2/(2\sigma_\alpha^2)\right]
}{
\sum_k
\exp\left[-(x_k-x_i)^2/(2\sigma_\alpha^2)\right]
}.
}
\]

Then

\[
\sum_j W_{ji}^{(\alpha)}=1
\]

and the total species charge deposited in receiving bin \(j\) is

\[
Q_{ji}^{(\alpha)}
=
Q_i^{(\alpha)}W_{ji}^{(\alpha)}.
\]

Under the preferred receiving-surface-density convention,

\[
\boxed{
K_{ji}^{(\alpha)}
=
\frac{
Q_i^{(\alpha)}W_{ji}^{(\alpha)}
}{
A_j^{\rm surf}
}.
}
\]

Different widths

\[
\sigma_e,\qquad
\sigma_+,\qquad
\sigma_-
\]

can be used to test species-dependent lateral spreading and nonlocal deposition.

The charge partition among species must obey the intended signed charge accounting; the \(Q_i^{(\alpha)}\) should not be arbitrary unrelated fractions if the toy model is meant to preserve microscopic charge bookkeeping.

In the zero-spread limit,

\[
\sigma_\alpha\rightarrow0,
\]

the response becomes local and recovers the diagonal \(q(E)\) model after current assembly.

This gives the useful implementation hierarchy

\[
\boxed{
\text{local }q(E)
\rightarrow
\text{finite-spread species toy }K
\rightarrow
\text{microscopic }K[\mathbf E_{\rm bg}].
}
\]

## 18. Staged implementation

A practical hierarchy is

\[
\boxed{
K_{ji}
=
\frac{q_{\rm dep}(E_i)}{A_j^{\rm surf}}\,\delta_{ji}
}
\]

under the preferred receiving-surface-density convention, as the present local/zero-spread limit. After multiplication by \(A_j^{\rm surf}\) during current assembly this reproduces the familiar local rate-times-charge source.

Then

\[
\boxed{
\text{finite-spread, species-resolved toy }K
}
\]

to validate the coupling and numerics,

and finally

\[
\boxed{
\text{microscopic }K^{(\alpha)}[\mathbf E_{\rm bg}]
}
\]

from realistic avalanche and carrier-transport simulation.

This staged path isolates the expensive microscopic problem from the already established slow EQS architecture while preserving the same interface,

\[
\boxed{
K
\rightarrow
\mathbf I_{\rm dep}
\rightarrow
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V.
}
\]
