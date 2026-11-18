# 3D solver review: exploit the actual deposition Jacobian structure

The 3D backend supports only uniform irradiation and the local zero-spread deposition backend. That restriction gives the active solver more structure than the generic deposition code suggests. The best solver-level path is to exploit it directly, instead of treating the active Newton matrix as an arbitrary sparse system.

## Actual 3D Newton system

For each timestep define the passive finite-volume operator

```text
A = Cff / dt + Gff
```

The Newton residual and Jacobian are

```text
r(V) = A V - rhs - I_dep(V)
J(V) = A - dI_dep/dV
```

`A` is symmetric positive definite after fixed-potential nodes are removed. In the 3D-supported zero-spread model, each source column deposits current only onto the two EQS nodes bounding that same gas-gap column. Its effective field also depends only on the voltage difference between that same node pair. Therefore the deposition Jacobian is a sum of independent two-node blocks, equivalently

```text
J_dep = B diag(w) B.T
```

where each column of `B` has entries `(-1, +1)` at one gap's lower/upper nodes and `w` is proportional to local flux times `dq_dep/d(E/E0)`. This update is symmetric and touches only the gas-gap boundary nodes. The full Newton Jacobian is therefore symmetric for the currently supported 3D deposition model. Its definiteness depends on the sign and magnitude of the configured charge derivative; the closure API permits slopes of either sign, so CG is not safe as the general active solver.

This corrects the prior review's overly general description of the active Jacobian: nonlocal deposition exists in the shared abstraction, but `PassiveRPC3DModel` explicitly rejects those spread backends.

## Recommended solver method

Use a sparse multigrid-preconditioned Krylov method on the finite-volume system:

- Passive branch: PCG on `A`.
- Active Newton branch: MINRES on symmetric `J`, with an SPD AMG preconditioner built from `A`. Use CG for the active branch only if a configured closure/rate range is proven to keep `J` positive definite. If implementation constraints or later 3D physics make `J` nonsymmetric, use GMRES/FGMRES for that case.

The preconditioner targets the large 3D elliptic operator. It is reused across Newton iterations while `dt` is fixed; only the small deposition edge weights change with the current field. Across time steps, `A` changes with `dt` but keeps the same mesh graph. Measure whether the AMG hierarchy remains effective across the adaptive `dt` range and rebuild or refresh it only when iteration counts require it.

Apply PCG/AMG to the capacitance-only solve with `Cff` during voltage-boundary changes as well. This removes the separate large direct factorization used for capacitive redistribution.

## Also simplify the active Jacobian assembly

The current 3D call to `_source_jac` goes through the generic path in `deposition_residual_jacobian`: it builds a sparse source-to-voltage matrix, multiplies it by the derivative-current matrix, and converts the result to CSC for every Newton iteration. But for this backend the exact same Jacobian can be formed directly from the local lower/upper node pairs and the per-column `dq_dep/d(E/E0)` weights. Precompute the pair indices once, then update only the weights. This avoids rebuilding and multiplying generic sparse matrices while preserving the same analytic derivative.

Likewise, `deposition_result` currently dispatches through generic kernel construction, which loops over source columns and builds sparse receiver kernels for both current and derivative. Since zero-spread 3D deposition has fixed one-column-to-two-node routing, specialize this path to evaluate the existing charge closure and derivative, then assemble nodal currents and edge weights directly. Keep the charge-closure evaluation and its physical normalization unchanged. The generic deposition machinery remains available to backends that support spreading.

This specialization is not a physics approximation: it follows the explicit 3D backend restriction and the existing zero-spread receiver mapping. It targets the repeated work inside each nonlinear residual and Jacobian evaluation.

## Why this is a better target than passive-only tuning

The external-feed mesh has 107,098 free unknowns and roughly 733k nonzeros per full `C` and `G`. The current passive branch factors `A` with SuperLU for each new `dt`; the active branch calls `spsolve(J, -r)` on every Newton iteration. Both are fill-heavy direct solves. A Krylov method avoids factoring each full 3D matrix, while the exact sparse edge form of `J_dep` gives the active path a cheap Jacobian update and an `A`-based preconditioner.

The timing log contains only passive one- and three-step smoke runs, so it identifies direct-solver cost but cannot establish active deposition performance. Active benchmarks are required before choosing AMG settings or solver tolerances.

## Validation requirements

Compare the proposed method with current SuperLU on both 3D mesh setups, first at zero flux and then at representative nonzero flux and charge-closure settings. Include low and high rates, early and maximum `dt`, and cases where `dq_dep/d(E/E0)` changes sign if the selected closure has such regions. Measure AMG setup/reuse, Krylov iterations, nonlinear iterations, line-search work, residuals, wall time, and peak memory.

Verify the specialized active Jacobian against the existing `deposition_residual_jacobian` and finite-difference Jacobian-vector products. Compare transient potentials, gap fields, deposited current, terminal currents, and convergence outcomes against the direct solver at current scientific tolerances. Retain direct-solver fallback until the supported charge-closure/rate envelope is demonstrated.

## Code paths reviewed

- `src/mrpc_sim/backends/three_d_model.py`: backend restriction to zero-spread/uniform irradiation, `deposition_result`, `_source_jac`, and passive/nonlinear branches of `implicit_step`.
- `src/mrpc_sim/deposition.py`: local zero-spread receiver routing and generic `deposition_residual_jacobian` assembly.
- `src/mrpc_sim/rate_loading.py`: charge-closure derivatives, whose sign determines whether the active Jacobian is positive definite.
- `src/mrpc_sim/simulation.py`: adaptive timestep and Newton-attempt timing.

No simulation code was changed. This recommendation covers both zero and nonzero `I_dep` within the 3D backend's currently supported deposition model.
