import pytest

from pyschieber.card import Card
from pyschieber.game import StatusDict
from pyschieber.player.random_player import RandomPlayer
from pyschieber.player.rulebased_player.helpers.state_dict_to_dataclass import (
    PlayedCardsDataclass,
    Status,
    Teamscore,
)
from pyschieber.player.rulebased_player.rulebased_player import RuleBasedPlayer
from pyschieber.suit import Suit
from tests.example.statistical_helper import run_statistics


class InvalidDecisionStrategy:
    def choose_card(self, _allowed_cards: list[Card], _state: StatusDict) -> None:
        return None


@pytest.mark.statistical
def test_rulebasedplayer() -> None:
    players = [
        RuleBasedPlayer(name="RuleBased1"),
        RandomPlayer(name="Random1"),
        RuleBasedPlayer(name="RuleBased2"),
        RandomPlayer(name="Random2"),
    ]

    run_statistics(players=players)  # type: ignore[no-untyped-call]


def test_invalid_card_decision_uses_first_allowed_card() -> None:
    player = RuleBasedPlayer(name="RuleBased")
    player.id = 0
    player.cards = [
        Card(Suit.ROSE, 6),
        Card(Suit.BELL, 6),
    ]
    player.strategy = InvalidDecisionStrategy()  # type: ignore[assignment]

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    choices = player.choose_card(state)

    assert next(choices) == Card(Suit.ROSE, 6)


@pytest.mark.parametrize(
    ("table_size", "geschoben", "expected_role"),
    [
        (0, False, "Trumpf"),
        (0, True, "Partner"),
        (2, False, "Partner"),
        (2, True, "Trumpf"),
        (1, False, "Off"),
    ],
)
def test_role_assignment_by_state(
    table_size: int,
    geschoben: bool,
    expected_role: str,
) -> None:
    player = RuleBasedPlayer(name="RuleBased")
    status = Status(
        stiche=[],
        trumpf="ROSE",
        geschoben=geschoben,
        point_limit=1000,
        table=[
            PlayedCardsDataclass(
                player_id=index,
                card="<ROSE:6>",
            )
            for index in range(table_size)
        ],
        teams=[Teamscore(points=0), Teamscore(points=0)],
    )

    player.set_player_role_by_state(status)

    assert player.role == expected_role


def main() -> None:
    print("this file cannot be run by itself.")


if __name__ == "__main__":
    main()
