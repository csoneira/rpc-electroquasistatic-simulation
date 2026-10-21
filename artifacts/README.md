# Study artifacts

`artifacts/` contains **deliberately committed outputs from focused scientific/design studies**. These files are evidence attached to a specific study and are kept so results can be inspected without rerunning expensive simulations.

Current examples include trapezoidal spacers, embedded conductive cores,
external-HV routing, closed-RPC boundary comparisons, small assembly-stagger
studies, and the completed MARQ planar/spacer-array/spacer-material campaigns.

## What belongs here

A focused study may commit:

- `study_metadata.json` with configuration/provenance;
- compact CSV/JSON numerical summaries;
- representative plots needed to inspect the result;
- canonical raw point stores (`manifest.json`, `final_state.npz`, diagnostics/snapshots) when they are reasonably sized and materially useful for reproducibility.

Study drivers should normally live in `scripts/studies/` and use the canonical `mrpc_sim.simulation` facade.

## What does not belong here

Do not use `artifacts/` as the default output directory for arbitrary scans, validation reruns, scratch tests, or temporary plots.

Those belong in generated locations such as:

- `results/phase_space/` — canonical phase-space campaigns;
- `results/validation/` — regenerated validation outputs;
- other ignored `results/generated*` directories — temporary/reference-generation workflows.

Generated result trees are ignored by Git unless there is a deliberate decision to promote a result to tracked reference evidence.

## Reproducibility rule

A committed artifact should be traceable to a study script/config and should not be silently regenerated with changed physics under the same interpretation. If physics assumptions change materially, treat the result as a new study/version and record that in its metadata rather than overwriting provenance ambiguously.
