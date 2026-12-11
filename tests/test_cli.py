"""Tests for the PySchieber command-line entrypoint."""

from pyschieber.cli import build_parser, parse_player_choice
from pyschieber.player.challenge_player.challenge_player import ChallengePlayer
from pyschieber.player.greedy_player.greedy_player import GreedyPlayer
from pyschieber.player.random_player import RandomPlayer


def test_cli_parser_accepts_point_limit_and_opponent_choices() -> None:
    args = build_parser().parse_args(
        [
            "--points",
            "100",
            "--first-opponent",
            "2",
            "--second-opponent",
            "3",
            "--teammate",
            "1",
        ]
    )

    assert args.points == 100
    assert args.first_opponent == 2
    assert args.second_opponent == 3
    assert args.teammate == 1


def test_parse_player_choice_returns_configured_player_types() -> None:
    assert isinstance(parse_player_choice(1, "First"), RandomPlayer)
    assert isinstance(parse_player_choice(2, "First"), GreedyPlayer)
    assert isinstance(parse_player_choice(3, "First"), ChallengePlayer)
