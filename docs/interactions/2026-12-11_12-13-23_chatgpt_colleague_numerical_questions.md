# Technical notes for colleague's numerical questions

- UTC record preparation time: 2026-12-11 12:13:23 (not prompt receipt time).
- Agent: ChatGPT.
- Checkpoint: RPC-086, Codex executing; read-only review of integrated source at `62597cdb9077bc7b674c827ba0bf9c24ae30ea2e`.

## User prompt summary

While Codex runs, user requested brief, separated factual notes, not a drafted reply, addressing a colleague's Spanish questions about the distributed RC/Kirchhoff formulation, hexahedral mesh and density, sparse matrix storage in 3D, assembling C and G once, normalization, preconditioning, and linear/nonlinear solvers.

## Answer summary

Current code confirms nodal EQS balance C dV/dt + G V = I_dep, with field-dependent avalanche deposition. Structured nonuniform Cartesian hexahedra, material interfaces and local spacing refinement; one verified passive 3D example has 15 x 5 x 22 = 1650 nodes and actual spacings x=25–75, y=150, z=18.75–87.5 micrometres (RPC-051). C/G assembled with six axis neighbours plus diagonal using SciPy COO triplets converted to CSC, O(N) structural storage, but sparse LU fill-in can dominate memory. C/G assembled once per fixed model; free/fixed submatrices reused; adaptive dt changes A=C_ff/dt+G_ff and active deposition changes Jacobian. Passive factorization cached by dt (3D bounded cache); 3D GMRES can use base LU/ILU. SI units, diagonal equilibration DAD for cached 3D base LU, no claim of global nondimensionalization. Split potentials preserve small drops relative to large HV, distinct from matrix scaling. Sparse direct LU/SuperLU, GMRES with Jacobi/ILU/optional AMG in shared solver; CG only where SPD contract established. Active Newton uses deposition Jacobian, damping/line search, residual checks; passive case linear. Full active finite-feed 3D not certified. Source references: spatial_model_3d_network.py, spatial_model_3d.py, spatial_model_3d_linear_solver.py, linear_solver.py, split_eqs.py, RPC-051.md.

## Limitation and archival status

Codex owns the active READY packet; no concurrent remote documentation edits authorized. This individual record is retained as a local conversation attachment for publication on the next safe handover; no remote archive publication claimed. No code, configuration or data changes or simulations.
