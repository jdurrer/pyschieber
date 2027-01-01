---
type: measurement
status: observed
description: Compare current Jack-plus-one-trump handling against an always-lead-Jack variant.
---

# Rule-Based Player Conflict 001 Measurement

Conflict 001 compared the current behavior, which leads the other trump when
holding Jack plus one other trump after a push, against a variant that leads
Jack.

Both variants ran 100 fixed-seed paired benchmarks against ChallengePlayer and
GreedyPlayer. Each pair used identical seat hands with swapped teams.

| Variant | Opponent | Win rate | Average point difference | Illegal moves |
|---|---|---:|---:|---:|
| Current | ChallengePlayer | 42% | -8.48 | 0 |
| Always lead Jack | ChallengePlayer | 42% | -9.72 | 0 |
| Current | GreedyPlayer | 92% | 116.28 | 0 |
| Always lead Jack | GreedyPlayer | 92% | 114.92 | 0 |

The win rates are identical. The current behavior has a slightly better average
point difference against both baselines. It is retained for now. The source
article's three-bock exception was not isolated in this run and remains a
follow-up scenario.
