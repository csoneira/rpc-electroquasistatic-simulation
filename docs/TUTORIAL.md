# Didactic tutorial: the MRPC distributed-RC model

This document explains what the simulation represents, how it is solved, and
what every main output variable means. The central idea is:

```text
applied voltage → gas field → avalanche current → charge on glass
                ↑                                  ↓
                └──── resistive/capacitive feedback ┘
```

The model is a **one-dimensional distributed electrical network**. It is more
complete than treating each gas gap independently, but it is not a 2D/3D FEM or
a microscopic Garfield++ avalanche simulation.

## 1. Geometry represented by the model

The default detector has three gas gaps and four glass plates. The lateral
coordinate `x` spans 80 mm. Each glass plate has two electrical surfaces:

```text
fixed 0 V       glass 1: lower face ─ upper face
gap 1           glass 1 upper ↔ glass 2 lower
floating        glass 2: lower face ─ upper face
gap 2           glass 2 upper ↔ glass 3 lower
floating        glass 3: lower face ─ upper face
gap 3           glass 3 upper ↔ glass 4 lower
fixed high V    glass 4: lower face ─ upper face
```

Every surface is divided into lateral cells. If there are `nx` cells, the
electrical state contains

```text
N = 4 plates × 2 faces × nx
```

node voltages. A disk spacer is approximated as a strip along `x`; the model
does not resolve its circular edge in the second lateral direction.

Two layouts are always studied:

- **aligned:** all three spacers are centered at the same `x`;
- **staggered:** the gap offsets are `[0, -17.5, +17.5]` mm.

## 2. The actual unknown solved by the simulation

The primary unknown is the voltage vector

```text
V(t) = voltage of every glass-face node [V].
```

The outer face of the first plate is fixed at 0 V. The outer face of the last
plate is fixed at

```text
V_HV = n_gaps × V_per_gap.
```

All other surface voltages are solved dynamically. In particular, the internal
glass plates float: their voltages are not prescribed separately for each gap.

## 3. How the electrical network is constructed

For lateral cell `i`, with area `A_i`, glass thickness `t_g`, conductivity
`σ = 1/ρ`, and relative permittivity `εr_g`:

```text
through-glass conductance:  G⊥ = σ A_i / t_g
through-glass capacitance:  C⊥ = ε0 εr_g A_i / t_g
```

Neighboring cells on each glass face are also joined by lateral conductances
and capacitances. This allows deposited charge and voltage perturbations to
spread in `x`.

Facing surfaces across each gas gap are connected capacitively:

```text
C_gap = ε0 εr A_i / d_gap.
```

In a gas cell, `εr` is the gas permittivity. In a spacer cell, it is replaced by
the spacer permittivity and avalanche current is disabled.

All links are assembled into two sparse matrices:

- `G`: conductance matrix;
- `C`: capacitance matrix.

The code uses a unit depth of 1 m perpendicular to the 1D domain. Current and
charge **densities** do not depend on this bookkeeping depth.

## 4. Gas field, incident flux, and deposited-charge feedback

For gap `g` and lateral cell `i`, the signed field is calculated directly from
the two facing surface voltages:

```text
E_g,i = (V_upper-facing − V_lower-facing) / d_gap.
```

The nominal field is

```text
E0 = V_per_gap / d_gap.
```

The operating-point particle flux is an externally specified, spatially uniform
and time-independent scalar. The source current density is then

```text
j = flux × q_dep(|E|),
```

where `q_dep(E)` is the mean charge transferred to the resistive-electrode
surfaces per incident event and gap.

This separation is intentional:

- `flux` is an input;
- `j = flux × q_dep` is mean charge-flow bookkeeping;
- `q_dep(E)` is the only strong detector-response phenomenological closure in
  the rate-loading chain.

The historical normalized logistic is one optional way to encode that closure,

```text
q_dep(E) = q0 f(|E|/E0),
```

but it is not a fundamental `j(E)` law. A constant q, empirical q(E) table, or
custom registered function can be substituted without changing the electrical
solver.

