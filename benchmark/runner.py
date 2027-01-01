from collections.abc import Callable, Sequence
from dataclasses import dataclass
from random import Random, getstate, setstate
from random import seed as seed_random
from time import perf_counter

from pyschieber.card import Card
from pyschieber.deck import Deck
from pyschieber.game import Game
from pyschieber.team import Team


@dataclass(frozen=True, slots=True)
class BenchmarkConfig:
    """Configuration for a deterministic benchmark run."""

    pair_count: int
    seed_start: int

    def __post_init__(self) -> None:
        if self.pair_count <= 0:
            raise ValueError("pair_count must be greater than zero")
        if self.seed_start < 0:
            raise ValueError("seed_start must not be negative")

    @property
    def seeds(self) -> tuple[int, ...]:
        """Return the fixed seed schedule for each benchmark pair."""
        return tuple(range(self.seed_start, self.seed_start + self.pair_count))


@dataclass(frozen=True, slots=True)
class BenchmarkPairResult:
    """Outcome of one paired benchmark."""

    seed: int
    team_0_points: int
    team_1_points: int
    illegal_moves: int
    runtime_seconds: float
    seat_hands_by_game: Sequence[Sequence[Sequence[Card]]]

    def __post_init__(self) -> None:
        if self.seed < 0:
            raise ValueError("seed must not be negative")
        if self.illegal_moves < 0:
            raise ValueError("illegal_moves must not be negative")
        if self.runtime_seconds < 0:
            raise ValueError("runtime_seconds must not be negative")

    @property
    def team_0_point_difference(self) -> int:
        """Return team zero's point difference for the pair."""
        return self.team_0_points - self.team_1_points


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    """Aggregated outcome of a benchmark run."""

    pair_results: Sequence[BenchmarkPairResult]

    @property
    def team_0_win_rate(self) -> float:
        """Return the fraction of pairs won by team zero."""
        wins = sum(
            result.team_0_points > result.team_1_points for result in self.pair_results
        )
        return wins / len(self.pair_results)

    @property
    def team_0_average_point_difference(self) -> float:
        """Return team zero's average point difference per pair."""
        total = sum(result.team_0_point_difference for result in self.pair_results)
        return total / len(self.pair_results)

    @property
    def illegal_move_count(self) -> int:
        """Return the total number of illegal moves."""
        return sum(result.illegal_moves for result in self.pair_results)

    @property
    def runtime_seconds(self) -> float:
        """Return the total benchmark runtime."""
        return sum(result.runtime_seconds for result in self.pair_results)


def run_benchmark(
    config: BenchmarkConfig,
    pair_runner: Callable[[int], BenchmarkPairResult],
) -> BenchmarkResult:
    """Run every configured pair and aggregate the outcomes."""
    pair_results = tuple(pair_runner(seed) for seed in config.seeds)
    return BenchmarkResult(pair_results=pair_results)


def _create_deal(seed: int) -> tuple[tuple[Card, ...], ...]:
    deck = Deck()
    Random(seed).shuffle(deck.cards)
    return tuple(tuple(deck.cards[seat::4]) for seat in range(4))


def _reset_team(team: Team) -> None:
    team.reset_points()
    for player in team.players:
        player.cards = []
        if hasattr(player, "role"):
            player.role = None


def _play_game(
    teams: tuple[Team, Team],
    deal: tuple[tuple[Card, ...], ...],
) -> tuple[int, int, int, tuple[tuple[Card, ...], ...]]:
    players = (
        teams[0].players[0],
        teams[1].players[0],
        teams[0].players[1],
        teams[1].players[1],
    )
    for player_id, player in enumerate(players):
        player.id = player_id

    game = Game(
        teams=list(teams),
        point_limit=1000,
        use_counting_factor=False,
    )
    game.play(
        start_player_index=0,
        whole_rounds=True,
        allow_weis=False,
        deal=deal,
    )
    return (
        game.teams[0].points,
        game.teams[1].points,
        game.illegal_move_count,
        game.dealt_hands,
    )


def run_benchmark_pair(
    seed: int,
    team_0: Team,
    team_1: Team,
) -> BenchmarkPairResult:
    """Run one paired benchmark with identical seat hands and swapped teams."""
    deal = _create_deal(seed)
    original_random_state = getstate()
    started_at = perf_counter()
    try:
        _reset_team(team_0)
        _reset_team(team_1)
        seed_random(seed)
        first = _play_game((team_0, team_1), deal)

        _reset_team(team_0)
        _reset_team(team_1)
        seed_random(seed)
        second = _play_game((team_1, team_0), deal)
    finally:
        setstate(original_random_state)

    team_0_points = first[0] + second[1]
    team_1_points = first[1] + second[0]
    return BenchmarkPairResult(
        seed=seed,
        team_0_points=team_0_points,
        team_1_points=team_1_points,
        illegal_moves=first[2] + second[2],
        runtime_seconds=perf_counter() - started_at,
        seat_hands_by_game=(first[3], second[3]),
    )
