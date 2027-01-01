# Rule-Based Player Gap Matrix

This matrix compares the catalogued strategy rules with the current
rule-based implementation. Status meanings:

- `Implemented`: a concrete code path exists and has focused rule-based tests.
- `Partial`: a code path exists, but its behavior is incomplete or not
  sufficiently verified.
- `Missing`: no implementation exists for the rule.
- `Unverified`: code exists but the tests exercise another player or do not
  cover the rule.
- `Not applicable`: the rule belongs to a mode that does not use the code
  path.

## High-priority findings

| ID | Finding | Evidence | Severity |
|---|---|---|---|
| `F-001` | The rule-based strategy test is attached to ChallengePlayer | [test_jass_strategy.py](../../tests/player/rulebased_player/strategy/test_jass_strategy.py) imports `ChallengePlayer` and its strategy instead of `RuleBasedPlayer` and the rule-based `JassStrategy` | Critical |
| `F-002` | The player used to silently substitute a random legal card when strategy returned `None` | [rulebased_player.py](../../pyschieber/player/rulebased_player/rulebased_player.py) now uses the first allowed card as a deterministic fallback | Resolved |
| `F-003` | The benchmark uses timestamp-derived seeds and global RNG state | [tournament.py](../../pyschieber/tournament.py) and [game.py](../../pyschieber/game.py) do not provide a fixed, fully controlled benchmark schedule | Critical |
| `F-004` | The benchmark reports only win counts and asserts a team win | [statistical_helper.py](../../benchmark/helpers/statistical_helper.py) does not report point differential or confidence | High |
| `F-005` | Unterzug is not implemented in colored trump mode | [trumpf_color_mode.py](../../pyschieber/player/rulebased_player/strategy/mode/trumpf_color_mode.py) now implements partner-suit undercut conditions | Resolved |
| `F-006` | Passing-card signaling was not implemented in uncolored trump mode | [uncolored_trumpf.py](../../pyschieber/player/rulebased_player/strategy/mode/uncolored_trumpf.py) now has a conservative fallback; concrete modes retain their implementations | Resolved |
| `F-007` | Initial suit-strength scoring was not implemented in uncolored trump mode | [uncolored_trumpf.py](../../pyschieber/player/rulebased_player/strategy/mode/uncolored_trumpf.py) now provides a generic scoring fallback | Resolved |
| `F-008` | Several first-player branches returned a discard when no trump remains but opponents may still hold trump | [trumpf_color_mode.py](../../pyschieber/player/rulebased_player/strategy/mode/trumpf_color_mode.py) now uses partner passing cards or a value card | Resolved |
| `F-009` | The code had a debug print in bottom-up passing-card selection | [bottom_up_mode.py](../../pyschieber/player/rulebased_player/strategy/mode/bottom_up_mode.py) no longer prints passing-card details | Resolved |
| `F-010` | Weis is not integrated into the player lifecycle | [wies_rules.py](../../pyschieber/rules/wies_rules.py) is unfinished and the rule-based player does not call it | High |
| `F-011` | The current tests do not cover the rule-based player as a complete game participant | [test_rulebased_player.py](../../tests/player/rulebased_player/test_rulebased_player.py) is a statistical test with a mutable assertion and no deterministic scenario coverage | High |
| `F-012` | The card counter uses a probabilistic model that assumes a uniform unknown-card distribution | [card_counter.py](../../pyschieber/player/rulebased_player/strategy/card_counter.py) does not account for known player hand sizes or dependencies between cards | Medium |

## Rule coverage

