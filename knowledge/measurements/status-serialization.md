---
type: measurement
status: observed
description: Measure cached Game status serialization against forced re-serialization.
---

# Status Serialization Measurement

The focused benchmark used the same representative `GameState` with nine completed tricks and timed 10,000 `get_status()` calls under Python 3.12.

| Path | 10,000 calls |
|---|---:|
| Cached completed-trick serialization | 0.090133 seconds |
| Forced completed-trick re-serialization | 1.230595 seconds |

The cached path was approximately 13.65 times faster in this run. This is an observation, not a CI threshold; machine-dependent timing should not gate tests.

The benchmark also confirmed that current table and scalar fields continue to be rebuilt for each status snapshot, while unchanged completed tricks are reused.