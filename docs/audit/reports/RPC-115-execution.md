# RPC-115 baseline diagnostic

Candidate: `cf7ef3433728503cfd195bae60b6c58f0f8fa2ac`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc115-2026-12-15_08-51-00`.

state=BASELINE_DIAGNOSTIC_RECORDED; preflight_and_evidence_exit=0; numerical_exit=1; elapsed=33s

Execution and plan summary:

```text
Previous HEAD position was da53631 Prepare v0.3.0 and adopt develop branch convention
HEAD is now at cf7ef34 Plan successive scientific releases: numerical reliability then microphysics interface
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849
version = "0.3.0"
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
output: /home/csoneira/rpc-eqs-audit-artifacts/rpc115-2026-12-15_08-51-00/run
fixed experiments:
  disk_spacers_direct__p0001: {"deposited_charge_model":"lippmann_riegler_qEg_lut","dimension":"2D","disk_spacer_diameter_mm":0.2,"gap_mm":0.2,"glass_thickness_mm":1.0,"layout":"aligned","rate_Hz_cm2":1000.0,"rho_ohm_cm":21000000000.0,"setup_id":"disk_spacers_active_direct","spacer_shape":"disk","voltage_per_gap_V":2000.0}
plan-only: no simulation executed and no output written
fixed experiments: 1
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_2d_linear_solver.py", line 102, in implicit_step_report
    return ordinary_step_report(self._implicit_step, potential_V, dt, tol, max_iter)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/eqs_solver.py", line 29, in ordinary_step_report
    raise ImplicitStepFailure(str(error), diagnostics) from error
