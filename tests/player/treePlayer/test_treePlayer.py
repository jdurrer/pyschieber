import pytest

import pyschieber.player.treePlayer.treePlayer as tree_player_module
from pyschieber.card import Card
from pyschieber.game import StatusDict
from pyschieber.player.random_player import RandomPlayer
from pyschieber.player.rulebased_player.helpers.state_dict_to_dataclass import Status
from pyschieber.player.treePlayer.treePlayer import TreePlayer
from pyschieber.suit import Suit
from tests.example.statistical_helper import run_statistics


class NoRuleStrategy:
    def choose_card(self, _allowed_cards: list[Card], _state: StatusDict) -> None:
        return None


def test_treeplayer_runs_search_at_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    player = TreePlayer(name="Tree")
    player.id = 0
    player.cards = [
        Card(Suit.ROSE, 6),
        Card(Suit.BELL, 6),
    ]
    player.strategy = NoRuleStrategy()  # type: ignore[assignment]
    search_card = Card(Suit.ROSE, 6)
    monkeypatch.setattr(
        player,
        "get_card_by_treesearch",
        lambda _status: search_card,
    )

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    choices = player.choose_card(state, max_remaining_handcards=4)

    assert next(choices) == search_card


def test_treeplayer_uses_first_allowed_card_above_threshold() -> None:
    player = TreePlayer(name="Tree")
    player.id = 0
    player.cards = [Card(Suit.ROSE, value) for value in range(6, 11)]
    player.strategy = NoRuleStrategy()  # type: ignore[assignment]

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    choices = player.choose_card(state, max_remaining_handcards=4)

    assert next(choices) == Card(Suit.ROSE, 6)


def test_treeplayer_uses_exact_world_count_for_search(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    player = TreePlayer(name="Tree")
    search_card = Card(Suit.ROSE, 6)
    captured: dict[str, int] = {}

    class FakeSolver:
        pass

    class FakeISMCTS:
        def __init__(
            self,
            _evaluator: object,
            _simulations: int,
            _informationset: object,
            **kwargs: int,
        ) -> None:
            captured["max_world_samples"] = kwargs["max_world_samples"]

        def get_policy(self, _state: object) -> list[tuple[Card, float]]:
            return [(search_card, 1.0)]

    monkeypatch.setattr(
        tree_player_module,
        "initialize_card_distribution",
        lambda _player: FakeSolver(),
    )
    monkeypatch.setattr(
        tree_player_module,
        "calculate_world_count",
        lambda _solver: 37,
    )
    monkeypatch.setattr(tree_player_module, "ISMCTSBot", FakeISMCTS)
    monkeypatch.setattr(
        tree_player_module, "rebuild_game", lambda _player, _status: object()
    )

    state = Status(
        stiche=[],
        trumpf="ROSE",
        geschoben=False,
        point_limit=1000.0,
        table=[],
        teams=[],
    )
    assert player.get_card_by_treesearch(state) == search_card
    assert captured["max_world_samples"] == 37


@pytest.mark.statistical
def test_treeplayer() -> None:
    players = [
        TreePlayer(name="Tree1"),
        RandomPlayer(name="Random1"),
        TreePlayer(name="Tree1"),
        RandomPlayer(name="Random2"),
    ]

    run_statistics(players=players)  # type: ignore[no-untyped-call]


def main() -> None:
    print("this file cannot be run by itself.")


if __name__ == "__main__":
    main()