| Rule group | Current code surface | Status | Main gap |
|---|---|---|---|
| `TRUMP-001` to `TRUMP-009` | `JassStrategy.chose_trumpf`, `TopDownMode.calculate_mode_score`, `BottomUpMode.calculate_mode_score`, `TrumpfColorMode.calculate_mode_score` | Unverified | The test targets ChallengePlayer. Scores have no source-backed specification or calibrated baseline. |
| `OPEN-001` to `OPEN-003` | `TrumpfColorMode.get_card_to_play_first_player_trumpfrole_first_round` | Partial | Core leads exist, but the behavior is not tested through RuleBasedPlayer. |
| `OPEN-004` to `OPEN-006` | `TrumpfColorMode.get_card_to_play_third_player_partnerrole` | Partial | Some partner-trump behavior exists, but the tests do not cover the source scenarios. |
| `OPEN-007` to `OPEN-011` | `TrumpfColorMode.get_card_to_play_first_player_partnerrole_first_round` and opening helpers | Partial | The rules are represented, but the three-trump and Jack variants need explicit scenario tests. |
| `OPEN-012` to `OPEN-016` | `start_play_with_two_trumpf_geschoben`, `start_play_with_three_trumpf_cards` | Partial | The conflict between Ace, second-highest, and Jack choices is encoded without a benchmark-backed decision. |
| `UNCOLORED-001` to `UNCOLORED-008` | `TopDownMode`, `BottomUpMode`, `UncoloredTrumpf` | Partial | Opening and suit signaling exist, but `rate_initial_suit_strength` is not implemented and the suite does not cover the source scenarios. |
| `SUPPORT-001` to `SUPPORT-004` | `get_passing_card`, role-specific first and third-player methods | Partial | Passing behavior is heuristic and not fully source-backed. |
| `DISCARD-001` to `DISCARD-007` | `get_tossable_card`, `get_suit_to_toss`, `get_weak_suit`, flag updates | Partial | Discard selection is based on bock distance and unknown-card count, not a complete first/second-worst-suit policy. |
| `TRICK-001` | `get_stich_card`, `cards_beating_current_stich`, `want_stich` | Partial | Trick-taking logic exists but lacks scenario-level regression tests. |
| `TRICK-002` to `TRICK-003` | `UncoloredTrumpf.unterzug` | Partial | Underzug is implemented only in uncolored modes and its conditions are not tested. |
| `TRICK-004` | `TrumpfColorMode.ueberzug` | Partial | Overzug is implemented but explicitly marked as untested. |
| `TRICK-005` to `TRICK-006` | `get_card_to_play_third_player_partnerrole` and trump selection helpers | Partial | Jack and Nell handling exists, but the uncertain-Nell branch is unresolved. |
| `TRICK-007` | `unterzug`, `ueberzug`, `want_stich` | Partial | Advanced undercut and overcut decisions are not represented as a unified, tested policy. |
| `TRICK-008` to `TRICK-010` | `toss_and_schmieren`, `get_tossable_card`, point-card selection | Partial | Point-card preservation is implemented opportunistically, not as an explicit endgame policy. |
| `WEIS-001` to `WEIS-002` | `pyschieber/rules/wies_rules.py` | Missing | The rules module is unfinished and there is no player integration or lifecycle handling. |

## Structural issues

| Area | Issue | Impact |
|---|---|---|
| Test ownership | Rule-based tests import ChallengePlayer types | False confidence in rule-based behavior |
| Determinism | Rule-based and TreePlayer card decisions no longer use random fallbacks | Repeated benchmark pairs can remain comparable |
| Error handling | JassStrategy returns `None` for no confident rule; RuleBasedPlayer uses the first allowed card, while TreePlayer handles `None` before thresholding | The rule-based bot remains independent; MCTS remains an explicit handoff |
| State tracking | `CardCounter` uses global lists and mutable flags without a reset boundary beyond player card clearing | Cross-round state can leak if a tournament or game lifecycle changes |
| Probability model | The model assumes each unknown card is independently available to a player | Overconfident decisions in correlated card distributions |
| Inference flags | `get_suits_by_strength` uses a primitive weak-suit heuristic and ignores opponent flags | Partner support and discard decisions can be misleading |
| Debug output | Bottom-up passing-card selection prints to stdout | Pollutes application and benchmark output |
| Mode duplication | Top-down and bottom-up duplicate substantial discard and passing logic | Changes can diverge and tests can miss one mode |
| Interface typing | Several public methods return `None` or use broad, incomplete annotations | Callers cannot rely on a complete decision contract |
| Weis | The engine and player do not expose a consistent declaration interface | Weis cannot be validated or optimized |

## Missing or weak test cases

| Test area | Required case |
|---|---|
| Trump selection | Jack and Nell in four, Jack without Nell in four, Nell and Ace in five, weak three-trump Jack, pushed hand |
| Partner opening | No trump, Jack alone, one other trump, Jack plus one trump, Ace in three, Ace in four |
| Uncolored opening | First Ace or Six response, low-card lead in a strong suit, Ace-alone avoidance |
| Discards | First unwanted suit, second unwanted suit, Ace protection, Six protection in bottom-up |
| Advanced tactics | Unterzug conditions, overzug conditions, uncertain Nell with Jack, partner-led bock |
| Endgame | Save a point card for the partner, give the partner the highest point card in the penultimate trick |
| Role assignment | Every seat, pushed and not pushed, first trick and later tricks |
| Illegal moves | Every strategy branch must return only a card in the allowed set |
| Determinism | The same seed and same player configuration must produce the same decisions |
| Full game | RuleBasedPlayer versus ChallengePlayer and GreedyPlayer in paired deals |
