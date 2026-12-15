# RPC-116 diagnostic repair and Newton capture

Candidate: `0290db7d4582f8d6007b449ea90e90306fa8b89a`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44`.

state=DIAGNOSTIC_RECORDED; preflight_and_evidence_exit=0; numerical_exit=1; elapsed=33s

Execution and plan summary:

```text
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9
version = "0.3.0"
...                                                                      [100%]
3 passed in 0.17s
proposal: disk_spacer_active_solver_assessment
dimension: 2D
fixed experiments: 1
abstract experiments:
  disk_spacers_direct: /home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals/disk_spacer_active_solver_assessment/setups/physical/disk_spacers_lippmann_riegler.json
    computational: /home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals/disk_spacer_active_solver_assessment/setups/computational/disk_spacers_direct_2d3d.json
stop: 1052 accepted superstep(s), safety horizon 11000 s
operations: {"events": [{"flux_scale": null, "hv_scale": 1.0, "time_s": 10.0}, {"flux_scale": 1.0, "hv_scale": null, "time_s": 100.0}, {"flux_scale": 0.0, "hv_scale": null, "time_s": 1000.0}, {"flux_scale": null, "hv_scale": 0.0, "time_s": 10000.0}], "initial_flux_scale": 0.0, "initial_hv_scale": 0.0}
numerical policy: NumericalPolicy(mesh={'x_fine_dx_mm': 0.5, 'x_medium_dx_mm': 1.0, 'x_coarse_dx_mm': 2.0, 'x_fine_halfwidth_mm': 1.0, 'x_medium_halfwidth_mm': 2.0, 'z_gap_dz_mm': 0.05, 'z_glass_dz_mm': 0.5}, time_integration={'dt_min_s': 0.002, 'dt_initial_s': 0.002, 'dt_max_s': 500, 'growth_factor': 2, 'shrink_factor': 0.5, 'max_gap_field_change_fraction': 0.01, 'grow_below_fraction': 0.001}, coupling={'mode': 'implicit_newton'}, solver={'tol_V': 1e-07, 'max_iter': 20, 'capacitance_solver': 'direct', 'capacitance_cg_rtol': 1e-10, 'capacitance_cg_maxiter': 2000, 'linear_solver': 'direct', 'linear_preconditioner': 'jacobi', 'linear_rtol': 1e-08, 'linear_maxiter': 300, 'linear_restart': 40})
recording policy: RecordingPolicy(record_potential_history=False, record_gap_field_history=False, record_current_density_history=False, record_stationary_residual_history=False, snapshot_times_s=(), record_terminal_reaction_history=False)
resume: False
output: /home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/run
fixed experiments:
  disk_spacers_direct__p0001: {"deposited_charge_model":"lippmann_riegler_qEg_lut","dimension":"2D","disk_spacer_diameter_mm":0.2,"gap_mm":0.2,"glass_thickness_mm":1.0,"layout":"aligned","rate_Hz_cm2":1000.0,"rho_ohm_cm":21000000000.0,"setup_id":"disk_spacers_active_direct","spacer_shape":"disk","voltage_per_gap_V":2000.0}
plan-only: no simulation executed and no output written
fixed experiments: 1
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/eqs_solver.py", line 29, in ordinary_step_report
    raise ImplicitStepFailure(str(error), diagnostics) from error
mrpc_sim.backends.api.ImplicitStepFailure: 2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04
Traceback (most recent call last):
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/eqs_solver.py", line 27, in ordinary_step_report
    potential = advance(potential_V, dt, tol, max_iter, diagnostics)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_2d_linear_solver.py", line 233, in _implicit_step
    raise RuntimeError(f"2D nonlinear EQS Newton line search failed: residual_inf_A={old:.6e}")
