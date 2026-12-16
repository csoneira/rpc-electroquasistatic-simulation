# RPC-147 independent exact native full-trajectory conservation

Candidate: `b793cf902ee1912b6d97802aad8a3cd83a859eca`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc147-2026-12-15_17-22-28`.

state=EXECUTED; preflight_and_evidence_exit=0; numerical_exit=0; elapsed=94s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at b793cf9 Certify adjacent grouped rounded exports against exact nearest residual
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58
version = "0.3.0"
RPC147_INPUTS verified 9 primary hashes and 1266 manifest entries
RPC147_PROGRESS {"supersteps": 50, "advances": 150, "elapsed_s": 7.456173334999221}
RPC147_PROGRESS {"supersteps": 100, "advances": 300, "elapsed_s": 15.798113550999915}
RPC147_PROGRESS {"supersteps": 150, "advances": 450, "elapsed_s": 24.99736234899956}
RPC147_PROGRESS {"supersteps": 200, "advances": 600, "elapsed_s": 33.504684280999754}
RPC147_PROGRESS {"supersteps": 250, "advances": 750, "elapsed_s": 42.19927690399982}
RPC147_PROGRESS {"supersteps": 300, "advances": 900, "elapsed_s": 51.337833441999464}
RPC147_PROGRESS {"supersteps": 350, "advances": 1050, "elapsed_s": 62.34882668999944}
RPC147_PROGRESS {"supersteps": 400, "advances": 1200, "elapsed_s": 74.74427349199959}
RPC147_SUMMARY {"completed": true, "failure": null, "solver_calls": 0, "certified_advances": 1242, "prior_exact_samples_reproduced": 30, "stage_counts": {"full": 414, "first_half": 414, "second_half": 414}, "max_free_ratio": {"id": 825, "value": 0.04843889142393493}, "max_terminal_ratio": {"id": 42, "value": 0.001968853046973324}, "max_energy_relative_defect": {"id": 1229, "value": 2.825764243837886e-11}, "impulses": [{"free_pass": true, "failed_rows": 0, "worst_node": 1285, "max_free_ratio": 2.5869466761166835e-06, "terminal_pass": true, "terminal_ratio": 2.1637694851682496e-11, "terminal_values": [-2.329176553427594e-08, 2.329176553427594e-08], "time_s": 10.0, "flux_only": false, "pair_unchanged": false}, {"free_pass": true, "failed_rows": 0, "worst_node": 0, "max_free_ratio": 0.0, "terminal_pass": true, "terminal_ratio": 0.0, "terminal_values": [0.0, 0.0], "time_s": 100.0, "flux_only": true, "pair_unchanged": true}, {"free_pass": true, "failed_rows": 0, "worst_node": 0, "max_free_ratio": 0.0, "terminal_pass": true, "terminal_ratio": 0.0, "terminal_values": [0.0, 0.0], "time_s": 1000.0, "flux_only": true, "pair_unchanged": true}, {"free_pass": true, "failed_rows": 0, "worst_node": 1285, "max_free_ratio": 2.5869680654434684e-06, "terminal_pass": true, "terminal_ratio": 2.1637691158050198e-11, "terminal_values": [2.329176553427594e-08, -2.329176553427594e-08], "time_s": 10000.0, "flux_only": false, "pair_unchanged": false}], "max_stored_reaction_difference_A": 5.293955920339377e-23, "max_stored_integrated_charge_difference_C": 4.235164736271502e-22, "finite_terminal_charge_C": [-3.397864686836968e-05, 3.397864686836968e-05], "impulse_terminal_charge_C": [1.149088918037419e-30, -1.3211513529351895e-30], "sample_labels": ["sample_00000_at", "sample_00010_pre", "sample_00010_post", "sample_00099_at", "sample_00100_pre", "sample_00100_post", "sample_00101_at", "sample_00500_at", "sample_00999_at", "sample_01000_pre", "sample_01000_post", "sample_01001_at", "sample_09999_at", "sample_10000_pre", "sample_10000_post", "sample_10001_at", "sample_11000_at"], "all_certificates_pass": true, "scope": "all native baseline trials and accepted half advances, exact integer arithmetic; not refined trajectories or independent microscopic closure"}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
01e653a9f8fd6532c6971090850c3ab8561b030d883bb1675bf7b3f6ff0b6f8e  ./certificates.jsonl
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  ./run-exit.txt
839e332ecdcf3dbdf41db4b1de689708a794ccfec1b3c2c4c189d3820a85ee86  ./run.log
c6ce36aedb53b9f0a906830d4e2d84b3943ab00a5bc00ccdcf9a35faab2b76c6  ./shutdown.py
ec85204a55217795f268635a55ff011aefac12b2bc215d1005b2930d117bf1af  ./shutdown_summary.json
```

Offline exact native trajectory verification; no new electrical solve.
