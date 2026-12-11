---
type: measurement
status: observed
description: Measure IS-MCTS runtime and seeded action sequence before and after optimization.
---

# IS-MCTS Optimization Measurement

The benchmark ran 100 complete games with two TreePlayer instances, fixed deal
seeds, fixed NumPy and OR-Tools seeds, and 3,500 simulations per IS-MCTS
decision. The benchmark forced IS-MCTS when each player had two or fewer cards,
matching the search trigger in TreePlayer.

| Path | 10 games | 100 games | IS-MCTS decisions |
|---|---:|---:|---:|
| Original internals | 285.345 seconds | Not run | 80 |
| Optimized internals | 175.980 seconds | 1,597.561 seconds | 800 |

The matched 10-game run reduced runtime by 38.3 percent. The optimized 100-game
run reduced the projected original runtime by 44.0 percent. Both paths produced
the same SHA-256 action-sequence digest:

`ced05174f8f39213c653e90b3a003b2c5eb5088d1e57cf53e18c248211d13ab3`

The optimized implementation removes repeated status serialization from search
rollouts, avoids duplicate information-state key construction and action-value
evaluation, reuses already-computed legal actions for final policy padding, and
uses a lightweight state clone. The sequence digest guards the requested
behavioral invariant.
