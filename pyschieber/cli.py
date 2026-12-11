"""Command-line entrypoint for playing PySchieber tournaments."""

from __future__ import annotations

import argparse
import logging
import signal
import sys
from typing import TYPE_CHECKING

from pyschieber.player.challenge_player.challenge_player import ChallengePlayer
from pyschieber.player.cli_player import CliPlayer
from pyschieber.player.greedy_player.greedy_player import GreedyPlayer
from pyschieber.player.random_player import RandomPlayer
from pyschieber.tournament import Tournament

if TYPE_CHECKING:
    from collections.abc import Sequence
    from types import FrameType


class CliArgumentParser(argparse.ArgumentParser):
    """Argument parser that exits with an actionable usage message."""

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        raise SystemExit(f"{self.prog}: error: {message}")


def parse_player_choice(
    choice: int, name_suffix: str
) -> CliPlayer | RandomPlayer | GreedyPlayer | ChallengePlayer:
    """Return the configured opponent implementation for a CLI choice."""
    name = f"{name_suffix} opponent"
    player_choices: dict[
        int, CliPlayer | RandomPlayer | GreedyPlayer | ChallengePlayer
    ] = {
        1: RandomPlayer(name=f"Random {name}"),
        2: GreedyPlayer(name=f"Greedy {name}"),
        3: ChallengePlayer(name=f"Challenge {name}"),
    }
    return player_choices.get(choice, player_choices[1])


def configure_logging() -> None:
    """Configure tournament messages for terminal use."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def handle_interrupt(signum: int, frame: FrameType | None) -> None:
    """Stop the tournament cleanly after an interrupt signal."""
    del signum, frame
    print("\nPyschieber terminated. Goodbye!")
    raise SystemExit(0)


def build_parser() -> CliArgumentParser:
    """Create the command-line argument parser."""
    parser = CliArgumentParser(description="Play a game of Pyschieber.")
    parser.add_argument(
        "-p", "--points", type=int, default=1500, help="Tournament point limit"
    )
    parser.add_argument(
        "-f",
        "--first-opponent",
        type=int,
        choices=(1, 2, 3),
        default=1,
        help="First opponent: 1 Random, 2 Greedy, 3 Challenge",
    )
    parser.add_argument(
        "-s",
        "--second-opponent",
        type=int,
        choices=(1, 2, 3),
        default=1,
        help="Second opponent: 1 Random, 2 Greedy, 3 Challenge",
    )
    parser.add_argument(
        "-t",
        "--teammate",
        type=int,
        choices=(1, 2, 3),
        default=1,
        help="Teammate: 1 Random, 2 Greedy, 3 Challenge",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the interactive tournament CLI."""
    configure_logging()
    signal.signal(signal.SIGINT, handle_interrupt)

    args = build_parser().parse_args(argv)
    cli_player = CliPlayer(name="CliPlayer")
    players = [
        parse_player_choice(args.first_opponent, "First"),
        parse_player_choice(args.teammate, "Teammate"),
        parse_player_choice(args.second_opponent, "Second"),
    ]

    tournament = Tournament(point_limit=args.points)
    for player in [cli_player, *players]:
        tournament.register_player(player)
    tournament.play()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
