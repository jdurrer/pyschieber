# Project Benchmarks

Use this to test bots against each other and compare their strengths.

The benchmark runner uses a fixed seed schedule and runs every pair twice with
the same exact seat hands and swapped teams. It reports team-zero win rate,
average point difference, illegal moves, and runtime.

```python
from benchmark.runner import BenchmarkConfig, run_benchmark, run_benchmark_pair

config = BenchmarkConfig(pair_count=100, seed_start=0)
result = run_benchmark(
    config,
    lambda seed: run_benchmark_pair(seed, team_0, team_1),
)
```

The same seed produces the same deal on every run. Player randomness is reset
for each game and the process-wide random state is restored afterward.