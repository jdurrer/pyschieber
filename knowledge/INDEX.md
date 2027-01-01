# Knowledge Index

Use this spoke to compound non-trivial work into durable project context.

| Area | Purpose |
|---|---|
| [decisions/](decisions/) | Architectural choices and their rationale. |
| [status/](status/) | Current state, completed work, and known gaps. |
| [tasks/](tasks/) | Follow-up work and implementation notes. |
| [measurements/](measurements/) | Benchmarks, experiments, and observed results. |

| File Path | Type | Status | Description |
|---|---|---|---|
| decisions/copilot-workflow-hooks.md | decision | accepted | Use Copilot instructions and workspace hooks for the project workflow. |
| measurements/ismcts-optimization.md | measurement | observed | Measure IS-MCTS runtime and seeded action sequence before and after optimization. |
| measurements/ismcts-root-parallelization.md | measurement | observed | Measure the serial and process-worker fixed-world IS-MCTS implementation. |
| measurements/ismcts-world-count.md | measurement | observed | Replace IS-MCTS world upper-bound and Hamming sampling with exact DP counting and unseen-solution sampling. |
| measurements/rule-based-player-baseline.md | measurement | observed | Measure the rule-based player's fixed-seed paired baseline against ChallengePlayer and GreedyPlayer. |
| measurements/rule-based-player-conflict-001.md | measurement | observed | Compare current Jack-plus-one-trump handling against an always-lead-Jack variant. |
| measurements/rule-based-player-conflict-002.md | measurement | observed | Compare the current second-highest-trump lead at three trumps against a lead-Ace-at-three variant. |
| measurements/rule-based-player-final-pass.md | measurement | observed | Record the final fixed-seed paired benchmark pass for the rule-based player. |
| measurements/status-serialization.md | measurement | observed | Measure cached Game status serialization against forced re-serialization. |
| status/open-work.md | status | open | Current unresolved implementation and integration work across branches, GUI, rule-based player, MCTS, and Weis. |
| status/repository-structure.md | status | in_progress | Repository structure normalization has introduced a real CLI entrypoint and removed conflict and duplicate code. Naming and fixture migration remain. |
| tasks/gui-diagnosis.md | task | open | Diagnose the integrated Tkinter GUI and establish a reliable live and VS Code entrypoint. |

