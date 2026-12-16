# RPC-119 balanced full trial candidate

Candidate: `6212890ba30102ba9a7b681d3f46fb3333e0ddb6`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc119-2026-12-15_10-18-14`.

state=PARTIAL/BLOCKED; preflight_and_evidence_exit=1; numerical_exit=not-run; elapsed=7s

Execution and plan summary:

```text
    ):
        """Scripted solver control test: trial is provisional until freshly certified."""
        from mrpc_sim.backends.api import ImplicitStepFailure
        from mrpc_sim.stage1_run.step_2_eqs_evolution import spatial_model_2d_linear_solver as solver
    
        class Model(solver.RPC2DLinearSolverMixin):
            cfg = {}
            local_flux_Hz_cm2 = np.array([1.])
            free_idx = np.array([1])
            fixed_idx = np.array([0])
            fixed_V = np.array([9000.])
            Cff = csc_matrix([[0.]])
            Gff = csc_matrix([[1e9]])
            Gfb = csc_matrix([[-1e9]])
    
            def deposition_result(self, V):
                # The second fresh evaluation may violate balance; never certify
                # using the stale line-search source or the damped update.
                source = fresh_source if len(solves) else -1e-8
                return SimpleNamespace(current_A=np.array([-source, source]))
    
            def deposition_residual_jacobian(self, deposition):
                return csc_matrix([[0.]])
    
            def source_vector(self, V):
                trials.append(V.copy())
                return np.array([1e-8, -1e-8]), None
    
        solves, trials = [], []
        def solve(*args, **kwargs):
            correction = 1e-6 if not solves else fresh_delta
            solves.append(correction)
            return SimpleNamespace(solution=np.array([correction]), solve_s=0.,
                factorization_s=0., preconditioner_setup_s=0., iterations=1,
                fallback_used=False, relative_residual=0.)
    
        monkeypatch.setattr(solver, "solve_sparse_system", solve)
        initial = np.array([9000., 9000.])
        model = Model()
        if succeeds:
            report = model.implicit_step_report(initial, 0.016, max_iter=max_iter)
            np.testing.assert_array_equal(report.potential_V, trials[0])
            assert report.diagnostics["newton_balanced_trial_certified"] is True
            assert report.diagnostics["nonlinear_iterations"] == 2
        else:
            with pytest.raises(ImplicitStepFailure, match="line search failed") as caught:
                model.implicit_step_report(initial, 0.016, max_iter=max_iter)
            assert caught.value.diagnostics["newton_balanced_trial_certified"] is False
        assert len(trials) == 8
>       assert len(solves) == max_iter
E       assert 1 == 2
E        +  where 1 = len([1e-06])

software/tests/test_newton_contract.py:219: AssertionError
=========================== short test summary info ============================
FAILED software/tests/test_newton_contract.py::test_2d_failed_descent_requires_existing_balance_and_full_small_correction[-1e-08-1e-06-False]
FAILED software/tests/test_newton_contract.py::test_balanced_full_trial_requires_fresh_undamped_certification[1e-09--1e-08-2-True]
FAILED software/tests/test_newton_contract.py::test_balanced_full_trial_requires_fresh_undamped_certification[1e-06--1e-08-2-False]
FAILED software/tests/test_newton_contract.py::test_balanced_full_trial_requires_fresh_undamped_certification[1e-09--1.0-2-False]
4 failed, 22 passed in 3.16s
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
```

No full-cycle or independent conservation certification implied. ChatGPT must review the candidate evidence.
