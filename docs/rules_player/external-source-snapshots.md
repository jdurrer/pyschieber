# External Rule Source Snapshots

The following excerpts preserve the relevant material from the external sources
listed in [rule-catalog.md](./rule-catalog.md). The snapshots are evidence for
the catalog, not a replacement for the original pages.

## Review status

| Snapshot | Status |
|---|---|
| Watson | Approved with corrections |
| Jassen in Zahlen series overview | Approved as is |
| Jassen in Zahlen: Ein richtiger Unterzug | Approved with corrections |
| Jassen in Zahlen: Trumpf-Ass | Approved as is |
| Jassen in Zahlen: Trumpfbauer zu zweit | Approved as is |

## Watson, 10 November 2020

Source: https://www.watson.ch/schweiz/sport/293024792-jass-tipps-welche-karte-wuerdest-du-hier-spielen

Accessed: 11 December 2026

> On the first card of a suit, respond to a bottom-up Six with the Seven and
> to a top-down Ace with the King. The partner is asking for the card and may
> hold the rest of the suit. This response does not apply to colored trump
> suits or to later cards in the suit.

> With a pushed Jack, lead a low card between Six and Nine to show that the
> Jack is held without playing it immediately.

> After a pushed top-down or bottom-up, do not lead the highest card unless the
> player holds Ace and King, or Six and Seven, in the same suit.

> A colored trump hand with Jack and Nell and one additional trump should only
> be announced if the third trump is Ace or the hand contains two other Aces.

> With Ace in three trumps after a push, lead the second-highest trump rather
> than Ace because the Ace puts the partner under pressure.

> When the trump maker has already taken six trumps and the partner has had no
> opportunity to discard, another trump lead can give the partner a discard.

> If the partner led the trump Jack, play Ace because the partner likely does
> not hold Nell and the Ace might otherwise be lost to a later trump lead.

> In bottom-up, avoid leading a pair of Seven and Six because an opponent may
> create an undercut.

> In a strong bottom-up hand, communicate the possession of a low card in a
> strong suit early, so the partner can choose the correct suit to keep.

## Jassen in Zahlen: series overview

Source: https://jassverzeichnis.ch/jassen-in-zahlen-serie-dr-juerg-von-burg

Accessed: 11 December 2026

> Jürg von Burg provides numerical analyses of concrete Jass situations,
> using simulations of up to half a million games.

The original category URL from `docs/rules_player/links.txt` is no longer
available. The current series page links to the undercut and shuffling articles.

## Jassen in Zahlen: Ein richtiger Unterzug

Source: https://jassverzeichnis.ch/jassen-in-zahlen-richtiger-unterzug

Accessed: 11 December 2026

> The trump maker is the captain. If a player pushes, the player who receives
> the push and chooses trumpf is the captain. The captain's partner should
> usually play the highest card when following the captain's suit.

> A deliberate undercut is appropriate when the partner has already played
> several bocks and is likely to be finished, the partner has discarded once,
> the player has only bocks or pseudo-bocks left, and the player holds the
> highest and third-highest cards of the target suit.

> A simulation of 100,000 games found a clear advantage for the team that
> implemented the undercut, with roughly 200 additional wins and more Obe
> matches.

The article demonstrates the tactic with one concrete sequence, but it does
not define a complete general procedure for deciding when and how to execute
an undercut. The implementation therefore requires a separate, testable
state model rather than a direct translation of this snapshot.

## Jassen in Zahlen: Soll ich das Trumpf-Ass beim Schieber ausspielen?

Source: https://jassverzeichnis.ch/jassen-trumpf-ass-ausspielen

Accessed: 11 December 2026

> With trump Ace in four trumps, play Ace.

> With trump Ace in three trumps, play the second-highest trump.

> The measured difference at three trumps is small, while the advantage of
> leading Ace at four trumps is clearer.

> Leading Ace at three trumps can force the partner to spend Jack, even when
> Nell is not available.

## Jassen in Zahlen: Soll bei einem geschobenen der Trumpfbauer zu Zweit ausgespielt werden?

Source: https://jassverzeichnis.ch/ausspielen-trumpf-bauer-zu-zweit

Accessed: 11 December 2026

> In all tested Schieber variants, withholding a Jack held with one other trump
> is generally advantageous.

> In a threefold Schieber, playing the Jack is preferable only with exactly
> three or more bocks, although the gain is small.

> In tournament Schieber, the author retained the traditional Jack lead because
> the measured point gain was small and tournament players commonly use that
> convention.