mrpc_sim.backends.api.ImplicitStepFailure: 2D nonlinear EQS Newton line search failed: residual_inf_A=1.268003e-04

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc115-2026-12-15_08-51-00/capture.py", line 16, in <module>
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
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py", line 930, in run_transient
    timing_callback({
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/storage/timing_log.py", line 136, in write
    row["details_json"] = json.dumps(details, sort_keys=True, separators=(",", ":"))
  File "/usr/lib/python3.10/json/__init__.py", line 238, in dumps
    **kw).encode(obj)
  File "/usr/lib/python3.10/json/encoder.py", line 199, in encode
    chunks = self.iterencode(o, _one_shot=True)
  File "/usr/lib/python3.10/json/encoder.py", line 257, in iterencode
    return _iterencode(o, 0)
  File "/usr/lib/python3.10/json/encoder.py", line 179, in default
    raise TypeError(f'Object of type {o.__class__.__name__} '
TypeError: Object of type bool is not JSON serializable
```

Timing header and final records:

```text
timestamp_utc,proposal_id,run_id,point_id,dimension,code_revision,code_digest,event,step_index,attempt_index,simulated_time_s,dt_s,elapsed_s,node_count,free_unknown_count,elapsed_s_per_node,elapsed_s_per_1000_free_unknowns,rss_baseline_mib,peak_rss_mib,peak_rss_delta_mib,accepted_steps,rejected_attempts,newton_iterations,krylov_iterations,direct_fallbacks,max_linear_relative_residual,median_step_s,p95_step_s,median_s_per_1000_free_unknowns,p95_s_per_1000_free_unknowns,status,details_json
2026-12-15T08:51:32.638610+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,solver_attempt,1040,1,39.96599999999981,8.192,0.029965930996695533,4680,4678,6.402976708695627e-06,0.006405714193393659,63.1640625,104.12890625,40.96484375,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.02491252700565383,""field_change_limit"":0.01,""field_update_s"":7.052299770293757e-05,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":8.192,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.01167726900166599,""linear_backward_error_inf"":2.380120327323111e-16,""linear_relative_residual"":4.750758529045442e-15,""linear_solve_s"":0.0008436979987891391},""stage"":""full"",""status"":""completed""},{""dt_s"":4.096,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.013235258003987838,""linear_backward_error_inf"":2.380381872024532e-16,""linear_relative_residual"":4.5970322304751854e-15,""linear_solve_s"":0.0010745969993877225},""stage"":""first_half"",""status"":""completed""},{""dt_s"":4.096,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.3803818720238156e-16,""linear_relative_residual"":4.597032230488423e-15,""linear_solve_s"":0.0010059159976663068},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.02987921699968865,""linear_backward_error_inf"":2.380381872024532e-16,""linear_relative_residual"":4.750758529045442e-15,""linear_solve_s"":0.0029242109958431683,""normalized_gap_field_error"":0.0,""normalized_potential_error"":0.03376214881171162,""normalized_temporal_error"":0.03376214881171162,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":0.00030577446534242483,""signed_active_field_change"":null}"
2026-12-15T08:51:32.638951+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,record_state,1040,,48.15799999999981,8.192,2.706001396290958e-06,4680,4678,5.78205426557897e-10,5.784526285359038e-07,63.1640625,104.12890625,40.96484375,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T08:51:32.671321+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,solver_attempt,1041,1,48.15799999999981,16.384,0.03218449999985751,4680,4678,6.877029914499468e-06,0.006879970072650172,63.1640625,104.12890625,40.96484375,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.027540012008103076,""field_change_limit"":0.01,""field_update_s"":7.94060033513233e-05,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":16.384,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.010168491004151292,""linear_backward_error_inf"":2.3799895549730513e-16,""linear_relative_residual"":4.750545469570729e-15,""linear_solve_s"":0.0008965719971456565},""stage"":""full"",""status"":""completed""},{""dt_s"":8.192,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.017371521003951784,""linear_backward_error_inf"":2.380120327323111e-16,""linear_relative_residual"":4.750758529053197e-15,""linear_solve_s"":0.0008394520045840181},""stage"":""first_half"",""status"":""completed""},{""dt_s"":8.192,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.380120316201879e-16,""linear_relative_residual"":4.750758529055358e-15,""linear_solve_s"":0.0010455189985805191},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.03208875999553129,""linear_backward_error_inf"":2.380120327323111e-16,""linear_relative_residual"":4.750758529055358e-15,""linear_solve_s"":0.0027815430003101937,""normalized_gap_field_error"":0.0,""normalized_potential_error"":0.007066428875319476,""normalized_temporal_error"":0.007066428875319476,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":7.459000195041299e-05,""signed_active_field_change"":null}"
2026-12-15T08:51:32.671654+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,record_state,1041,,64.5419999999998,16.384,2.9510047170333564e-06,4680,4678,6.305565634686659e-10,6.308261472922951e-07,63.1640625,104.12890625,40.96484375,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T08:51:32.705626+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,solver_attempt,1042,1,64.5419999999998,32.768,0.033762130995455664,4680,4678,7.214130554584543e-06,0.007217214834428316,63.1640625,104.12890625,40.96484375,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.02773845600313507,""field_change_limit"":0.01,""field_update_s"":0.00010034200386144221,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":32.768,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.010018975001003128,""linear_backward_error_inf"":2.3799241257793823e-16,""linear_relative_residual"":4.750438952608505e-15,""linear_solve_s"":0.0008513700013281778},""stage"":""full"",""status"":""completed""},{""dt_s"":16.384,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.017719481002131943,""linear_backward_error_inf"":2.3799895156486314e-16,""linear_relative_residual"":4.750545469572486e-15,""linear_solve_s"":0.0013901880010962486},""stage"":""first_half"",""status"":""completed""},{""dt_s"":16.384,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.3799895089036947e-16,""linear_relative_residual"":4.7505454695734265e-15,""linear_solve_s"":0.0014180159996612929},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.03363808800349943,""linear_backward_error_inf"":2.3799895156486314e-16,""linear_relative_residual"":4.7505454695734265e-15,""linear_solve_s"":0.0036595740020857193,""normalized_gap_field_error"":0.0,""normalized_potential_error"":0.0004762273073365932,""normalized_temporal_error"":0.0004762273073365932,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":7.064084223657846e-06,""signed_active_field_change"":null}"
2026-12-15T08:51:32.706089+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,record_state,1042,,97.3099999999998,32.768,4.329995135776699e-06,4680,4678,9.252126358497219e-10,9.256081949073747e-07,63.1640625,104.12890625,40.96484375,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T08:51:32.733061+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,solver_attempt,1043,1,97.3099999999998,2.6900000000001967,0.026687424993724562,4680,4678,5.702441237975334e-06,0.005704879220548218,63.1640625,104.12890625,40.96484375,,,,,,,,,,,accepted,"{""enforce_max_gap_field_change"":false,""factorization_rebuilt"":true,""factorization_s"":0.021163826997508295,""field_change_limit"":0.01,""field_update_s"":6.794799992348999e-05,""gap_field_atol_V_m"":null,""gap_field_rtol"":0.0,""implicit_advances"":[{""dt_s"":2.6900000000001967,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.011284574000455905,""linear_backward_error_inf"":2.3806552318948377e-16,""linear_relative_residual"":4.5975084355650835e-15,""linear_solve_s"":0.0012757799995597452},""stage"":""full"",""status"":""completed""},{""dt_s"":1.3450000000000983,""solver"":{""factorization_rebuilt"":true,""factorization_s"":0.00987925299705239,""linear_backward_error_inf"":2.410298500551369e-16,""linear_relative_residual"":4.634900709080509e-15,""linear_solve_s"":0.0012329960009083152},""stage"":""first_half"",""status"":""completed""},{""dt_s"":1.3450000000000983,""solver"":{""factorization_rebuilt"":false,""factorization_s"":0.0,""linear_backward_error_inf"":2.4102985002596104e-16,""linear_relative_residual"":4.634900709095233e-15,""linear_solve_s"":0.0009183019938063808},""stage"":""second_half"",""status"":""completed""}],""implicit_solve_s"":0.026602439997077454,""linear_backward_error_inf"":2.410298500551369e-16,""linear_relative_residual"":4.634900709095233e-15,""linear_solve_s"":0.003427077994274441,""normalized_gap_field_error"":0.0,""normalized_potential_error"":9.80898563415772e-06,""normalized_temporal_error"":9.80898563415772e-06,""potential_atol_V"":1.0,""potential_rtol"":0.001,""relative_field_change"":1.0743348039686679e-07,""signed_active_field_change"":null}"
2026-12-15T08:51:32.733446+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,record_state,1043,,100.0,2.6900000000001967,1.1674004781525582e-05,4680,4678,2.4944454661379447e-09,2.4955119242252207e-06,63.1640625,104.12890625,40.96484375,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T08:51:32.733815+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,operation_update,,,100.0,,0.00021465899772010744,4680,4678,4.586730720515116e-08,4.588691699874037e-05,63.1640625,104.12890625,40.96484375,,,,,,,,,,,scheduled,{}
2026-12-15T08:51:32.734004+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,record_state,1043,,100.0,0.0,2.248001692350954e-06,4680,4678,4.80342241955332e-10,4.805476041793403e-07,63.1640625,104.12890625,40.96484375,,,,,,,,,,,,"{""current_history"":false,""field_history"":false,""potential_history"":false}"
2026-12-15T08:51:33.168340+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,point_failed,,,,,28.908238786003494,4680,4678,0.006176974099573396,6.179614960667698,63.1640625,104.12890625,40.96484375,,,,,,,,,,,TypeError,"{""error"":""Object of type bool is not JSON serializable""}"
2026-12-15T08:51:33.178783+00:00,disk_spacer_active_solver_assessment,run,disk_spacers_direct__p0001,2D,cf7ef3433728503cfd195bae60b6c58f0f8fa2ac,cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849,point_profile_summary,,,,,27.544324939030048,4680,4678,0.005885539516886762,5.8880557800406255,63.1640625,104.12890625,40.96484375,1043,0,0,0,0,,0.026209469004243147,0.02948566210179706,0.005602708209543212,0.006303048760538063,exception,"{""rss_measurement"":""process high-water mark; run each comparison in a separate process"",""work_counter_scope"":""reported advances only, including rejected attempts; failed advances may have unreported work""}"
```

Exception capture:

```json
{
  "type": "TypeError",
  "message": "Object of type bool is not JSON serializable",
  "frames": [
    {
      "function": "run_transient",
      "file": "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py",
      "line": 930,
      "scalars": {
        "initial_state_source": "model_default",
        "wall_time_before_transient_s": "0.29444346300442703",
        "transient_started": "43161.007487628",
        "execution_signature": "6bc7db5bfc4b0260081fc9c7e494821f25803da4060ea106b490d5412f4d0685",
        "horizon_s": "11000.0",
        "representation": "absolute",
        "initialization_started": "43161.023948406",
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
        "attempt_started": "43189.186725697",
        "solve_elapsed": "0.4338163270003861",
        "field_elapsed": "0.0",
        "solve_started": "43189.186727509",
        "half_dt": "0.001",
        "field_started": "43189.185522601",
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
    }
  ]
}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
ebfd4cdb8065c74537bdd7972cddbf3b50bd6fd97124ea74a95154cf46bbc17d  ./exception.json
b1b21de301636581a2c7206ef1740553495c9bbd07448b0a641bf40b2763eecc  ./failed_iterate.npz
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
f1ac28223123b480acd741cfa9a059e35c92a0c0eb247c0ef8103a3a6dbb24a6  ./metadata/execution_timing.csv
bb7c9f706f06254ba6d361be74057c4f14f38fc27d9d24d60d82f5ede59b4f61  ./plan.txt
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  ./run-exit.txt
234bb37f6762303f6df6d3f1b3be62157aed08b02727fc48304cdb4ed975f6f0  ./run.log
f4a1c3dcb15f141144b74d2bf8911d504e09ffcf04eaa11f5abb17ffbaf3f253  ./run/region_manifest.json
```

No correction or numerical acceptance implied. ChatGPT must examine actual onset, steps and exception.
