from copy import deepcopy

from benchmark.runner import BenchmarkConfig, run_benchmark, run_benchmark_pair
from pyschieber.player.base_player import BasePlayer
from pyschieber.player.challenge_player.challenge_player import ChallengePlayer
from pyschieber.player.greedy_player.greedy_player import GreedyPlayer
from pyschieber.player.random_player import RandomPlayer
from pyschieber.player.rulebased_player.rulebased_player import RuleBasedPlayer
from pyschieber.player.treePlayer.treePlayer import TreePlayer
from pyschieber.team import Team


def get_players() -> list[BasePlayer]:
    """Returns a list of available card player bots.

    Returns:
        list[BasePlayer]: A list of available card player bots.
    """
    return [
        RandomPlayer(name="RandomPlayer"),
        GreedyPlayer(name="GreedyPlayer"),
        ChallengePlayer(name="ChallengePlayer"),
        RuleBasedPlayer(name="RuleBasedPlayer"),
        TreePlayer(name="TreePlayer"),
    ]


def select_player(objects: list[BasePlayer]) -> BasePlayer | None:
    """Show the list of bots and prompt for a selection.

    Args:
        objects: The available card player bots to choose from.

    Returns:
        The selected bot, or None if the input was invalid.
    """
    print("Available bots:")
    for i, obj in enumerate(objects, start=1):
        print(f"{i}. {obj}")

    try:
        choice = int(input("\nEnter a number: "))

        if 1 <= choice <= len(objects):
            return objects[choice - 1]
        print(f"Please enter a number between 1 and {len(objects)}.")
        return select_player(objects)
    except ValueError:
        print("That's not a valid number!")
        return select_player(objects)  # Retry on invalid input


def main() -> None:
    # Define the bots
    objects: list[BasePlayer] = get_players()

    # Create a list for selections and select the first bot
    selected: list[BasePlayer] = [select_player(objects)]  # type: ignore

    # Second prompt to add another bot
    selected.append(select_player(objects))  # type: ignore

    # Show the final list
    team_0 = Team(
        players=[
            deepcopy(selected[0]),  # type: ignore[list-item]
            deepcopy(selected[0]),  # type: ignore[list-item]
        ]
    )
    team_1 = Team(
        players=[
            deepcopy(selected[1]),  # type: ignore[list-item]
            deepcopy(selected[1]),  # type: ignore[list-item]
        ]
    )
    result = run_benchmark(
        BenchmarkConfig(pair_count=100, seed_start=0),
        lambda seed: run_benchmark_pair(seed, team_0, team_1),
    )
    print(f"Team 0 win rate: {result.team_0_win_rate:.1%}")
    print(
        f"Team 0 average point difference: {result.team_0_average_point_difference:.1f}"
    )
    print(f"Illegal moves: {result.illegal_move_count}")
    print(f"Runtime: {result.runtime_seconds:.2f} seconds")


if __name__ == "__main__":
    main()
