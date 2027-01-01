# PySchieber

PySchieber provides a playable Schieber game and several automated players. This
context defines the vocabulary used when validating and optimizing the
rule-based player.

## Language

**Legal rule**:
A constraint enforced by the game engine that determines whether a move is
allowed.
_Avoid_: Strategy rule

**Strategy rule**:
Advisory guidance about which legal move is preferable in a game situation.
_Avoid_: Rule, heuristic

**Atomic rule**:
A single, independently testable strategy statement with explicit preconditions,
action, rationale, and source provenance.

**Strategy pattern**:
A named grouping of related atomic rules that describes a recurring tactical or
strategic approach.

**Rule catalog**:
A source-traceable inventory of legal rules, atomic strategy rules, conflicts,
and unresolved questions.

**Gap matrix**:
A mapping from catalogued rules to current player behavior, tests, and
implementation status.

**Benchmark pair**:
Two games that use the same deal and swap the teams, so differences in player
strength can be measured while controlling card distribution.

**Player strength**:
Measured playing performance, primarily by match win rate and point differential
against selected baseline players.

**Weis**:
A declared sequence or set of cards that may earn bonus points when the game
enables Weis scoring.

**Live game**:
An active game rendered as moves occur, with either all automated players or
one or more human players in the loop.

**Replay**:
Visualization of completed games loaded from saved history without active
player input.

**Player view**:
A restricted table view showing only a human player's own hand and public game
history, hiding opponents' and partner's unplayed cards.

**Omniscient view**:
An unrestricted table view showing all four players' hands simultaneously.

**Hint engine**:
An automated player configured to advise a human player without occupying a
seat or playing automatically.
