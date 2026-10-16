# 03 — Persistence

This stage immediately follows simulation for each resolved point.

Persistence is part of the canonical campaign execution and does not have a separate user-facing CLI. Primitive point outputs are written through `src/mrpc_sim/result_store.py` using the recording policy fixed before execution. Analysis must consume these stored results rather than rerunning physics.

The next user-visible stage is `../04_analysis/`.
