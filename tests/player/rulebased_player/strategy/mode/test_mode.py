import pytest

from pyschieber.card import Card
from pyschieber.player.challenge_player.strategy.mode.mode import Mode
from pyschieber.player.rulebased_player.helpers.state_dict_to_dataclass import (
    Status,
    Teamscore,
)
from pyschieber.player.rulebased_player.rulebased_player import RuleBasedPlayer
from pyschieber.player.rulebased_player.strategy.card_counter import CardCounter
from pyschieber.player.rulebased_player.strategy.mode.uncolored_trumpf import (
    UncoloredTrumpf,
)
from pyschieber.suit import Suit


@pytest.fixture
def mode() -> Mode:
    return Mode()


@pytest.mark.parametrize(
    "cards, suits",
    [
        (
            [
                Card(Suit.BELL, 13),
                Card(Suit.BELL, 12),
                Card(Suit.BELL, 11),
                Card(Suit.BELL, 8),
                Card(Suit.ACORN, 12),
                Card(Suit.ACORN, 11),
                Card(Suit.SHIELD, 12),
                Card(Suit.SHIELD, 7),
                Card(Suit.ROSE, 9),
            ],
            [Suit.BELL, Suit.ACORN, Suit.SHIELD, Suit.ROSE],
        ),
        (
            [
                Card(Suit.BELL, 14),
                Card(Suit.ACORN, 11),
                Card(Suit.SHIELD, 12),
                Card(Suit.SHIELD, 7),
                Card(Suit.ROSE, 9),
            ],
            [Suit.BELL, Suit.ACORN, Suit.SHIELD, Suit.ROSE],
        ),
        (
            [
                Card(Suit.BELL, 14),
                Card(Suit.BELL, 11),
                Card(Suit.BELL, 9),
                Card(Suit.SHIELD, 12),
                Card(Suit.SHIELD, 7),
                Card(Suit.ROSE, 9),
            ],
            [Suit.BELL, Suit.SHIELD, Suit.ROSE],
        ),
        (
            [
                Card(Suit.ACORN, 13),
                Card(Suit.ACORN, 12),
                Card(Suit.ACORN, 7),
                Card(Suit.SHIELD, 14),
                Card(Suit.SHIELD, 7),
            ],
            [Suit.ACORN, Suit.SHIELD],
        ),
        (
            [
                Card(Suit.BELL, 14),
                Card(Suit.BELL, 13),
                Card(Suit.BELL, 12),
                Card(Suit.BELL, 10),
                Card(Suit.BELL, 6),
            ],
            [Suit.BELL],
        ),
        ([Card(Suit.SHIELD, 7)], [Suit.SHIELD]),
        ([], []),
    ],
)
def test_available_suits(mode: Mode, cards: list[Card], suits: list[Suit]) -> None:
    available_suits = mode.available_suits(cards)
    assert set(available_suits) == set(suits)  # type: ignore[comparison-overlap]


@pytest.mark.parametrize(
    "round_color, cards, have_to_serve",
    [
        (Suit.ROSE, [Suit.BELL, Suit.ACORN, Suit.SHIELD, Suit.ROSE], True),
        (Suit.ROSE, [Suit.BELL, Suit.ACORN], False),
        (Suit.SHIELD, [Suit.BELL], False),
        (Suit.BELL, [Suit.BELL, Suit.ACORN, Suit.SHIELD, Suit.ROSE], True),
        (Suit.ACORN, [Suit.BELL, Suit.SHIELD, Suit.ROSE], False),
        (None, [Suit.BELL, Suit.ACORN, Suit.SHIELD, Suit.ROSE], False),
    ],
)
def test_have_to_serve(
    mode: Mode,
    cards: list[Suit],
    round_color: Suit | None,
    have_to_serve: bool,
) -> None:
    assert have_to_serve == mode.have_to_serve(cards, round_color)  # type: ignore[arg-type]


def test_uncolored_fallbacks_score_suits_and_have_no_empty_pass() -> None:
    player = RuleBasedPlayer(name="RuleBased")
    player.id = 0
    player.cards = [Card(Suit.BELL, 14), Card(Suit.BELL, 13)]
    uncolored = UncoloredTrumpf(CardCounter(player))

    status = Status(
        stiche=[],
        trumpf="OBE_ABE",
        geschoben=False,
        point_limit=1000,
        table=[],
        teams=[Teamscore(points=0), Teamscore(points=0)],
    )

    assert uncolored.rate_initial_suit_strength(player.cards) == 28
    assert uncolored.signal_passing_card([], {}, status) is None
