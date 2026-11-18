# Ion-collection sensitivity development note

An asymmetric positive-ion collection factor was implemented and swept on a development branch as a sensitivity experiment. The `f_ion < 1` model was then **rejected as a physical production model** because the electron-side charge was retained while the missing positive-ion charge was not represented anywhere else in the EQS system. The resulting detector-node source violates charge conservation.

The rejected implementation, its sweep script, tests, configuration parameter and dedicated workflow were intentionally **not merged into `main`**. Production `main` retains the conservative equal-and-opposite avalanche interface source. The scientific reasoning from the experiment is preserved in `docs/research_notes/2026_10_08_RESEARCH_ION_COLLECTION_FACTOR.md`.

A follow-up research idea proposed by **C. Soneira-Landín on 2026-10-07** is to seek a real open-system mechanism that can reproduce the useful qualitative effect without violating global charge conservation: force the detector gas through the active gap fast enough that some avalanche positive ions leave the active gas volume through a nearby outlet before they are collected on the local resistive cathode. The missing local cathode charge would then appear as an explicit charged outlet flux and would ultimately neutralize outside the active gap.

A targeted literature check found established RPC work on ordinary and direct-flow gas exchange, positive-ion swarm transport, and gas-flow transport of irradiation products/ionic chemistry, but no direct precedent was identified for intentionally using ultrafast gas flow to clear ordinary avalanche positive ions in order to reduce local electrode charging or rate-induced field sag. This is recorded as "no direct precedent found in the targeted search", not as a formal novelty claim.

See `docs/proposals/2026_10_08_PROPOSAL_FAST_GAS_ION_CLEARING_IDEA.md` for the attributed research idea, transport criterion, feasibility scale, literature comparison and future-study requirements.
