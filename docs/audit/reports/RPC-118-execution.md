# RPC-118 execution — retained-state Newton replay

Candidate: `36a3ae2390052622dde5e9d7c6b9c13227524812`. The prepared replay loaded retained RPC-116/RPC-117 state and replayed the 11 recorded active attempts with the unchanged candidate and physical inputs. It did not perform a cold start or alter the trajectory.

## Result

The replay recorded 9 accepted attempts and reproduced 2 solver errors at step 1051, attempt 1 (`first_half`) and attempt 2 (`full`), both with `dt=0.016 s`. Both failures had raw assembled residual infinity norm `1.222174984974758e-4 A`, normalized merit `0.0174799576`, undamped update infinity norm `1.07570714e-6 V` against `1e-7 V` voltage tolerance. The retained final voltage matched exactly (`max_abs_difference=0 V`).

At each failed attempt, all eight line-search trials were captured:

| λ | Raw residual (A) | Normalized merit |
|---:|---:|---:|
| 1 | 2.44019653e-4 | 0.02846710 |
| 1/2 | 2.43996945e-4 | 0.02846445 |
| 1/4 | 1.63489743e-4 | 0.01907256 |
| 1/8 | 2.44283897e-4 | 0.02849793 |
| 1/16 | 2.03544406e-4 | 0.02374526 |
| 1/32 | 2.43995849e-4 | 0.02846433 |
| 1/64 | 1.62666873e-4 | 0.01897656 |
| 1/128 | 1.38694211e-4 | 0.02246936 |

The edge-wise residual infinity norm was `1.47701940e-4 A`; edge-vs-assembled residual difference was `2.16908729e-4 A`. The diagnostic alternative linear RHS gave correction `1.07510100e-6 V`, differing by `1.14935118e-9 V` from the actual update. Diagonal reconstruction differences were `3.72529030e-8 S` for G and `6.17962079e-26 F` for C. This edge evaluation is the same discrete network, not an independent discretization or spatial accuracy certificate.

Replay summary: 9 accepted, 2 failures, exact final state. The artifacts and hashes are retained at `$HOME/rpc-eqs-audit-artifacts/rpc118-2026-12-15_09-37-52/`. The prepared script completed replay/evidence collection but exited 2 before publication: shell syntax error at line 97 while writing the handover (`syntax error near unexpected token '('`). This report is the subsequent docs-only publication; no replay was repeated. ChatGPT reviews the evidence before selecting any next correction. No solver changes, tolerance changes, or physical validation claims are made here.
