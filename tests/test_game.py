import pytest

from pyschieber.card import Card
from pyschieber.deck import Deck
from pyschieber.game import Game, StatusDict, get_player_index
from pyschieber.player.random_player import RandomPlayer
from pyschieber.rules.count_rules import counting_factor
from pyschieber.stich import PlayedCard, Stich
from pyschieber.suit import Suit
from pyschieber.team import Team
from pyschieber.tournament import Tournament
from pyschieber.trumpf import Trumpf


class StatusRecordingPlayer(RandomPlayer):
    """Record status snapshots delivered through move notifications."""

    def __init__(self, name: str) -> None:
        """Initialize a player with storage for received status snapshots."""
        super().__init__(name)
        self.statuses: list[StatusDict] = []

    def move_made(self, _player_id: int, _card: Card, state: StatusDict) -> None:
        """Record the status snapshot received for a move."""
        self.statuses.append(state)


@pytest.mark.parametrize(
    "start_key, last_key",
    [
        (0, 3),
        (1, 0),
        (2, 1),
        (3, 2),
    ],
)
def test_get_player_key(start_key, last_key):
    key = 0
    count = 0
    for i in get_player_index(start_key):
        key = i
        count += 1
    assert count == 3
    assert last_key == key


def test_game() -> None:
    point_limit = 1500
    tournament: Tournament = Tournament(point_limit=point_limit)
    random_players = [RandomPlayer(name=i) for i in range(4)]
    [tournament.register_player(player) for player in random_players]
    team_1 = Team(players=[random_players[0], random_players[1]])
    team_2 = Team(players=[random_players[2], random_players[3]])
    teams = [team_1, team_2]
    game = Game(teams=teams, point_limit=point_limit)
    game.play()

    for player in random_players:
        assert len(player.cards) == 0


def test_move_made_shares_one_status_snapshot() -> None:
    """All players receive the same status object for one move notification."""
    players = [StatusRecordingPlayer(str(index)) for index in range(4)]
    teams = [
        Team(players=[players[0], players[1]]),
        Team(players=[players[2], players[3]]),
    ]
    game = Game(teams=teams)
    game.trumpf = Trumpf.BELL

    game.move_made(player_id=0, card=Card(Suit.BELL, 6))

    statuses = [player.statuses[0] for player in players]
    assert statuses[1:] == statuses[:-1]
    assert len({id(status) for status in statuses}) == 1


def test_get_status_preserves_complete_trick_history() -> None:
    """Status history remains complete as completed tricks are added."""
    players = [StatusRecordingPlayer(str(index)) for index in range(4)]
    for index, player in enumerate(players):
        player.id = index
    teams = [
        Team(players=[players[0], players[1]]),
        Team(players=[players[2], players[3]]),
    ]
    game = Game(teams=teams)
    game.trumpf = Trumpf.BELL
    played_cards = [
        PlayedCard(player=player, card=Card(Suit.BELL, 6 + index))
        for index, player in enumerate(players)
    ]
    game.stiche.append(
        Stich(
            player=players[0],
            played_cards=played_cards,
            trumpf=Trumpf.BELL,
        )
    )

    status = game.get_status()

    assert status["stiche"] == [
        {
            "player_id": 0,
            "trumpf": "BELL",
            "played_cards": [
                {"player_id": index, "card": f"<BELL:{6 + index}>"}
                for index in range(4)
            ],
        }
    ]

    game.stiche.append(
        Stich(
            player=players[1],
            played_cards=played_cards,
            trumpf=Trumpf.BELL,
        )
    )

    appended_status = game.get_status()

    assert len(appended_status["stiche"]) == 2
    assert appended_status["stiche"][1]["player_id"] == 1

    game.stiche = game.stiche[:1]
    updated_status = game.get_status()

    assert updated_status["stiche"] == status["stiche"]


@pytest.mark.parametrize(
    "start_key, next_key",
    [
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 0),
    ],
)
def test_get_player_index(start_key, next_key):
    generator = get_player_index(start_index=start_key)
    current_key = next(generator)
    assert current_key == next_key


@pytest.mark.parametrize("trumpf", list(Trumpf)[:6])
def test_add_points(trumpf):
    round_points = 152
    deck = Deck()
    random_players = [RandomPlayer(name=i) for i in range(4)]
    team_1 = Team(players=[random_players[0], random_players[1]])
    team_2 = Team(players=[random_players[2], random_players[3]])
    teams = [team_1, team_2]
    game = Game(teams=teams, use_counting_factor=True)
    game.trumpf = trumpf
    game.add_points(team_index=0, cards=deck.cards, last=False)
    assert team_1.points == round_points * counting_factor[trumpf]
    game.use_counting_factor = False
    game.add_points(team_index=1, cards=deck.cards, last=False)
    assert team_2.points == round_points
