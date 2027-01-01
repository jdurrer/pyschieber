---
type: measurement
status: observed
description: Replace IS-MCTS world upper-bound and Hamming sampling with exact DP counting and unseen-solution sampling.
---

# IS-MCTS World Count

The card-distribution CSP now has exact world counting based on dynamic
programming over card rows and the four remaining hand-count states. A
possibility row with no candidate player represents an already-played card and
does not consume a hand slot.

Validation:

- 7 focused CPMPy CSP tests pass.
- 4 focused TreePlayer tests pass, including exact `max_world_samples` wiring.
- The focused pair completed in 128.20 seconds.
- Ruff and mypy pass for the changed implementation.

`solve_iter()` tracks returned distributions and adds an exact-assignment
disjunction after a duplicate, guaranteeing that each call returns a unique
world until the exact count is exhausted.