The default reference scale `q0` is still obtainable from the historical toy
avalanche estimate using an effective Townsend coefficient, primary-cluster
density, mean primary electrons, and a saturation electron count. It can also
be replaced directly by an empirical charge value.

See `RATE_LOADING_AND_PHENOMENOLOGY.md` for the full assumption map.

### Electron and ion signs

Each avalanche source is applied as an equal-and-opposite current pair:

```text
lower-potential surface: +Icell
higher-potential surface: −Icell
```

Thus the reduced model represents positive ion deposition on one electrode and
negative electron deposition on the opposite electrode. An internal plate can
receive opposite signs on its two faces from the two neighboring gas gaps.

Electrons and ions are **not** transported as separate populations. Their
different drift times, induced-current waveforms, mobility, attachment, and gas
space charge are not simulated. For the slow equilibrium calculation, their
collection is represented as an instantaneous balanced pair.

## 5. Differential equation and numerical solution

After separating free nodes `f` from fixed boundary nodes `b`, the network
equation is

```text
C_ff dV_f/dt + G_ff V_f + G_fb V_b − I_f(V) = 0.
```

The source `I(V)` is nonlinear whenever the selected deposited-charge closure
q_dep(E) depends on field, which itself depends on `V`.

For one backward-Euler step from `n` to `n+1`:

```text
C_ff (V_f^(n+1) − V_f^n)/Δt
+ G_ff V_f^(n+1)
+ G_fb V_b
− I_f(V^(n+1)) = 0.
```

The code solves this nonlinear algebraic equation with Newton iterations. Its
Jacobian includes the derivative dq_dep/dE of the selected charge closure; a
numerical derivative is available for custom closures that do not provide an
analytic derivative. Backtracking reduces a Newton step when the residual would
increase.

Time steps are short initially and become longer as the solution relaxes. The
reference end times are:

- high-rate cases: 300 s;
- Low-R cosmic: 10,000 s;
- float-glass cosmic: 50,000 s.

Equilibrium plotting also checks that the last two stored spatial snapshots
differ by no more than 0.001 kV/cm in any active gas cell.

## 6. Nonuniform mesh

The mesh is static but locally refined around spacers. The edge-refined
configuration currently uses:

- 0.01 mm within 0.25 mm of a spacer border;
- 0.025 mm in the wider close region;
- 0.0625 mm in the intermediate region;
- 0.125 mm far from spacers.

Spacer edges and refinement boundaries are exact mesh boundaries. A separate
uniform 0.1 mm calculation is retained as a convergence reference.

Refinement improves the resolution of the **1D network response** near the
strip edge. It does not turn the model into a 2D electrostatic calculation.

## 7. Quantities derived from the solved voltages

The following values are derived after solving `V(t)`.

| Quantity | Definition | Meaning |
|---|---|---|
| `E_kVcm` | `abs(E_g,i)` | Field magnitude in one gas gap and cell |
| `mean_E_over_gaps_kVcm` | mean of the three gap fields at one `x` | Across-gap spatial profile |
| `mean_reduced_deviation_percent` | `100*(mean_E/E0 - 1)` | Mean-field departure from nominal |
| `q_dep` | selected `q_dep(abs(E))` closure | Mean deposited charge per event and gap |
| `j` | `flux*q_dep(abs(E))` | Mean interface loading current density |
| `efficiency` | `1-exp(-sum(mu_gap))` | Qualitative detectable-avalanche probability |
| `Q` | `C @ V` | Capacitive circuit-node charge |
| `surface_charge_density_nC_cm2` | `Q/A_i` | RC-node charge per glass-face cell area |

The charge density is a **glass-face circuit quantity**. It is not microscopic
bulk charge density inside the glass and not gas volume space charge.

The raw across-gap mean includes all three gap values. When
`plotting.gas_only_field_curves=true`, plotting hides spacer cells without
changing the saved numerical data.

## 8. Output files and their variables

