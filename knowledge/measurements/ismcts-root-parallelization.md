---
type: measurement
status: observed
description: Measure the serial and process-worker fixed-world IS-MCTS implementation.
---

# IS-MCTS Root Parallelization Measurement

The first implementation slice adds fixed root worlds with posterior
probabilities, largest-remainder simulation allocation, and optional
`ProcessPoolExecutor` workers.

Validation on Python 3.12:

| Check | Result |
|---|---|
| IS-MCTS test module | 19 passed |
| Ruff check on changed source and test | passed |
| Mypy on `ismcts.py` | passed |

The tests cover probability-weighted serial aggregation, probability-weighted
simulation budgets, and policy normalization across two process workers.
