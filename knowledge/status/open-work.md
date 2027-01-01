---
type: status
status: open
description: Current unresolved implementation and integration work across branches, GUI, rule-based player, MCTS, and Weis.
---

# Open Work

This file separates unresolved work that was identified during the rule-based
player validation and branch integration. It is not an implementation plan and
does not authorize code changes.

## Branch and integration state

- `master` contains the merged cleanup and guardrail work.
- `refactor/main-runner` and `chore/agent-guardrails` remain available as
  local branches.
- The WIP branch is no longer necessary for its source changes because those
  changes are merged into master.
- The cleanup and guardrails worktrees remain locally available until their
  contents are verified and the worktrees are removed.
- The final merge on master is commit `b204525`.
- `pyschieber/games.pickle` is tracked. `*.pickle` ignores only future
  untracked pickle files.

## Rule-based player

The rule-based player is improved, but it still needs separate scenario work:

- It prefers trump cards in situations where a partner has already won or may
  win the trick.
- It can spend trumpf even when preserving trump control would help the team.
- It needs team-oriented over individual-trick scoring.
- It may return a deterministic fallback, but that fallback is not yet a
  verified strategy result.
- Conflict 003 remains protected under the existing trump-selection heuristic.
- Conflict 004 is partially characterized:
  - Partner-led Nell with opponent Ace and Jack plus Nell plays Jack.
  - Partner-led Nell with opponent Ace and Jack alone plays Jack.
  - Trumpf-role Jack plus Nell with opponent Ace plays Jack.
  - Fourth-player partner-led Nell against Ace plays Nell.
- Other Nell-location and remaining-trump distributions remain unresolved.

## MCTS handoff

The handoff contract is now separable from the rule-based fallback:

- `JassStrategy.choose_card()` may return `None`.
- RuleBasedPlayer may return the first allowed card as a deterministic fallback.
- TreePlayer may intercept `None` and run IS-MCTS below the remaining-card
  threshold.
- The threshold remains at the existing value of two cards.
- Threshold, role, table-position, and mode sweeps remain open.
- No benchmark has yet established whether MCTS improves paired win rate or
  point differential.

## Weis

Weis implementation is deferred.

- `allow_weis` is present in the tournament and game API.
- `wies_rules.py` is incomplete and disconnected.
- No player declaration interface exists.
- A separate lifecycle design is required before code or benchmarks.

## GUI

The GUI is integrated and has 28 passing CLI/GUI tests. It is not yet verified
as a complete product experience.

Open points:

- `TournamentConfig.gui_enabled` currently defaults to true even though
  CLI behavior and tests define GUI mode as opt-in through `--gui`.
- Direct `main(gui_enabled=False)` or `main(gui_enabled=True)` overrides
  should remain explicit and documented.
- Confirm that the window appears when launched through VS Code.
- Confirm that a human seat is configured deliberately.
- Confirm that default no-human runs use omniscient view intentionally.
- Confirm that Tkinter prompt and worker-thread behavior remain stable.
- Diagnose hint-player setup and separate hint failures from move failures.
- Confirm replay and live view behave consistently.
- Confirm close/pause/single-step behavior under real tournament runs.

## Branch cleanup

- Remove the guardrails worktree after the branch is no longer needed.
- Remove the cleanup worktree after the main merge is reviewed.
- Delete the WIP branch after its no-longer-needed WIP checkpoint is reviewed.
- Keep local branch deletion separate from remote branch deletion.

## Validation

The main branch has:

- 28 CLI/GUI tests pass except `test_tournament_config_gui_is_disabled_by_default`,
  which exposes the dataclass default mismatch.
- 125 non-statistical rule-based tests passing in earlier focused runs.
- Pillow installed in the repository `.venv`.
- `*.pickle` ignored as an ignore rule, while tracked pickle files remain tracked.
