---
type: measurement
status: observed
description: Measure the rule-based player's fixed-seed paired baseline against ChallengePlayer and GreedyPlayer.
---

# Rule-Based Player Baseline

The baseline ran 100 paired benchmarks per opponent with
`BenchmarkConfig(pair_count=100, seed_start=0)`. Each pair contained two
one-round games with the same exact seat hands and swapped teams. The benchmark
used no counting factor and disabled Weis.

The process-wide random state was reset to the pair seed before each game and
restored after the pair. The runner recorded rejected move attempts as illegal
moves.

| Opponent | Win rate | Average point difference | Illegal moves | Runtime |
|---|---:|---:|---:|---:|
| ChallengePlayer | 43% | -2.82 | 0 | 19.38 seconds |
| GreedyPlayer | 91% | 119.76 | 0 | 7.29 seconds |

The RuleBasedPlayer team was team zero in both comparisons. Positive point
differences favor RuleBasedPlayer.

This is a pre-change baseline, not a statistical confidence claim. The sample
uses one round per game, so it measures short-game behavior rather than a
complete tournament reaching a point limit. The run also emitted existing
bottom-up passing-card debug messages; removing that output is a later
implementation task.

## Post-defect rerun

After the Phase 2 and selected Phase 3 fixes, the current implementation was
rerun with the same 100-pair fixed-seed configuration.

| Opponent | Win rate | Average point difference | Illegal moves |
|---|---:|---:|---:|
| ChallengePlayer | 42% | -8.48 | 0 |
| GreedyPlayer | 92% | 116.28 | 0 |

This rerun establishes the current checkpoint for future optimization. It is
not a final optimization result, and no trump-selection heuristic was changed.