### `equilibrium_local_field_per_gap.csv`

One row per case, layout, gap, and lateral cell at the final state:

- `case`, `label`, `layout`: operating condition and geometry;
- `equilibrium_time_s`: simulated final time;
- `gap`: gap number 1–3;
- `x_mm`, `dx_mm`: cell center and width;
- `E_kVcm`: local gap-field magnitude;
- `is_spacer`: whether that gap/cell contains spacer;
- `mean_E_over_gaps_kVcm`: mean field across the three gaps;
- `mean_reduced_deviation_percent`: mean departure from `E0`;
- `efficiency`: qualitative combined efficiency at that `x`.

### `equilibrium_summary.csv`

One row per case and layout:

- `nx`: lateral cell count;
- `mean/median/std/min/max_active_E_kVcm`: statistics over gas cells only;
- `median_meanE_kVcm`: median of the across-gap mean profile;
- `median_meanE_deviation_percent`: its deviation from nominal;
- `mean_efficiency`, `min_efficiency`: spatial efficiency summaries.

### `time_history.csv`

Global values recorded at every numerical time step:

- `time_s`;
- mean, median, standard deviation, minimum, and maximum active field;
- `mean_abs_j_nAcm2`: mean absolute interface-loading current density derived from `flux*q_dep(E)`.

### `time_snapshots_local_field_per_gap.csv`

Full spatial fields at selected **solved** times. These are genuine numerical
states, not interpolations between the initial and final fields.

### `equilibrium_glass_charge_density.csv`

One row per case, layout, plate, face, and lateral cell:

- `plate`: glass plate 1–4;
- `face`: `lower` or `upper` electrical surface;
- `node_charge_C`: capacitive node charge `Q = C V`;
- `surface_charge_density_nC_cm2`: node charge divided by cell area.

Charge figures draw these zero-thickness circuit surfaces as narrow schematic
bands at the glass boundaries; the band width is visual only. Linear full-domain
and spacer-focused maps are accompanied by a signed symmetric-log map for small
positive and negative structure near zero.

### `equilibrium_glass_current_density.csv`

One row per case, layout, plate, and lateral cell. `Jx_lower_A_m2` and
`Jx_upper_A_m2` are the conductive lateral current densities on the two
glass-face chains; `Jz_A_m2` is the through-glass component. Current figures
linearly interpolate the lateral component across the plate for visualization.
Color gives magnitude on a logarithmic scale, while normalized arrows give
direction and do not encode magnitude. This remains an x-z circuit-current map,
not radial current around a physical disk spacer.

### Mesh benchmark files

`mesh_benchmark.csv` stores runtime, node count, and field extrema for uniform
and nonuniform runs. `mesh_benchmark_profiles.csv` stores `x_mm`, `dx_mm`, and
the mean field used in mesh-comparison figures.

## 9. What is directly calculated and what is modeled

**Directly solved or derived from the circuit equations:**

- every glass-face voltage;
- every gas-gap field;
- RC-node charge and glass-face charge density;
- resistive/capacitive redistribution in `x` and through the glass.

**Phenomenological/model closures:**

- `q_dep(E_eff)`: the core deposited-charge-per-event closure used by the
  rate-loading feedback; this is the strong detector-response phenomenology;
- efficiency: a separate exploratory post-processing estimate.

The mean source current density itself is **not** an independent phenomenological
law: once flux and `q_dep` are specified, it is derived as
`j = flux * q_dep`.

**Not included:**

- named gas-mixture transport from Magboltz;
- microscopic electron/ion trajectories and timing;
- gas volume space charge and Ramo signal formation;
- true 2D/3D disk-spacer fringe fields;
- mechanical stress or fracture physics.

## 10. Reproduce the current refined calculation

```bash
make thinner
make plots-thinner
```

`make thinner` recomputes the equilibrium tables and matching mesh benchmark.
`make plots-thinner` applies the case and figure selections from the JSON
configuration and writes the current figures to `results/selected_figures/`.
