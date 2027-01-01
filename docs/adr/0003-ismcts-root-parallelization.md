---
status: accepted
---

# IS-MCTS fixed-world root parallelization

IS-MCTS fixed worlds are represented by a posterior probability and a
determinizated `GameState`. The bot allocates the configured simulation budget
proportionally across fixed worlds, runs one independent tree per world, and
probability-weights the returned action policies. CPU workers are optional:
`world_workers=1` keeps the serial path; values above one use
`ProcessPoolExecutor`.

This is a deliberate distinction from standard IS-MCTS, which samples a root
determinization for each simulation in one shared information-set tree. GPU
parallelization is out of scope because the search has irregular Python control
flow, mutable game-state objects, and small endgames.

## Considered Options

- **Shared IS-MCTS tree across processes**: rejected for the first slice because
  synchronization and cross-process mutable-tree ownership add complexity.
- **Independent rollout processes only**: rejected as the first slice because
  it does not preserve fixed posterior-world semantics.
- **GPU kernels**: rejected because the code has no suitable tensorized state
  representation and CP-SAT/CSP sampling is not GPU-oriented.
