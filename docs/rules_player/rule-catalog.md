# Rule-Based Player Rule Catalog

This catalog normalizes the strategy material in the local rule documents and
the linked external sources. It is a hypothesis catalog, not a specification.
The game engine remains authoritative for legal moves.

## Source inventory

| Source ID | Source | Access or edition | Status |
|---|---|---|---|
| `LOCAL-10-GEBOTE` | [Die-10-heiligen-Jass-Gebote.pdf](./Die-10-heiligen-Jass-Gebote.pdf) | 14 February 2017 | Local PDF |
| `LOCAL-TOURNEY` | [Technik-Taktik-Strategie-Jassturnier-Röntgenareal.docx](./Technik-Taktik-Strategie-Jassturnier-Röntgenareal.docx) | Undated | Local DOCX |
| `LOCAL-TIPPS-1909` | [Tipps Schieber1909.pdf](./Tipps%20Schieber1909.pdf) | October 2019 | Local PDF |
| `EXT-WATSON` | [Watson: Jass-Tipps](https://www.watson.ch/schweiz/sport/293024792-jass-tipps-welche-karte-wuerdest-du-hier-spielen) | 10 November 2020, accessed 11 December 2026 | Available |
| `EXT-JV-SERIES` | [Jassen in Zahlen: series overview](https://jassverzeichnis.ch/jassen-in-zahlen-serie-dr-juerg-von-burg) | Accessed 11 December 2026 | Available |
| `EXT-JV-UNDERZUG` | [Jassen in Zahlen: Ein richtiger Unterzug](https://jassverzeichnis.ch/jassen-in-zahlen-richtiger-unterzug) | Accessed 11 December 2026 | Available |
| `EXT-JV-ASS` | [Jassen in Zahlen: Trumpf-Ass](https://jassverzeichnis.ch/jassen-trumpf-ass-ausspielen) | Accessed 11 December 2026 | Available |
| `EXT-JV-JACK` | [Jassen in Zahlen: Trumpfbauer zu zweit](https://jassverzeichnis.ch/ausspielen-trumpf-bauer-zu-zweit) | Accessed 11 December 2026 | Available |

## Local source review status

| Source | Status |
|---|---|
| `LOCAL-TOURNEY` | Approved with corrections |
| `LOCAL-TIPPS-1909` | Approved as is |

The original `https://jassverzeichnis.ch/thema/jassen-in-zahlen/` URL returns
404. The current site identifies the migrated series at `EXT-JV-SERIES`.
Relevant excerpts are preserved in
[external-source-snapshots.md](./external-source-snapshots.md).

## Rule fields

Each rule has:

- `ID`: stable catalog identifier.
- `Phase`: trump selection, opening, response, discard, trick taking, or
  endgame.
- `Role`: trump maker, partner of the trump maker, opponent, or any player.
- `Preconditions`: the situation in which the rule applies.
- `Action`: the preferred decision.
- `Rationale`: the stated reason.
- `Sources`: source and section.
- `Confidence`: `high`, `medium`, or `low` based on source agreement and
  specificity.
- `Status`: `candidate`, `conflict`, or `unresolved`.

## Trump selection

| ID | Phase | Role | Preconditions | Action | Rationale | Sources | Confidence | Status |
|---|---|---|---|---|---|---|---|---|
| `TRUMP-001` | Selection | First player | Jack and Nell are held in four trumps | Select trump, lead Nell first | Preserve Jack as a key card and reveal trump strength | `LOCAL-10-GEBOTE` Gebot 2; `LOCAL-TIPPS-1909` 03 | High | Candidate |
| `TRUMP-002` | Selection | First player | Jack is held in four trumps without Nell | Select trump and lead Jack first | Establish control and test whether opponents hold Nell | `LOCAL-TIPPS-1909` 03 | Medium | Candidate |
| `TRUMP-003` | Selection | First player | Nell and Ace are held in five trumps | Select trump and lead Nell first | Seek Jack from partner or force an opponent to use Jack | `LOCAL-TOURNEY` Trumpf machen; `LOCAL-TIPPS-1909` 03 | High | Candidate |
| `TRUMP-004` | Selection | First player | Jack is held in three trumps and non-trump cards contain enough bocks | Select trump | A three-trump Jack can be playable when the remaining hand has enough strong cards | `LOCAL-TOURNEY` Trumpf machen | Medium | Candidate |
| `TRUMP-005` | Selection | First player | Jack is held in three trumps but the rest of the hand lacks strong cards | Push | Avoid committing to a weak trump hand | `LOCAL-TOURNEY` Trumpf machen | Medium | Candidate |
| `TRUMP-006` | Selection | First player | A colored trump hand is not sufficiently strong | Push rather than announce a weak hand | Avoid an avoidable low-score round | `LOCAL-TIPPS-1909` 01; `EXT-WATSON` Das Trumpfen | Medium | Candidate |
| `TRUMP-007` | Selection | First player | A colored trump has Jack and Nell plus one other trump, but no additional Ace or two Aces | Push | The hand is stronger in appearance than in expected trick value | `EXT-WATSON` Das Trumpfen | Medium | Candidate |
| `TRUMP-008` | Selection | First player | A bottom-up trump is contemplated | Announce bottom-up only with about five or six secure tricks | Avoid a weak bottom-up declaration | `LOCAL-TIPPS-1909` 06; `EXT-WATSON` Das Trumpfen | Medium | Candidate |
| `TRUMP-009` | Selection | Any player | The partner has pushed and the current player chooses a trump | Treat the current player as the captain | The partner should support, not override, the trump maker | `LOCAL-10-GEBOTE` Gebot 3; `LOCAL-TIPPS-1909` 02 | High | Candidate |

## Opening and trump play

| ID | Phase | Role | Preconditions | Action | Rationale | Sources | Confidence | Status |
|---|---|---|---|---|---|---|---|---|
| `OPEN-001` | Opening | Trump maker | Jack and Nell are held in four trumps | Lead Nell, then observe trump fall | Preserve Jack and obtain information | `LOCAL-10-GEBOTE` Gebot 2; `LOCAL-TIPPS-1909` 03 | High | Candidate |
| `OPEN-002` | Opening | Trump maker | Jack is held in four trumps without Nell | Lead Jack, then use a high trump if Nell does not appear | Retain control and probe for Nell | `LOCAL-TIPPS-1909` 03 | Medium | Candidate |
| `OPEN-003` | Opening | Trump maker | Nell and Ace are held in five trumps | Lead Nell | Seek partner Jack or force the opponent Jack | `LOCAL-TOURNEY` Trumpf machen; `LOCAL-TIPPS-1909` 03 | High | Candidate |
| `OPEN-004` | Opening | Partner | Partner led the trump Jack and the partner likely has Nell | Respond with a trump that preserves the partner's control | Let the trump maker infer remaining trumps | `LOCAL-TIPPS-1909` 04 | Medium | Candidate |
| `OPEN-005` | Opening | Partner | Partner led the trump Jack and the player holds Nell in two trumps | Do not play Nell immediately | Avoid sacrificing the only way to keep control | `LOCAL-TIPPS-1909` 04 | Medium | Candidate |
| `OPEN-006` | Opening | Partner | Player holds Ace in three trumps | Play trumps from low to high | Signal Ace after the second trick | `LOCAL-TIPPS-1909` 04 | Medium | Candidate |
| `OPEN-007` | Opening | Partner after push | Player holds no trump | Lead a Under, Queen, or King | Show that Jack is absent | `LOCAL-TIPPS-1909` 05 | Medium | Candidate |
| `OPEN-008` | Opening | Partner after push | Player holds exactly one trump other than Jack | Lead that trump regardless of rank | Show the trump count and avoid hiding a useful signal | `LOCAL-TIPPS-1909` 05 | Medium | Candidate |
| `OPEN-009` | Opening | Partner after push | Player holds Jack alone | Lead a low card from the strongest non-trump suit | Signal Jack without sacrificing trump control | `LOCAL-TIPPS-1909` 05; `EXT-WATSON` Der geschobene Bauer | High | Candidate |
| `OPEN-010` | Opening | Partner after push | Player holds Jack and one other trump | Lead the other trump rather than Jack | Preserve the option to retain trump control | `LOCAL-TIPPS-1909` 05; `EXT-WATSON` Der geschobene Bauer | Medium | Conflict |
| `OPEN-011` | Opening | Partner after push | Player holds Jack in three or four trumps | Lead Jack and observe partner and opponent responses | Signal trump strength and determine whether another trump lead is needed | `LOCAL-TIPPS-1909` 05 | Medium | Candidate |
| `OPEN-012` | Opening | Partner after push | Player holds Ace in three trumps | Lead the second-highest trump instead of Ace | Avoid forcing partner to spend Jack or give up control | `LOCAL-10-GEBOTE` Gebot 6; `EXT-WATSON` Die geschobenen Trümpfe | High | Candidate |
| `OPEN-013` | Opening | Partner after push | Player holds Ace in four trumps | Lead Ace | The opponent Nell is likely to fall and the trump hand is strong enough | `EXT-JV-ASS` | High | Candidate |
| `OPEN-014` | Opening | Partner after push | Player holds Ace in three trumps and the partner is the trump maker | Lead the second-highest trump | Preserve trump control and avoid a forced partner Jack | `EXT-JV-ASS` | High | Candidate |
| `OPEN-015` | Opening | Partner after push | Player holds Jack and one other trump and has at least three bocks | Lead Jack | A strong surrounding hand can justify the otherwise less favorable Jack lead | `EXT-JV-JACK` | Medium | Conflict |
| `OPEN-016` | Opening | Partner after push | Player holds Jack and one other trump and has fewer than three bocks | Lead the other trump | The simulation result favors preserving the trump control | `EXT-JV-JACK` | Medium | Conflict |

## Top-down and bottom-up openings

| ID | Phase | Role | Preconditions | Action | Rationale | Sources | Confidence | Status |
|---|---|---|---|---|---|---|---|---|
| `UNCOLORED-001` | Opening | Trump maker | Top-down or bottom-up is selected | Lead the strongest suit to show the partner where the player is strong | Establish a strong suit and communicate the intended line | `LOCAL-10-GEBOTE` Gebot 4; `LOCAL-TIPPS-1909` 06 | High | Candidate |
| `UNCOLORED-002` | Opening | Partner | Partner leads the first card of a non-trump suit: Ace in top-down or Six in bottom-up | Play King in top-down or Seven in bottom-up | Open the partner's long suit and preserve the bock | `LOCAL-10-GEBOTE` Gebot 4; `LOCAL-TIPPS-1909` 07; `EXT-WATSON` Der mögliche Bock | High | Candidate |
| `UNCOLORED-003` | Opening | Partner | Partner leads a first Ace or Six and the player cannot use the King or Seven constructively | Do not blindly follow the fixed response | The first response must preserve the partner's plan | `LOCAL-10-GEBOTE` Gebot 4 | Medium | Candidate |
| `UNCOLORED-004` | Opening | Partner after push | Top-down or bottom-up is selected | Lead a low card from the strongest suit | Build a bock without revealing the highest card too early | `LOCAL-TIPPS-1909` 08; `EXT-WATSON` Der geschobene Dreifache | High | Candidate |
| `UNCOLORED-005` | Opening | Partner after push | Top-down or bottom-up is selected and the player holds Ace plus King in the same suit | Lead the Ace | The adjacent high cards make the suit sufficiently safe | `LOCAL-TIPPS-1909` 08; `EXT-WATSON` Der geschobene Dreifache | High | Candidate |
| `UNCOLORED-006` | Opening | Partner after push | Top-down or bottom-up is selected and the player holds Ace alone | Do not lead the Ace as the first card | Avoid giving opponents an easy undercut | `LOCAL-TIPPS-1909` 08; `EXT-WATSON` Der geschobene Dreifache | High | Candidate |
| `UNCOLORED-007` | Opening | Trump maker | Top-down is selected and the player has a sequence of strong cards | Lead the first card of the strongest suit, then the next strong suit, then a suit that cannot be continued | Signal which suits can be continued and which can be discarded | `LOCAL-TIPPS-1909` 06; `EXT-WATSON` Die Wand | Medium | Candidate |
| `UNCOLORED-008` | Opening | Trump maker | Bottom-up is selected and the player has a strong low sequence | Lead the low sequence in a way that preserves the eventual bock | Use the low cards to extract opposing cards and keep the top card for later | `LOCAL-TIPPS-1909` 06; `EXT-WATSON` Die Wand | Medium | Candidate |

## Partner support and discards

| ID | Phase | Role | Preconditions | Action | Rationale | Sources | Confidence | Status |
|---|---|---|---|---|---|---|---|---|
| `SUPPORT-001` | Response | Partner | The partner has selected a trump | Provide the partner with bocks and return the suit the partner led | Help the captain finish strong suits and retain control | `LOCAL-10-GEBOTE` Gebot 3; `LOCAL-TIPPS-1909` 02 | High | Candidate |
| `SUPPORT-002` | Response | Partner | The partner's line is visibly weak because opponents hold many trumps | Protect suits and develop bocks instead of blindly following the opening plan | Preserve a chance to recover control | `LOCAL-TIPPS-1909` 02 | Medium | Candidate |
| `SUPPORT-003` | Response | Partner | The partner leads a low card in a suit | Play the highest card of that suit | Free the suit for the partner and prevent an undercut | `LOCAL-TIPPS-1909` 09 | High | Candidate |
| `SUPPORT-004` | Response | Partner | The partner leads a suit and the player knows the partner wants to retain control | Play a card that lets the partner take the trick by a later undercut | Preserve the partner's planned line | `LOCAL-TIPPS-1909` 09 | Medium | Candidate |
| `DISCARD-001` | Discard | Any player | A suit is discarded for the first time | Discard the least desirable suit | Communicate which suit the player does not want | `LOCAL-10-GEBOTE` Gebot 8; `LOCAL-TIPPS-1909` 09 | High | Candidate |
| `DISCARD-002` | Discard | Any player | A second suit must be discarded | Discard the second-worst suit | Preserve the strongest suits for later tricks | `LOCAL-TIPPS-1909` 09 | Medium | Candidate |
| `DISCARD-003` | Discard | Any player | A player holds an Ace in a suit | Do not discard from that suit unless it is strategically justified | Preserve the strongest card and its ability to control the suit | `LOCAL-TIPPS-1909` 09 | High | Candidate |
| `DISCARD-004` | Discard | Any player | A player holds a King in two cards and an Ace in another suit | Do not discard the King pair merely to retain the Ace | The Ace cannot be used as effectively if the King pair is lost | `LOCAL-TIPPS-1909` 09 | Medium | Candidate |
| `DISCARD-005` | Discard | Any player | Bottom-up is active and a player holds a Six in a suit | Do not discard from that suit | Preserve the equivalent of the Ace in bottom-up | `LOCAL-TIPPS-1909` 09 | High | Candidate |
| `DISCARD-006` | Discard | Any player | The player is strong in a suit and can give the partner an Ace or Six | Discard that high card as a signal | Tell the partner to lead the suit back | `LOCAL-TIPPS-1909` 09 | Medium | Candidate |
| `DISCARD-007` | Discard | Opponent | The trump maker's partner shows a discard | Infer that the partner does not want that suit and avoid leading it | The discard is a partner signal | `LOCAL-TIPPS-1909` 10 | Medium | Candidate |

## Trick taking and advanced tactics

| ID | Phase | Role | Preconditions | Action | Rationale | Sources | Confidence | Status |
|---|---|---|---|---|---|---|---|---|
| `TRICK-001` | Trick taking | Any player | The player has the highest remaining card in a suit | Use it to take control when the current plan requires control | Secure a bock or set up later tricks | `LOCAL-TOURNEY` Bock, Unterzug, Überzug | High | Candidate |
| `TRICK-002` | Trick taking | Partner of trump maker | The partner has a long suit with Ace and Queen and the opponent may hold King | Lead a low card before the Ace to create an undercut | Force the opponent King to fall and preserve the long suit as bocks | `LOCAL-TOURNEY` Unterzug; `EXT-JV-UNDERZUG` | Medium | Unresolved |
| `TRICK-003` | Trick taking | Partner of trump maker | The player holds Ace and King in three or four cards | Lead Ace and King rather than use an undercut | The adjacent high cards already control the suit | `LOCAL-TOURNEY` Unterzug | High | Candidate |
| `TRICK-004` | Trick taking | Trump maker | The partner has discarded a suit and the player holds Ace and Queen in three or four cards | Use trump to extend the suit instead of taking immediately with Ace | Force the missing King to fall so the Queen becomes a bock | `LOCAL-TOURNEY` Überzug | Medium | Candidate |
| `TRICK-005` | Trick taking | Trump maker | The opponent led a trump Ace and the player holds Jack without Nell | Use Jack to take the trick rather than risk losing it | Protect the trump Ace from being lost | `LOCAL-TOURNEY` Schinden | Medium | Candidate |
| `TRICK-006` | Trick taking | Trump maker | The opponent led a trump Ace and the player holds Jack without Nell, while the location of Nell is uncertain | Consider not trumping to induce the opponent Nell to fall | Preserve the trump lead and potentially win later tricks | `LOCAL-TOURNEY` Schinden | Medium | Unresolved |
| `TRICK-007` | Trick taking | Partner | The partner leads a strong suit and the player can create a favorable undercut | Consider an undercut when it improves the partner's remaining control | Convert a temporary loss into a stronger later line | `LOCAL-TOURNEY` Unterzug | Medium | Candidate |
| `TRICK-008` | Trick taking | Partner | The player is in the final position and all opponents have no cards in the led suit | Use a high-point card when the partner is likely to retain control | Convert remaining cards into points | `LOCAL-TIPPS-1909` 11 | Medium | Candidate |
| `TRICK-009` | Endgame | Any player | The partner is likely to win the last trick | Reserve a high-point card for that trick | Avoid wasting a point card when the opponent can trump it | `LOCAL-TIPPS-1909` 11 | High | Candidate |
| `TRICK-010` | Endgame | Any player | The opponent on the left still holds trump and the partner is expected to win the penultimate trick | Give the partner the highest-point card available | Prevent the opponent from trumping the point card later | `LOCAL-TIPPS-1909` 11 | Medium | Candidate |

## Weis

| ID | Phase | Role | Preconditions | Action | Rationale | Sources | Confidence | Status |
|---|---|---|---|---|---|---|---|---|
| `WEIS-001` | Declaration | Any player | Weis is enabled and the player holds a valid declaration | Declare according to the engine's Weis rules | Gain bonus points and provide opponent information | `LOCAL-TOURNEY` Memory and Weis mention | Low | Unresolved |
| `WEIS-002` | Decision | Any player | A player has declared Weis | Remember the declaration and its cards | Improve later card inference and avoid invalid assumptions | `LOCAL-TOURNEY` Memory | Low | Unresolved |

The engine currently does not expose a complete Weis lifecycle to the
rule-based player. These entries are placeholders for a later dedicated
assessment.

## Conflicts requiring adjudication

| Conflict ID | Rules | Conflict | Proposed test | Status |
|---|---|---|---|---|
| `CONFLICT-001` | `OPEN-010`, `OPEN-015`, `OPEN-016` | Sources disagree on whether to lead a Jack when the player holds Jack and one other trump after a push. The older tournament tips prefer the Jack in three or four trumps, the 2019 tips prefer the second trump, and the simulation article says the result depends on the number of bocks. | Compare all variants in paired deals with the same fixed seed schedule and report win rate, point differential, and match frequency. | Retained current behavior: 100-pair variants both won 42% against ChallengePlayer; the current behavior had -8.48 versus -9.72 point difference, and 92% versus 92% with +116.28 versus +114.92 against GreedyPlayer. |
| `CONFLICT-002` | `OPEN-012`, `OPEN-013`, `OPEN-014` | Sources differ on when to lead Ace with three or four trumps. The 2019 tips and Watson advise against Ace at three, while the simulation article finds Ace at four is preferable and reports only a small difference at three. | Test Ace, second-highest, and context-dependent variants under tournament and bonus scoring. | Retained current behavior: Ace at four stays as the current lead; 100-pair lead-Ace-at-three variant scored 41%/-9.54 against ChallengePlayer and 92%/+113.94 against GreedyPlayer, versus current 42%/-8.48 and 92%/+116.28. |
| `CONFLICT-003` | `TRUMP-001`, `TRUMP-003`, `OPEN-003` | The sources agree on leading Nell with Jack and Nell in four or five trumps, but the exact threshold for a playable hand is not expressed consistently. | Define a hand-score threshold from simulation and validate it against the existing trump score functions. | Retained: trump selection is a protected baseline and is not changed without a specific defect or paired benchmark evidence. |
| `CONFLICT-004` | `TRICK-005`, `TRICK-006` | The source describes both taking with Jack and deliberately withholding it, with the better choice depending on Nell location and remaining cards. | Build a state-aware scenario suite before deciding whether this is a deterministic rule or a probability-based heuristic. | Partially characterized: partner-led Nell/opponent-Ace with Jack plus Nell or Jack alone plays Jack; trumpf-role Jack plus Nell plays Jack; fourth-player partner-led Nell/opponent-Ace plays Nell. Broader variants remain unresolved. |

## Cross-source strategy patterns

| Pattern | Atomic rules | Intended behavior |
|---|---|---|
| `P-TRUMP-CONTROL` | `TRUMP-001` through `TRUMP-009`, `OPEN-001` through `OPEN-016` | Select a trump with enough control and communicate trump count and strength through the opening lead. |
| `P-PARTNER-CAPTTAIN` | `SUPPORT-001` through `SUPPORT-004` | Let the trump maker define the plan and help with bocks, suit return, and discard information. |
| `P-SUIT-SIGNAL` | `UNCOLORED-001` through `UNCOLORED-008`, `DISCARD-001` through `DISCARD-007` | Use opening suits and discards to expose strong and unwanted suits. |
| `P-BLOCK-AND-UNDERCUT` | `TRICK-001` through `TRICK-007` | Preserve bocks, create undercuts, and avoid losing control when a partner can benefit from a delayed win. |
| `P-POINT-PRESERVATION` | `TRICK-008` through `TRICK-010` | Reserve point-bearing cards for the trick where they can actually score. |
| `P-WEIS-LIFECYCLE` | `WEIS-001`, `WEIS-002` | Model declaration, scoring, and inference only after the engine interface is understood. |
