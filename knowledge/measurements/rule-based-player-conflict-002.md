---
type: measurement
status: observed
description: Compare the current second-highest-trump lead at three trumps against a lead-Ace-at-three variant.
---

# Rule-Based Player Conflict 002 Measurement

Conflict 002 compared the current pushed-Ace behavior, which leads the
second-highest trump with exactly three trumps, against a variant that leads
Ace. The four-trump Ace lead remained unchanged.

Both variants ran 100 fixed-seed paired benchmarks against ChallengePlayer and
GreedyPlayer.

| Variant | Opponent | Win rate | Average point difference | Illegal moves |
|---|---|---:|---:|---:|
| Current | ChallengePlayer | 42% | -8.48 | 0 |
| Lead Ace at three | ChallengePlayer | 41% | -9.54 | 0 |
| Current | GreedyPlayer | 92% | 116.28 | 0 |
| Lead Ace at three | GreedyPlayer | 92% | 113.94 | 0 |

The lead-Ace-at-three variant did not improve win rate and was slightly worse
on average point difference. The current second-highest lead at three trumps
and Ace lead at four trumps are retained.
