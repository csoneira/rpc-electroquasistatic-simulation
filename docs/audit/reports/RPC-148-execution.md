# RPC-148 independent exact intermediate refined-trajectory conservation

Candidate: `b793cf902ee1912b6d97802aad8a3cd83a859eca`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc148-2026-12-16_02-16-12`.

state=EXECUTED; preflight_and_evidence_exit=0; numerical_exit=0; elapsed=108s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at b793cf9 Certify adjacent grouped rounded exports against exact nearest residual
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58
version = "0.3.0"
RPC148_INPUTS verified 10 primary hashes and 1679 manifest entries
RPC148_PROGRESS {"supersteps": 50, "advances": 200, "elapsed_s": 11.587726521999997}
RPC148_PROGRESS {"supersteps": 100, "advances": 400, "elapsed_s": 24.236620743000003}
RPC148_PROGRESS {"supersteps": 150, "advances": 600, "elapsed_s": 38.88797292799998}
RPC148_PROGRESS {"supersteps": 200, "advances": 800, "elapsed_s": 50.75946596099999}
RPC148_PROGRESS {"supersteps": 250, "advances": 1000, "elapsed_s": 63.02354496699999}
RPC148_PROGRESS {"supersteps": 300, "advances": 1200, "elapsed_s": 75.06420374799998}
RPC148_PROGRESS {"supersteps": 350, "advances": 1400, "elapsed_s": 86.87847411299998}
RPC148_PROGRESS {"supersteps": 400, "advances": 1600, "elapsed_s": 98.421714017}
RPC148_SUMMARY {"completed": true, "failure": null, "solver_calls": 0, "certified_advances": 1656, "subdivisions": 4, "epoch_counts": {"1": 52, "2": 660, "3": 112, "4": 168, "5": 664}, "max_free_ratio": {"id": 69, "value": 0.09432957838182586}, "max_terminal_ratio": {"id": 54, "value": 0.0006748305058273081}, "max_energy_relative_defect": {"id": 1635, "value": 3.5501387141579507e-10}, "impulses": [{"free_pass": true, "failed_rows": 0, "worst_node": 1285, "max_free_ratio": 2.5869466761166835e-06, "terminal_pass": true, "terminal_ratio": 2.1637694851682496e-11, "terminal_values": [-2.329176553427594e-08, 2.329176553427594e-08], "time_s": 10.0, "flux_only": false, "pair_unchanged": false}, {"free_pass": true, "failed_rows": 0, "worst_node": 0, "max_free_ratio": 0.0, "terminal_pass": true, "terminal_ratio": 0.0, "terminal_values": [0.0, 0.0], "time_s": 100.0, "flux_only": true, "pair_unchanged": true}, {"free_pass": true, "failed_rows": 0, "worst_node": 0, "max_free_ratio": 0.0, "terminal_pass": true, "terminal_ratio": 0.0, "terminal_values": [0.0, 0.0], "time_s": 1000.0, "flux_only": true, "pair_unchanged": true}, {"free_pass": true, "failed_rows": 0, "worst_node": 1285, "max_free_ratio": 2.5869680654434286e-06, "terminal_pass": true, "terminal_ratio": 2.1637691158050227e-11, "terminal_values": [2.329176553427594e-08, -2.329176553427594e-08], "time_s": 10000.0, "flux_only": false, "pair_unchanged": false}], "max_stored_reaction_difference_A": 6.617444900424222e-24, "max_stored_integrated_charge_difference_C": 1.3211513457945318e-30, "finite_terminal_charge_C": [-3.3978691950749613e-05, 3.397869195074962e-05], "impulse_terminal_charge_C": [1.1490889122159336e-30, -1.3211513457945318e-30], "sample_labels": ["sample_00000_at", "sample_00010_pre", "sample_00010_post", "sample_00099_at", "sample_00100_pre", "sample_00100_post", "sample_00101_at", "sample_00500_at", "sample_00999_at", "sample_01000_pre", "sample_01000_post", "sample_01001_at", "sample_09999_at", "sample_10000_pre", "sample_10000_post", "sample_10001_at", "sample_11000_at"], "all_certificates_pass": true, "scope": "all intermediate refined accepted advances; exact integer arithmetic; not finest trajectory or independent microscopic closure"}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
f353e513b67eec0dcce17efe7a3ae99af4bc581d75488c0342252bfdb8786d9a  ./certificates.jsonl
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  ./run-exit.txt
d695b8abbec13dfedd4496ca8328824309691fb60fb3c8debe16fb8519b8bcd2  ./run.log
62bc185fdb0b3379f5573b073474d96a5b2fb8141bf8be70393da87e1556d35b  ./shutdown.py
10e8f68a8fd3b6252bb757e9ed6ea3eebdfdef0c2760552b554652995912281e  ./shutdown_summary.json
```

Offline exact intermediate refinement verification; no new electrical solve.
