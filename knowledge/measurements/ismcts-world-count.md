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
- 4 focused TreePlayer tests pass, including search construction without cached world counts.
- The focused pair completed in 128.20 seconds.
- Ruff and mypy pass for the changed implementation.

The runtime now replaces unique enumeration with exact, weighted
card-to-player sampling in `card_distribution.py`. A completion-count table is
built once in the solver constructor and reused for every sample. This removes
the CPMpy/OR-Tools solve loop and yields exact uniform sampling for card domains
and hand-size constraints.
