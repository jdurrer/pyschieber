#########################################
##                                     ##
##               LIBRARY               ##
##                                     ##
#########################################
import logging

from pyschieber.player.base_player import BasePlayer
from pyschieber.player.challenge_player.challenge_player import ChallengePlayer
from pyschieber.player.greedy_player.greedy_player import GreedyPlayer
from pyschieber.player.gui_player import GuiPlayer
from pyschieber.player.rulebased_player.rulebased_player import RuleBasedPlayer
from pyschieber.player.treePlayer.treePlayer import TreePlayer
from pyschieber.tournament import Tournament

#########################################
##                                     ##
##               SETTINGS              ##
##                                     ##
#########################################


Spielrunden = 100
benchmark_bool = True
weisen_bool = False
counting_factor_bool = False
gui_enabled = True
gui_move_delay_ms = 400


#########################################
##                                     ##
##               LOGGING               ##
##                                     ##
#########################################

logging.basicConfig()
logger = logging.getLogger()
logger.setLevel(logging.INFO)
# logger.propagate = False


#########################################
##                                     ##
##              FUNCTIONS              ##
##                                     ##
#########################################


def start_tournament(points: float) -> None:
    """Starts a tournament with the specified point limit.
    Registers players and initiates the tournament with the configured settings.

    Args:
        points (int): The point limit for the tournament.

    Returns:
        None
    """
    tournament: Tournament = Tournament(point_limit=points)
    players = get_players()
    if gui_enabled:
        from pyschieber.gui import run_gui_tournament

        run_gui_tournament(
            tournament,
            players,
            rounds=Spielrunden,
            use_counting_factor=counting_factor_bool,
            allow_weis=weisen_bool,
            benchmark_enabled=benchmark_bool,
            delay_ms=gui_move_delay_ms,
        )
        return

    for player in players:
        tournament.register_player(player)  # type: ignore[arg-type]
    tournament.play(
        use_counting_factor=counting_factor_bool,
        allow_weis=weisen_bool,
        rounds=Spielrunden,
        benchmark_enabled=benchmark_bool,
    )


def get_players() -> list[BasePlayer]:
    # Testing code
    players1 = [  # noqa: F841
        TreePlayer(name="A"),
        TreePlayer(name="B"),
        TreePlayer(name="C"),
        TreePlayer(name="D"),
    ]

    # Basic validity Test
    # Team 1 = Challenge, Team 2 = Tree
    players2 = [  # noqa: F841
        GreedyPlayer(name="GreedyA"),
        TreePlayer(name="TreeA"),
        GreedyPlayer(name="GreedyB"),
        TreePlayer(name="TreeB"),
    ]

    """Performance test against strong opponent"""
    # # Team 1 = Challenge, Team 2 = Tree
    players3 = [  # noqa: F841
        ChallengePlayer(name="ChallengeA"),
        TreePlayer(name="TreeA"),
        ChallengePlayer(name="ChallengeB"),
        TreePlayer(name="TreeB"),
    ]

    # Team 1 = Tree, Team 2 = Challenge
    players4 = [  # noqa: F841
        TreePlayer(name="TreeA"),
        ChallengePlayer(name="ChallengeA"),
        TreePlayer(name="TreeB"),
        ChallengePlayer(name="ChallengeB"),
    ]

    """strong opponents only"""
    players5 = [  # noqa: F841
        ChallengePlayer(name="AAA"),
        ChallengePlayer(name="BBB"),
        ChallengePlayer(name="CCC"),
        ChallengePlayer(name="DDD"),
    ]

    """Plausability Test"""
    players6 = [  # noqa: F841
        ChallengePlayer(name="AAA"),
        GreedyPlayer(name="BBB"),
        ChallengePlayer(name="CCC"),
        GreedyPlayer(name="DDD"),
    ]

    players7 = [  # noqa: F841
        ChallengePlayer(name="ChallengeA"),
        RuleBasedPlayer(name="RuleA"),
        ChallengePlayer(name="ChallengeB"),
        RuleBasedPlayer(name="RuleB"),
    ]

    players8 = [  # noqa: F841
        TreePlayer(name="TreeA"),
        ChallengePlayer(name="ChallengeA"),
        TreePlayer(name="TreeB"),
        ChallengePlayer(name="ChallengeB"),
    ]

    players9: list[BasePlayer] = [
        GuiPlayer(name="Human", hint_player=TreePlayer(name="Hint")),
        ChallengePlayer(name="ChallengeA"),
        TreePlayer(name="Partner"),
        ChallengePlayer(name="ChallengeB"),
    ]

    return players9


def main() -> None:
    print("starting...")
    points = float("inf")  # To be used with rounds = #someNumberNotZero
    start_tournament(points)


if __name__ == "__main__":
    main()