RuntimeError: 2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/capture.py", line 16, in <module>
    runpy.run_path(str(runner), run_name="__main__")
  File "/usr/lib/python3.10/runpy.py", line 289, in run_path
    return _run_module_code(code, init_globals, run_name,
  File "/usr/lib/python3.10/runpy.py", line 96, in _run_module_code
    _run_code(code, mod_globals, init_globals,
  File "/usr/lib/python3.10/runpy.py", line 86, in _run_code
    exec(code, run_globals)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py", line 443, in <module>
    main()
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py", line 425, in main
    run = execute_proposal_to_store(
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/proposal/run.py", line 360, in execute_proposal_to_store
    return _execute_proposal_to_store_locked(
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/proposal/run.py", line 557, in _execute_proposal_to_store_locked
    result = execute_point(point, plan.stop_policy, **execution_options)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py", line 1377, in execute_point
    return simulation.run_transient(
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py", line 925, in run_transient
    candidate = advance(midpoint, half_dt, "second_half")
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py", line 910, in advance
    report = self.model.implicit_step_report(state, step_dt)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_2d_linear_solver.py", line 102, in implicit_step_report
    return ordinary_step_report(self._implicit_step, potential_V, dt, tol, max_iter)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/eqs_solver.py", line 29, in ordinary_step_report
    raise ImplicitStepFailure(str(error), diagnostics) from error
mrpc_sim.backends.api.ImplicitStepFailure: 2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04
```

Timing header and final records:

```text
timestamp_utc,proposal_id,run_id,point_id,dimension,code_revision,code_digest,event,step_index,attempt_index,simulated_time_s,dt_s,elapsed_s,node_count,free_unknown_count,elapsed_s_per_node,elapsed_s_per_1000_free_unknowns,rss_baseline_mib,peak_rss_mib,peak_rss_delta_mib,accepted_steps,rejected_attempts,newton_iterations,krylov_iterations,direct_fallbacks,max_linear_relative_residual,median_step_s,p95_step_s,median_s_per_1000_free_unknowns,p95_s_per_1000_free_unknowns,status,details_json
2026-12-15T09:03:17.231456+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,record_state,1040,,48.15799999999981,8.192,2.6950001483783126e-06,4680,4678,5.758547325594685e-10,5.761009295379035e-07,62.59375,104.34765625,41.75390625,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T09:03:17.262999+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,solver_attempt,1041,1,48.15799999999981,16.384,0.03134568200039212,4680,4678,6.697795299229085e-06,0.006700658828643034,62.59375,104.34765625,41.75390625,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.026048639992950484,""field_change_limit"":0.01,""field_update_s"":6.893599493196234e-05,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":16.384,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.012999079997825902,""linear_backward_error_inf"":2.3799895549730513e-16,""linear_relative_residual"":4.750545469570729e-15,""linear_solve_s"":0.0015203900038613938},""stage"":""full"",""status"":""completed""},{""dt_s"":8.192,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.013049559995124582,""linear_backward_error_inf"":2.380120327323111e-16,""linear_relative_residual"":4.750758529053197e-15,""linear_solve_s"":0.0009094900015043095},""stage"":""first_half"",""status"":""completed""},{""dt_s"":8.192,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.380120316201879e-16,""linear_relative_residual"":4.750758529055358e-15,""linear_solve_s"":0.0008166439947672188},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.03126023899676511,""linear_backward_error_inf"":2.380120327323111e-16,""linear_relative_residual"":4.750758529055358e-15,""linear_solve_s"":0.003246524000132922,""normalized_gap_field_error"":0.0,""normalized_potential_error"":0.007066428875319476,""normalized_temporal_error"":0.007066428875319476,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":7.459000195041299e-05,""signed_active_field_change"":null}"
2026-12-15T09:03:17.263354+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,record_state,1041,,64.5419999999998,16.384,2.3890024749562144e-06,4680,4678,5.104706143068834e-10,5.106888574083399e-07,62.59375,104.34765625,41.75390625,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T09:03:17.291841+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,solver_attempt,1042,1,64.5419999999998,32.768,0.02828349100309424,4680,4678,6.043480983567145e-06,0.006046064771931219,62.59375,104.34765625,41.75390625,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.022108766999735963,""field_change_limit"":0.01,""field_update_s"":6.989199755480513e-05,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":32.768,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.0121195479950984,""linear_backward_error_inf"":2.3799241257793823e-16,""linear_relative_residual"":4.750438952608505e-15,""linear_solve_s"":0.0009801800042623654},""stage"":""full"",""status"":""completed""},{""dt_s"":16.384,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.009989219004637562,""linear_backward_error_inf"":2.3799895156486314e-16,""linear_relative_residual"":4.750545469572486e-15,""linear_solve_s"":0.001559056996484287},""stage"":""first_half"",""status"":""completed""},{""dt_s"":16.384,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.3799895089036947e-16,""linear_relative_residual"":4.7505454695734265e-15,""linear_solve_s"":0.0008294110011775047},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.02819727400492411,""linear_backward_error_inf"":2.3799895156486314e-16,""linear_relative_residual"":4.7505454695734265e-15,""linear_solve_s"":0.003368648001924157,""normalized_gap_field_error"":0.0,""normalized_potential_error"":0.0004762273073365932,""normalized_temporal_error"":0.0004762273073365932,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":7.064084223657846e-06,""signed_active_field_change"":null}"
2026-12-15T09:03:17.292197+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,record_state,1042,,97.3099999999998,32.768,3.0740047805011272e-06,4680,4678,6.568386283122067e-10,6.571194485893817e-07,62.59375,104.34765625,41.75390625,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T09:03:17.317841+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,solver_attempt,1043,1,97.3099999999998,2.6900000000001967,0.02545647299848497,4680,4678,5.439417307368583e-06,0.005441742838496145,62.59375,104.34765625,41.75390625,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.021180679999815766,""field_change_limit"":0.01,""field_update_s"":6.812600622652099e-05,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":2.6900000000001967,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.009922607998305466,""linear_backward_error_inf"":2.3806552318948377e-16,""linear_relative_residual"":4.5975084355650835e-15,""linear_solve_s"":0.0009273629984818399},""stage"":""full"",""status"":""completed""},{""dt_s"":1.3450000000000983,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.0112580720015103,""linear_backward_error_inf"":2.410298500551369e-16,""linear_relative_residual"":4.634900709080509e-15,""linear_solve_s"":0.0008334399972227402},""stage"":""first_half"",""status"":""completed""},{""dt_s"":1.3450000000000983,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.4102985002596104e-16,""linear_relative_residual"":4.634900709095233e-15,""linear_solve_s"":0.0008106789973680861},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.02537174500321271,""linear_backward_error_inf"":2.410298500551369e-16,""linear_relative_residual"":4.634900709095233e-15,""linear_solve_s"":0.0025714819930726662,""normalized_gap_field_error"":0.0,""normalized_potential_error"":9.80898563415772e-06,""normalized_temporal_error"":9.80898563415772e-06,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":1.0743348039686679e-07,""signed_active_field_change"":null}"
2026-12-15T09:03:17.318243+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,record_state,1043,,100.0,2.6900000000001967,2.8750000637955964e-06,4680,4678,6.14316252947777e-10,6.14578893500555e-07,62.59375,104.34765625,41.75390625,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T09:03:17.318674+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,operation_update,,,100.0,,0.00024763200053712353,4680,4678,5.29128206275905e-08,5.293544261161256e-05,62.59375,104.34765625,41.75390625,,,,,,,,,,,scheduled,{}
2026-12-15T09:03:17.318890+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,record_state,1043,,100.0,0.0,2.6889974833466113e-06,4680,4678,5.74572111826199e-10,5.748177604417724e-07,62.59375,104.34765625,41.75390625,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T09:03:17.725140+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,solver_attempt,1044,1,100.0,0.002,0.40604558899940457,4680,4678,8.676187799132577e-05,0.08679897156891932,62.59375,106.1953125,43.6015625,,,,,,,,,,,solver_error,"{""deposition_evaluation_s"":0.0791938139955164,""error"":""2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04"",""factorization_rebuilt"":false,""factorization_s"":0.0,""implicit_advances"":[{""dt_s"":0.002,""solver"":{""deposition_evaluation_s"":0.036843324996880256,""factorization_rebuilt"":false,""factorization_s"":0.0,""jacobian_assembly_s"":0.0025398080033482984,""line_search_s"":0.07491226800630102,""linear_preconditioner"":""jacobi"",""linear_solver"":""direct"",""newton_converged_without_descent"":true,""nonlinear_direct_fallbacks"":0,""nonlinear_factorization_s"":0.024424696995993145,""nonlinear_iterations"":2,""nonlinear_linear_iterations"":0,""nonlinear_linear_relative_residual"":5.202855938199614e-13,""nonlinear_linear_residual_measured"":true,""nonlinear_linear_solve_s"":0.0008892270052456297,""nonlinear_preconditioner_setup_s"":0.0},""stage"":""full"",""status"":""completed""},{""dt_s"":0.001,""solver"":{""deposition_evaluation_s"":0.016904807001992594,""factorization_rebuilt"":false,""factorization_s"":0.0,""jacobian_assembly_s"":0.004451593005796894,""line_search_s"":0.025684553002065513,""linear_preconditioner"":""jacobi"",""linear_solver"":""direct"",""newton_converged_without_descent"":false,""nonlinear_direct_fallbacks"":0,""nonlinear_factorization_s"":0.028671389001829084,""nonlinear_iterations"":2,""nonlinear_linear_iterations"":0,""nonlinear_linear_relative_residual"":4.786504973803118e-13,""nonlinear_linear_residual_measured"":true,""nonlinear_linear_solve_s"":0.001229336005053483,""nonlinear_preconditioner_setup_s"":0.0},""stage"":""first_half"",""status"":""completed""},{""dt_s"":0.001,""solver"":{""deposition_evaluation_s"":0.025445681996643543,""factorization_rebuilt"":false,""factorization_s"":0.0,""jacobian_assembly_s"":0.004097648001334164,""line_search_s"":0.1145727240073029,""linear_preconditioner"":""jacobi"",""linear_solver"":""direct"",""newton_converged_without_descent"":false,""nonlinear_direct_fallbacks"":0,""nonlinear_factorization_s"":0.035849085994414054,""nonlinear_iterations"":3,""nonlinear_linear_iterations"":0,""nonlinear_linear_relative_residual"":2.9827615844635675e-13,""nonlinear_linear_residual_measured"":true,""nonlinear_linear_solve_s"":0.0013679120020242408,""nonlinear_preconditioner_setup_s"":0.0},""stage"":""second_half"",""status"":""failed""}],""implicit_solve_s"":0.40604558899940457,""jacobian_assembly_s"":0.011089049010479357,""line_search_s"":0.21516954501566943,""linear_preconditioner"":""jacobi"",""linear_solver"":""direct"",""newton_converged_without_descent"":true,""nonlinear_direct_fallbacks"":0,""nonlinear_factorization_s"":0.08894517199223628,""nonlinear_iterations"":7,""nonlinear_linear_iterations"":0,""nonlinear_linear_relative_residual"":5.202855938199614e-13,""nonlinear_linear_residual_measured"":true,""nonlinear_linear_solve_s"":0.0034864750123233534,""nonlinear_preconditioner_setup_s"":0.0}"
2026-12-15T09:03:17.725629+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,point_failed,,,,,30.49862834600208,4680,4678,0.006516800928632923,6.519587076956409,62.59375,106.1953125,43.6015625,,,,,,,,,,,ImplicitStepFailure,"{""error"":""2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04""}"
2026-12-15T09:03:17.734855+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,0290db7d4582f8d6007b449ea90e90306fa8b89a,14d89a57af7a2f16cd8ee28a654138f264a1b26984d762e997807c6723607af9,point_profile_summary,,,,,29.172790360011277,4680,4678,0.0062335022136776235,6.236167242413697,62.59375,106.1953125,43.6015625,1043,1,7,0,0,5.202855938199614e-13,0.02717095300613437,0.03435771789590945,0.005808241343765363,0.007344531401434255,exception,"{""rss_measurement"":""process high-water mark; run each comparison in a separate process"",""work_counter_scope"":""reported advances only, including rejected attempts; failed advances may have unreported work""}"
```

Exception capture:

```json
{
  "type": "ImplicitStepFailure",
  "message": "2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04",
  "chain": [
    {
      "type": "ImplicitStepFailure",
      "message": "2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04"
    },
    {
      "type": "RuntimeError",
      "message": "2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04"
    }
  ],
  "frames": [
    {
      "function": "run_transient",
      "file": "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py",
      "line": 925,
      "scalars": {
        "initial_state_source": "model_default",
        "wall_time_before_transient_s": "0.17984944500494748",
        "transient_started": "43863.859724329",
        "execution_signature": "6bc7db5bfc4b0260081fc9c7e494821f25803da4060ea106b490d5412f4d0685",
        "horizon_s": "11000.0",
        "representation": "absolute",
        "initialization_started": "43863.876472107",
        "initialization_mode": "model_default",
        "split_stability": "False",
        "next_operation": "2",
        "stopped_at_hv_equilibrium": "False",
        "stop_reason": "step_count_not_reached",
        "completed": "False",
        "target": "1000.0",
        "dt_try": "0.002",
        "previous_hv_scale": "0.0",
        "event_change": "0.0",
        "attempt_index": "1",
        "attempt_started": "43893.771620897",
        "solve_elapsed": "0.40604558899940457",
        "field_elapsed": "0.0",
        "solve_started": "43893.771623495",
        "half_dt": "0.001",
        "field_started": "43893.770301606",
        "potential_error": "9.80898563415772e-06",
        "field_error": "0.0",
        "change": "1.0743348039686679e-07",
        "step_error": "9.80898563415772e-06",
        "temporal_ok": "True",
        "field_change_ok": "True",
        "accepted_attempt": "True",
        "attempt_status": "accepted",
        "grow": "True",
        "accepted_steps": "1043",
        "dt": "0.002",
        "epoch_start": "0",
        "equilibrium_hits": "0",
        "equilibrium_hv_off_triggered": "False",
        "history_buffer": "memory",
        "last_operation_time_s": "100.0",
        "next_snapshot": "0",
        "operation_flux_scale": "1.0",
        "operation_hv_scale": "1.0",
        "t": "100.0"
      },
      "arrays": {
        "event_E": {
          "key": "frame0_event_E",
          "shape": [
            1,
            104
          ],
          "dtype": "float64"
        },
        "old_state": {
          "key": "frame0_old_state",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "full_step": {
          "key": "frame0_full_step",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "midpoint": {
          "key": "frame0_midpoint",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "candidate": {
          "key": "frame0_candidate",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "new_E": {
          "key": "frame0_new_E",
          "shape": [
            1,
            104
          ],
          "dtype": "float64"
        },
        "error_scale": {
          "key": "frame0_error_scale",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "V": {
          "key": "frame0_V",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "previous_E": {
          "key": "frame0_previous_E",
          "shape": [
            1,
            104
          ],
          "dtype": "float64"
        }
      }
    },
    {
      "function": "advance",
      "file": "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py",
      "line": 910,
      "scalars": {
        "step_dt": "0.001",
        "stage": "second_half"
      },
      "arrays": {
        "state": {
          "key": "frame1_state",
          "shape": [
            4680
          ],
          "dtype": "float64"
        }
      }
    },
    {
      "function": "_implicit_step",
      "file": "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_2d_linear_solver.py",
      "line": 233,
      "scalars": {
        "dt": "0.001",
        "tol": "1e-07",
        "max_iter": "20",
        "passive": "False",
        "factorization_rebuilt": "False",
        "factorization_s": "0.0",
        "dt_key": "0.001",
        "nonlinear_solve_s": "0.0013679120020242408",
        "nonlinear_factorization_s": "0.035849085994414054",
        "nonlinear_preconditioner_setup_s": "0.0",
        "nonlinear_iterations": "3",
        "nonlinear_linear_iterations": "0",
        "nonlinear_direct_fallbacks": "0",
        "nonlinear_residual": "2.9827615844635675e-13",
        "deposition_evaluation_s": "0.025445681996643543",
        "jacobian_assembly_s": "0.004097648001334164",
        "line_search_s": "0.1145727240073029",
        "phase_started": "43894.111612821",
        "old": "0.0001268002959462315",
        "lam": "0.00390625",
        "accepted": "False"
      },
      "arrays": {
        "Vold": {
          "key": "frame2_Vold",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "vf_old": {
          "key": "frame2_vf_old",
          "shape": [
            4678
          ],
          "dtype": "float64"
        },
        "V": {
          "key": "frame2_V",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "base": {
          "file": "frame2_base.npz",
          "shape": [
            4678,
            4678
          ]
        },
        "rhs_const": {
          "key": "frame2_rhs_const",
          "shape": [
            4678
          ],
          "dtype": "float64"
        },
        "_": {
          "key": "frame2__",
          "shape": [
            1,
            104
          ],
          "dtype": "float64"
        },
        "vf": {
          "key": "frame2_vf",
          "shape": [
            4678
          ],
          "dtype": "float64"
        },
        "I": {
          "key": "frame2_I",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "F": {
          "key": "frame2_F",
          "shape": [
            4678
          ],
          "dtype": "float64"
        },
        "J": {
          "file": "frame2_J.npz",
          "shape": [
            4678,
            4678
          ]
        },
        "delta": {
          "key": "frame2_delta",
          "shape": [
            4678
          ],
          "dtype": "float64"
        },
        "trial": {
          "key": "frame2_trial",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "It": {
          "key": "frame2_It",
          "shape": [
            4680
          ],
          "dtype": "float64"
        },
        "ft": {
          "key": "frame2_ft",
          "shape": [
            4678
          ],
          "dtype": "float64"
        },
        "Ft": {
          "key": "frame2_Ft",
          "shape": [
            4678
          ],
          "dtype": "float64"
        }
      },
      "newton_balance": {
        "raw_residual_inf_A": 0.0001268002959462315,
        "undamped_update_inf_V": 0.023070079333979664,
        "failed_rows": 175,
        "worst_normalized_rows": [
          {
            "node": 2067,
            "residual_A": -2.4865930250881815e-09,
            "limit_A": 1.000046404388139e-12,
            "ratio": 2486.4776416146015,
            "delta_V": 0.018565225773850644
          },
          {
            "node": 2483,
            "residual_A": 2.4865924066186047e-09,
            "limit_A": 1.0000563233475625e-12,
            "ratio": 2486.4523612980615,
            "delta_V": -0.018192995358877112
          },
          {
            "node": 2016,
            "residual_A": -1.8004315863127655e-09,
            "limit_A": 1.0000338411308499e-12,
            "ratio": 1800.3706597336911,
            "delta_V": 0.01599782001495553
          },
          {
            "node": 2432,
            "residual_A": 1.8004343580756195e-09,
            "limit_A": 1.0000423964001047e-12,
            "ratio": 1800.3580293762743,
            "delta_V": -0.015879433528641948
          },
          {
            "node": 2066,
            "residual_A": -1.7256988172744085e-09,
            "limit_A": 1.0000319003106433e-12,
            "ratio": 1725.6437687021273,
            "delta_V": 0.02183802900633195
          },
          {
            "node": 2482,
            "residual_A": 1.7256976540745552e-09,
            "limit_A": 1.0000408777976003e-12,
            "ratio": 1725.6271142386458,
            "delta_V": -0.02135960150201129
          },
          {
            "node": 2017,
            "residual_A": -1.7204400482330904e-09,
            "limit_A": 1.0000319030814778e-12,
            "ratio": 1720.3851626450733,
            "delta_V": 0.020671679289685493
          },
          {
            "node": 2433,
            "residual_A": 1.7204384791079438e-09,
            "limit_A": 1.0000408806421329e-12,
            "ratio": 1720.3681493532933,
            "delta_V": -0.02034892235508089
          },
          {
            "node": 2050,
            "residual_A": -1.0493664805220152e-09,
            "limit_A": 1.000019333202331e-12,
            "ratio": 1049.3461932997448,
            "delta_V": 0.023070079333979664
          },
          {
            "node": 2466,
            "residual_A": 1.0493662574338657e-09,
            "limit_A": 1.000026120280307e-12,
            "ratio": 1049.338848409008,
            "delta_V": -0.022467680157339992
          }
        ]
      }
    }
  ]
}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
4ff5dcd0bca1d67ca6aed3ea8d334d6b098b56a3b41d3f14560ec84e9030400f  ./exception.json
ab58656f100b40f3f191eaecc88eee302427495a4b75f0696cc226e632ef211c  ./failed_iterate.npz
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
aca208155f4d465cb9fc87bf10db2b454a72146291625818ee0105633dfced59  ./frame2_J.npz
fb32c039ffc2c4d3d7559e7ca157686e9bab800c687d6054649ad06bb37a9ace  ./frame2_base.npz
2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe  ./frame2_self_C.npz
4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2  ./frame2_self_G.npz
2aa4c1a997c27de547023f24d217c20ea3bd7143fb91fe704411484fc4f814a2  ./metadata/execution_timing.csv
6614c1f99f67347da87d4688e7fdb8d8fc9c86420dcf326d8f88598f11ee9cfe  ./plan.txt
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  ./run-exit.txt
d5f7b7d02dc5b8739c343c55980490510748731fb2fdb88c72e1d4fbbdc40a92  ./run.log
28a34a4ec1452a8b7f53adcd8089588a8dd5eb211b745e0488ccd7f2777bfd38  ./run/region_manifest.json
```

No correction or numerical acceptance implied. ChatGPT must examine actual onset, steps and exception.
