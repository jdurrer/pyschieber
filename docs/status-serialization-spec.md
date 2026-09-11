# Status Serialization Optimization

## Problem Statement

During IS-MCTS simulations, the game repeatedly constructs a complete `StatusDict` after nearly every card action. Each construction serializes every completed trick, every played card, and every card representation, even though completed tricks do not change after they are recorded. `GameState.clone()` is no longer the dominant cost; repeated status serialization is now the primary application bottleneck.

This repeated work increases simulation time while preserving no additional information for the players. The optimization must retain the existing `StatusDict` contract because current player strategies consume that representation.

## Solution

Cache the serialized representation of completed tricks and reuse it while the trick history is unchanged. When a new completed trick is added, serialize only the new trick and extend the cached history. Continue constructing the current table representation and changing scalar/team fields for each status snapshot.

Build one status snapshot per `Game.move_made()` call and pass that same snapshot to all four players. Player callbacks treat the snapshot as read-only. This preserves the complete status visible to every player while removing duplicate serialization work.

## User Stories

1. As an IS-MCTS simulation, I want status construction to avoid re-serializing unchanged completed tricks, so that each simulation spends more time evaluating moves.
2. As an IS-MCTS simulation, I want a newly completed trick to appear in subsequent status values, so that search decisions use the complete game history.
3. As a player strategy, I want the existing `StatusDict` shape and values to remain available, so that strategy behavior does not need to change.
4. As a player strategy, I want the complete trick history on every status snapshot, so that decisions based on prior tricks remain valid.
5. As a player callback, I want to receive the status corresponding to the move being reported, so that observations remain consistent with the current game state.
6. As the game engine, I want all players notified for a move with one equivalent status snapshot, so that notifications do not repeat identical serialization work.
7. As a maintainer, I want cached history to be invalidated or extended when completed tricks change, so that optimization cannot return stale game history.
8. As a maintainer, I want the optimization verified by behavior-focused tests, so that future refactors can change the cache implementation without changing game behavior.
9. As a performance investigator, I want a temporary benchmark for status construction and move notification, so that the optimization can be compared against the current implementation without introducing timing-sensitive CI tests.
10. As a project maintainer, I want unrelated IS-MCTS tree-pruning and player-strategy redesign work kept separate, so that this change remains focused on status serialization.

## Implementation Decisions

- Preserve the existing `StatusDict` interface and its complete trick history.
- Keep the cache at the game status serialization ownership point.
- Cache serialized completed tricks as a sequence aligned with `self.stiche`.
- Reuse cached serialized tricks when the completed-trick count is unchanged.
- When the completed-trick count increases, serialize only the newly added completed tricks and extend the cache.
- Treat completed `Stich` records and their cards as immutable after insertion for cache purposes.
- Construct the current table serialization for each status snapshot because table contents change during a trick.
- Construct current scalar and team-score values for each status snapshot because they may change during play.
- Build one status snapshot before notifying players in `move_made()` and pass that same object to every callback.
- Treat the shared status snapshot as read-only by player callbacks. No player callback should mutate the dictionary or nested collections.
- Do not alter the public player callback signatures.
- Do not change the optimized `GameState.clone()` contract or immutable `Card` implementation as part of this work.

## Testing Decisions

- Test through the existing `Game.get_status()` and `Game.move_made()` public seams.
- Verify that a status snapshot preserves a complete history containing all played cards in completed tricks.
- Verify that all four move callbacks receive equivalent status data and the same snapshot object for one move notification.
- Retain existing game and IS-MCTS game-state tests as regression coverage.
- Use known literal game-state data in assertions rather than recomputing expected values through the implementation under test.
- Use a temporary local benchmark to compare repeated status construction and move notification before and after the implementation.
- Do not add a performance threshold to the automated test suite because machine-dependent timing is unstable.
- Do not run the full tree-player suite during iteration because it is prohibitively slow; validate the focused game and IS-MCTS game-state slices instead.

## Out of Scope

- Replacing `StatusDict` with a new native-object status interface.
- Changing player strategy algorithms or their domain behavior.
- Implementing smarter players that truncate the IS-MCTS tree.
- Further optimization of `information_state_string()`.
- Further optimization of legal-action generation or rule evaluation.
- Extending strategy cloning beyond the current lightweight IS-MCTS players.
- Changing the external issue-tracker or repository workflow.

## Further Notes

The current cProfile evidence shows repeated status serialization dominating the search workload, while the explicit `GameState.clone()` implementation is a small fraction of total runtime. The implementation should be measured with equivalent workloads before and after the change, because cProfile totals are not comparable when simulation counts or search paths differ.
