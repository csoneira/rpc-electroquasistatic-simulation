# RPC-136 controlled active split irradiation onset

Candidate: `b793cf902ee1912b6d97802aad8a3cd83a859eca`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc136-2026-12-15_15-19-34`.

state=EXECUTED; preflight_and_evidence_exit=0; numerical_exit=0; elapsed=11s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at b793cf9 Certify adjacent grouped rounded exports against exact nearest residual
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58
version = "0.3.0"
RPC136_INPUTS {"seed": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc125-2026-12-15_13-32-28/seed.npz", "sha256": "cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"}, "source": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/failed_iterate.npz", "sha256": "ab58656f100b40f3f191eaecc88eee302427495a4b75f0696cc226e632ef211c"}, "C": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_C.npz", "sha256": "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"}, "G": {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_G.npz", "sha256": "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"}}
RPC136_ONSET {"fixed_V": [0.0, 2000.0], "flux_Hz_cm2": 1000.0, "source_abs_sum_A": 1.3019304290569967e-07}
RPC136_CURRENT {"step": "step_00_001", "dt_s": 0.001, "exact_pass": true, "worst_node": 554, "max_free_normalized_error": 8.760499767454985e-06, "worst_free_residual_A": -1.9006595138451457e-22, "worst_free_limit_A": 2.169578864559809e-17, "terminal_normalized_error": 1.2693527007795443e-09, "terminal_current_A": [-2.093274636873441e-09, 2.093274636873441e-09], "terminal_net_A": 5.441143527175376e-26, "backend_normalized_error": 8.76050028174926e-06, "backend_free_residual_inf_A": 1.9006596254253448e-22, "iterations": 3, "source_net_A": 0.0, "source_abs_sum_A": 1.3013875251109354e-07, "source_max_abs_A": 4.490160575305618e-09, "source_nonzero_nodes": 100, "gap_field_min_V_m": 70511.91923700535, "gap_field_max_V_m": 9999971.356438387}
RPC136_CURRENT {"step": "step_00_002", "dt_s": 0.001, "exact_pass": true, "worst_node": 553, "max_free_normalized_error": 5.396903993610326e-06, "worst_free_residual_A": 1.2282019344954645e-22, "worst_free_limit_A": 2.2757527944717868e-17, "terminal_normalized_error": 2.6893897015791963e-06, "terminal_current_A": [-2.1878965824798522e-09, 2.187896582479732e-09], "terminal_net_A": -1.2037153368349767e-22, "backend_normalized_error": 5.396906446842026e-06, "backend_free_residual_inf_A": 1.2282024927903541e-22, "iterations": 2, "source_net_A": 0.0, "source_abs_sum_A": 1.300847377884159e-07, "source_max_abs_A": 4.488473420797119e-09, "source_nonzero_nodes": 100, "gap_field_min_V_m": 70510.81141284065, "gap_field_max_V_m": 9999945.801803853}
RPC136_CURRENT {"step": "step_00_003", "dt_s": 0.002, "exact_pass": true, "worst_node": 3777, "max_free_normalized_error": 6.789820963245675e-06, "worst_free_residual_A": 1.6698104833205149e-22, "worst_free_limit_A": 2.4592849978805786e-17, "terminal_normalized_error": 7.605343395782344e-07, "terminal_current_A": [-2.3721503578785322e-09, 2.3721503578784954e-09], "terminal_net_A": -3.684257417739994e-23, "backend_normalized_error": 6.789825248876197e-06, "backend_free_residual_inf_A": 1.6698115372791997e-22, "iterations": 2, "source_net_A": 0.0, "source_abs_sum_A": 1.2997775475638836e-07, "source_max_abs_A": 4.485165068757371e-09, "source_nonzero_nodes": 100, "gap_field_min_V_m": 70508.57016335562, "gap_field_max_V_m": 9999890.110324226}
RPC136_SUMMARY {"completed": true, "failure": null, "certified_elapsed_s": 0.004, "records": [{"step": "step_00_001", "dt_s": 0.001, "exact_pass": true, "worst_node": 554, "max_free_normalized_error": 8.760499767454985e-06, "worst_free_residual_A": -1.9006595138451457e-22, "worst_free_limit_A": 2.169578864559809e-17, "terminal_normalized_error": 1.2693527007795443e-09, "terminal_current_A": [-2.093274636873441e-09, 2.093274636873441e-09], "terminal_net_A": 5.441143527175376e-26, "backend_normalized_error": 8.76050028174926e-06, "backend_free_residual_inf_A": 1.9006596254253448e-22, "iterations": 3, "source_net_A": 0.0, "source_abs_sum_A": 1.3013875251109354e-07, "source_max_abs_A": 4.490160575305618e-09, "source_nonzero_nodes": 100, "gap_field_min_V_m": 70511.91923700535, "gap_field_max_V_m": 9999971.356438387}, {"step": "step_00_002", "dt_s": 0.001, "exact_pass": true, "worst_node": 553, "max_free_normalized_error": 5.396903993610326e-06, "worst_free_residual_A": 1.2282019344954645e-22, "worst_free_limit_A": 2.2757527944717868e-17, "terminal_normalized_error": 2.6893897015791963e-06, "terminal_current_A": [-2.1878965824798522e-09, 2.187896582479732e-09], "terminal_net_A": -1.2037153368349767e-22, "backend_normalized_error": 5.396906446842026e-06, "backend_free_residual_inf_A": 1.2282024927903541e-22, "iterations": 2, "source_net_A": 0.0, "source_abs_sum_A": 1.300847377884159e-07, "source_max_abs_A": 4.488473420797119e-09, "source_nonzero_nodes": 100, "gap_field_min_V_m": 70510.81141284065, "gap_field_max_V_m": 9999945.801803853}, {"step": "step_00_003", "dt_s": 0.002, "exact_pass": true, "worst_node": 3777, "max_free_normalized_error": 6.789820963245675e-06, "worst_free_residual_A": 1.6698104833205149e-22, "worst_free_limit_A": 2.4592849978805786e-17, "terminal_normalized_error": 7.605343395782344e-07, "terminal_current_A": [-2.3721503578785322e-09, 2.3721503578784954e-09], "terminal_net_A": -3.684257417739994e-23, "backend_normalized_error": 6.789825248876197e-06, "backend_free_residual_inf_A": 1.6698115372791997e-22, "iterations": 2, "source_net_A": 0.0, "source_abs_sum_A": 1.2997775475638836e-07, "source_max_abs_A": 4.485165068757371e-09, "source_nonzero_nodes": 100, "gap_field_min_V_m": 70508.57016335562, "gap_field_max_V_m": 9999890.110324226}], "scope": "controlled active split onset from retained ordinary 100s seed; not native cold start"}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
b97ae5efb52b8cb74473a67d32eb952c5a524a2cb82f839dd2aa50587bd5ebbb  ./initial_pair.npz
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  ./run-exit.txt
902db43e5b682d0de975786b58cc2263e7a9b2e31f53aa1209f7aa022e293b7d  ./run.log
e39a04115c3550b5d4f0c2591b05e6afbf48862fcec1f0acc5d7da2ae9252fe5  ./shutdown.py
df95420ca7577fb0a6289608405c4f2a21b2cce52b9d9fcf8b8edd164d3f7f8a  ./shutdown_summary.json
ee25356fbc34c50675eb617ca5408eb2a9715c295432134088767ab4eb46182c  ./step_00_001_after.npz
556c2259522372738c0320d122348f913683e5d191fd38692176eb4b0df2e743  ./step_00_001_before.npz
855fdc616ab75e0e7997da79796a677d1f2ac1e704d1e20db4629cc461887276  ./step_00_002_after.npz
234ef0194964164f0596827eb8ebae37d743e09a6dfbe8c0ccc3181491454464  ./step_00_002_before.npz
1ccd7561c393fb0f4483d1f0e6600604a7fa0cbb9fb539c95fecabebd79a8384  ./step_00_003_after.npz
0f9c4a8452922c3098b4f983cca2799f8576e39202d03ed5cf9d352bd49d0f4f  ./step_00_003_before.npz
```

Diagnostic only; no native split cycle or independent spatial verification implied.
