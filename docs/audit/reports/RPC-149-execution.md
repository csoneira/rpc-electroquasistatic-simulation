# RPC-149 independent exact finest refined-trajectory conservation

Candidate: `b793cf902ee1912b6d97802aad8a3cd83a859eca`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc149-2026-12-16_07-24-03`.

state=EXECUTED; preflight_and_evidence_exit=0; numerical_exit=0; elapsed=213s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at b793cf9 Certify adjacent grouped rounded exports against exact nearest residual
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58
version = "0.3.0"
RPC149_INPUTS verified 11 primary hashes and 3335 manifest entries
RPC149_PROGRESS {"supersteps": 50, "advances": 400, "elapsed_s": 20.460080608}
RPC149_PROGRESS {"supersteps": 100, "advances": 800, "elapsed_s": 45.41850524300003}
RPC149_PROGRESS {"supersteps": 150, "advances": 1200, "elapsed_s": 70.06759733600006}
RPC149_PROGRESS {"supersteps": 200, "advances": 1600, "elapsed_s": 95.40533721099996}
RPC149_PROGRESS {"supersteps": 250, "advances": 2000, "elapsed_s": 121.07119790599995}
RPC149_PROGRESS {"supersteps": 300, "advances": 2400, "elapsed_s": 144.52845854700013}
RPC149_PROGRESS {"supersteps": 350, "advances": 2800, "elapsed_s": 169.97613502700005}
RPC149_PROGRESS {"supersteps": 400, "advances": 3200, "elapsed_s": 196.21964349199993}
RPC149_SUMMARY {"completed": true, "failure": null, "solver_calls": 0, "certified_advances": 3312, "subdivisions": 8, "epoch_counts": {"1": 104, "2": 1320, "3": 224, "4": 336, "5": 1328}, "max_free_ratio": {"id": 1427, "value": 0.18957991569480742}, "max_terminal_ratio": {"id": 106, "value": 0.0035056611777915343}, "max_energy_relative_defect": {"id": 3270, "value": 7.772024622322286e-10}, "impulses": [{"free_pass": true, "failed_rows": 0, "worst_node": 1285, "max_free_ratio": 2.5869466761166835e-06, "terminal_pass": true, "terminal_ratio": 2.1637694851682496e-11, "terminal_values": [-2.329176553427594e-08, 2.329176553427594e-08], "time_s": 10.0, "flux_only": false, "pair_unchanged": false}, {"free_pass": true, "failed_rows": 0, "worst_node": 0, "max_free_ratio": 0.0, "terminal_pass": true, "terminal_ratio": 0.0, "terminal_values": [0.0, 0.0], "time_s": 100.0, "flux_only": true, "pair_unchanged": true}, {"free_pass": true, "failed_rows": 0, "worst_node": 0, "max_free_ratio": 0.0, "terminal_pass": true, "terminal_ratio": 0.0, "terminal_values": [0.0, 0.0], "time_s": 1000.0, "flux_only": true, "pair_unchanged": true}, {"free_pass": true, "failed_rows": 0, "worst_node": 1285, "max_free_ratio": 2.5869680654434083e-06, "terminal_pass": true, "terminal_ratio": 2.163769115805024e-11, "terminal_values": [2.329176553427594e-08, -2.329176553427594e-08], "time_s": 10000.0, "flux_only": false, "pair_unchanged": false}], "max_stored_reaction_difference_A": 3.308722450212111e-24, "max_stored_integrated_charge_difference_C": 6.776263578034403e-21, "finite_terminal_charge_C": [-3.397871510601294e-05, 3.397871510601294e-05], "impulse_terminal_charge_C": [1.1490889092790809e-30, -1.3211513421941704e-30], "sample_labels": ["sample_00000_at", "sample_00010_pre", "sample_00010_post", "sample_00099_at", "sample_00100_pre", "sample_00100_post", "sample_00101_at", "sample_00500_at", "sample_00999_at", "sample_01000_pre", "sample_01000_post", "sample_01001_at", "sample_09999_at", "sample_10000_pre", "sample_10000_post", "sample_10001_at", "sample_11000_at"], "all_certificates_pass": true, "scope": "all finest refined accepted advances; exact integer arithmetic; not independent microscopic closure, spatial accuracy or experimental validation"}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
7de7e895e7ff1d03c4fd176c43ff6acf90cff13582e52e3e4623862c0ddf03ce  ./certificates.jsonl
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  ./run-exit.txt
01bb4cd527e581123b9d2ef564d3849cf60812314744c0cae8e8f11e0b668129  ./run.log
d171a54cb8c38bedd0b4f5a09fb7990fc31c844558ec008d69cd30fc5830660b  ./shutdown.py
364fb390cf6c947c494cb4e7048446ac29684f1a2ce54ab8141dd488c21a0a94  ./shutdown_summary.json
```

Offline exact finest refinement verification; no new electrical solve.
