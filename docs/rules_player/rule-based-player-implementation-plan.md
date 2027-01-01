# Rule-Based Player Implementation Plan

## Objective

Validate and improve the rule-based player's playing strength without treating
advisory Jass guidance as legal requirements. The work proceeds in strict
phases and uses paired deals for comparison.

## Phase 1: Establish a trustworthy baseline

Status: complete. The fixed-seed paired runner and stored baseline are in place.

1. Add a benchmark configuration with fixed seeds and a documented sample size.
2. Make paired deals explicitly use the same card distribution with teams
   swapped.
3. Control all randomness in the deck and player decisions.
4. Record win rate, average point differential, illegal-move count, and runtime
   for each opponent.
5. Preserve the current implementation as the baseline before changing strategy.

Acceptance criteria:

- Repeating the same configuration produces identical results.
- A pair contains the same team card sets with teams swapped.
- The benchmark reports both win rate and point differential.
- The baseline run has zero illegal moves.

## Phase 2: Repair the test target

Status: complete. The trump-selection test now exercises rule-based classes,
and the random card fallback has been replaced with an explicit exception.

1. Keep the existing ChallengePlayer tests unchanged as their own regression
   suite.
2. Copy the relevant strategy test cases to a rule-based test suite and replace
   only their imports and fixtures with RuleBasedPlayer and the rule-based
   JassStrategy.
3. Add focused tests for every rule-based trump-selection and opening rule.
4. Add role, position, allowed-card, and state-transition tests.
5. Replace the random fallback with an explicit strategy failure path that is
   observable in tests.

Acceptance criteria:

- The ChallengePlayer suite continues to exercise ChallengePlayer.
- The copied rule-based suite constructs and exercises the rule-based player or
  its rule-based strategy.
- A strategy failure cannot silently become a random move.
- All legal-card branches return a card in the allowed set.

## Phase 3: Resolve confirmed defects

Status: complete for the confirmed test targets. The colored-trump undercut, colored-trump no-trump
first-player fallback, BottomUp passing-card output, and uncolored base
fallbacks have concrete tests and implementations. Uncolored passing-card
candidate logic is shared across TopDown and BottomUp without changing their
mode-specific card direction.

1. Implement the missing uncolored suit-strength scoring.
2. Implement passing-card signaling for uncolored modes.
3. Implement colored-trump undercut behavior or remove the call path if the
   tactic is intentionally unsupported.
4. Replace the incorrect first-player discard branches with a state-aware
   opening policy.
5. Remove debug output from strategy decisions.
6. Add tests for each defect before changing the behavior.

Acceptance criteria:

- No `NotImplementedError` remains in active rule-based decision paths.
- No active branch deliberately returns a discard when the source rule requires
  a lead or a controlled trump response.
- The focused test suite passes with testmon.

## Phase 4: Validate and resolve catalog conflicts

Status: complete for the agreed conflict scope. Conflict 001 is resolved by retaining the current
Jack-plus-one-trump behavior after paired benchmark comparison. The
three-bock exception remains a follow-up scenario. Conflict 002 retains the
second-highest lead at three trumps and the Ace lead at four trumps.
Conflict 003 remains a protected trump-selection baseline. Conflict 004 stays
partially characterized across four concrete states. Broader Nell-location and
remaining-trump variants remain unresolved.

1. Add deterministic scenarios for the four catalog conflicts.
2. Compare candidate variants with paired deals against ChallengePlayer and
   GreedyPlayer.
3. Retain, reject, or refine each candidate rule based on measured results.
4. Record any rule that remains a convention rather than a measured winner.

Acceptance criteria:

- Each conflict has a documented decision and supporting evidence.
- No rule is accepted solely because it appears in a source document.
- The selected variants do not regress against either baseline.

## Phase 5: Optimize strategy

Status: complete for the requested targets. The current behavior passes
focused lone-Ace and bottom-up-Six discard protection scenarios. The endgame
scenario also passes, preserving Ace and discarding Banner when the partner
leads the last trick. No strategy change was justified.

1. Preserve the existing trump-selection heuristic as a protected baseline.
2. Validate the heuristic with focused rule-based tests rather than changing its
   scoring unless benchmark evidence identifies a defect.
3. Consolidate duplicated top-down and bottom-up logic where it improves clarity.
4. Improve partner inference and discard prioritization.
5. Add point-preservation and endgame policies.
6. Re-run paired-match benchmarks and compare against the stored baseline.

Acceptance criteria:

- No regression in win rate or average point differential against either
  baseline.
- Improvement against at least one baseline with a predeclared confidence
  rule.
- The existing trump-selection decisions remain unchanged unless a test or
  benchmark establishes a specific defect.
- Zero illegal moves.
- Repeated runs remain deterministic.

## Phase 6: Assess Weis separately

Status: deferred. Weis implementation is outside the current scope until the
engine lifecycle and player declaration interface are designed.

1. Document the engine's Weis declaration, scoring, and lifecycle interface.
2. Decide whether the existing `wies_rules.py` can be repaired or should be
   replaced.
3. Add Weis-specific deterministic scenarios.
4. Run a separate Weis-enabled benchmark after the normal card-play benchmark
   is stable.

Acceptance criteria:

- Weis declarations are legal and score consistently with the engine.
- The rule-based player can observe and use declarations without corrupting
  card inference.
- Weis-enabled results are reported separately from the main benchmark.

## Priority order

1. Reproducible benchmark and baseline.
2. Rule-based test ownership and deterministic failure handling.
3. Confirmed missing implementations and incorrect branches.
4. Catalog conflict resolution.
5. Strategy optimization.
6. Weis lifecycle and separate optimization.
