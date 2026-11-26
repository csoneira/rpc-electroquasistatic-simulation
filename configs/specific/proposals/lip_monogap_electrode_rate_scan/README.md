# 2 m LIP RPC electrode-potential comparison

This 3D study compares copper electrodes, 100 MΩ/□ resistive paint, paint with
a silver perimeter, and paint with a silver perimeter and cross. It scans only
two irradiation rates: 0.013 Hz/cm² (cosmic-ray reference) and 50,000 Hz/cm².
The RPC is 2,000 mm × 2,000 mm, with a one-gap geometry, 0.6 mm float-glass
plates, 0.3 mm gas gap, 3.0 kV ideal-source terminal difference, and the finite
external feed held on throughout the run.

The glass-to-gap thickness ratio is 2:1. The 0.3 mm gap is within the native
gap range of the configured Lippmann–Riegler deposited-charge table. The 3.0 kV
bias gives a nominal field of 100 kV/cm in the undistorted gap.

The glass resistivity is fixed at 1.3×10¹² Ω·cm, retained from the existing
setup. The campaign therefore has 4 electrode layouts × 2 irradiation rates =
8 fixed experiments. This removes the low-resistivity glass control so the
campaign isolates the electrode-layout and irradiation-rate comparisons.

The silver width remains 5 mm for both chamber sizes. The perimeter centerline
inset is 100 mm (5% of the side), so only its position scales with the chamber;
the cross is centered and has the same 5 mm width. Paint is represented as a
0.1 mm layer with conductivity set from its requested sheet resistance,
σ = 1/(R□ t) = 1×10⁻⁴ S/m. Silver is a separate 0.5 mm layer with
σ = 6.3×10⁷ S/m. Feed conductor dimensions remain at their configured physical
values; its tap and route positions are placed at 100 mm and −66.67 mm in x,
and −900 mm in y. The WORLD includes margins around the full detector and feed.

The mesh uses a 50 mm background spacing, local 1 mm spacing around the
silver-pattern boundaries, 0.05 mm gap cells, and 0.3 mm solid cells. Material
interfaces are explicit mesh faces. A zero-step 3D preflight of the frame-and-
cross case built 59 × 58 × 28 nodes (95,816 unknowns); it resolved the gas with
six cells, each glass plate with two, each 0.1 mm paint film with one, and the
0.5 mm silver overlay with multiple cells. At a point on the silver cross, the
material map showed the intended sequence: silver, paint, glass, gas, glass,
paint, silver. Its assigned conductivities were 6.3×10⁷ S/m (silver),
1×10⁻⁴ S/m (100 MΩ/□ paint), 7.6923×10⁻¹¹ S/m (1.3×10¹² Ω·cm glass), and
1×10⁻¹⁷ S/m (gas). The 0.5 mm feed depth and terminal planes are explicit mesh
boundaries, and model initialization validated feed connectivity.

`preserve_material_interfaces` is enabled. In network assembly the directional
edge coefficients are computed from the cell-material overlaps, rather than
averaging material values across an unresolved interface. The material-mapping
checks pass for cell-integral conservation, paint sheet resistance, and the
series normal resistance and capacitance of the layered RPC stack. The analysis
reports the exposed conductor potential, using silver where it covers paint
and paint elsewhere.

Each experiment ends at 20 s of simulated time. This is a common comparison
horizon, not an assertion that every electrode reached steady state. The 3D
wall-clock budget is 900 s per fixed experiment; interrupted points are saved
as resumable checkpoints.

The initial run `electrode_layouts_2rates_50mm_material_conforming_20261125`
on `fistensor2` was stopped after about 5.2 hours. It left six resumable point
checkpoints, each with only one 0.002 s step; none of the eight experiments
completed. Its full-LU preconditioner took roughly 463–4,871 s per point.

The 3D solver now also offers `base_ilu_gmres`: GMRES solves the current Newton
system while an incomplete LU factor of the passive matrix is reused at the
same time step. The full-size LIP setup selects this mode with `drop_tol=1e-6`,
`fill_factor=30`, and an inner relative tolerance of `2e-6`. No direct-solve
fallback is used for this mode. On the 95,814-unknown frame-and-cross mesh, the
solver completed 10 accepted steps at both cosmic rate and 50 kHz/cm². Each
10-step run advanced only 0.02 s of simulated time and took about 322 s and
290 s of wall time, respectively. There were seven rejected attempts in each
run: the adaptive controller repeatedly tried 2.8 ms, rejected it on the field
change limit, and accepted the 2 ms minimum step. Accepted-step median times
were about 16.6 s at cosmic rate and 13.9 s at 50 kHz/cm². The first accepted
step includes ILU setup; later solves at the same `dt` reuse the factor. These
probes establish that the iterative solver can advance the frame-and-cross
case without a full sparse LU, but do not establish that the complete 20 s
campaign is practical.

An all-layout one-step preflight exposed a copper-specific startup problem.
At the configured 2 ms minimum step, Newton did not converge for the copper
electrode case, including when the Newton iteration limit was raised to 100.
Reducing the minimum step to 0.125 ms allowed a step to be accepted, but its
normalized gap-field change was 0.636. Even with a diagnostic 10 ns step, the
accepted field change was 0.541. The current adaptive controller accepts a
step whenever it reaches `dt_min`, regardless of whether the field-change
limit is met, so those accepted statuses do not establish temporal accuracy.
The likely cause is a rapid passive redistribution in the highly conductive
copper layer from the capacitance-based initial state; this explanation still
needs a targeted check. The configured full proposal therefore must not yet
be treated as a validated eight-point campaign. The initial-state treatment
and minimum-step acceptance rule need to be resolved before trusting the
copper transient or launching the full comparison.

These are solver-feasibility checks, not completed physics runs. The successful
frame-and-cross pilot outputs are copied into the local
`results/lip_monogap_electrode_rate_scan/` directory; the filtered timing data
are in `results/lip_monogap_electrode_rate_scan/metadata/ilu_solver_pilot_timing.csv`.
The original six LU checkpoints remain intact and should not be resumed with a
different solver configuration.
