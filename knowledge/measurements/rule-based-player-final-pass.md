---
type: measurement
status: observed
description: Record the final fixed-seed paired benchmark pass for the rule-based player.
---

# Rule-Based Player Final Benchmark Pass

The final pass used 100 fixed-seed paired benchmark pairs per opponent. Each
pair used the same exact seat hands with teams swapped. Weis and counting
factor were disabled.

| Opponent | Win rate | Average point difference | Illegal moves | Runtime |
|---|---:|---:|---:|---:|
| ChallengePlayer | 46% | -1.54 | 0 | 28.79 seconds |
| GreedyPlayer | 88% | 109.90 | 0 | 13.08 seconds |

Compared with the post-defect rerun:

- ChallengePlayer improved from 42% to 46% and from -8.48 to -1.54.
- GreedyPlayer decreased from 92% to 88% and from +116.28 to +109.90.
- Illegal moves remained zero.

This is an observed comparison, not a confidence claim. The run did not change
trump-selection scoring or Weis behavior.
