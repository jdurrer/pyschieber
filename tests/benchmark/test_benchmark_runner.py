from collections.abc import Generator
from random import getstate
from random import seed as seed_random
from typing import TYPE_CHECKING, cast

from benchmark.runner import (
    BenchmarkConfig,
    BenchmarkPairResult,
    BenchmarkResult,
    run_benchmark,
    run_benchmark_pair,
)
from pyschieber.card import Card
from pyschieber.player.base_player import BasePlayer
from pyschieber.team import Team
from pyschieber.trumpf import Trumpf

if TYPE_CHECKING:
    from pyschieber.game import StatusDict
    from pyschieber.helpers.typed_dict import TypedDictPlayer


class DeterministicPlayer(BasePlayer):
    def choose_trumpf(self, geschoben: bool) -> Generator[Trumpf | None, bool, None]:  # type: ignore[override]
        del geschoben
        allowed = False
        while not allowed:
            response = yield Trumpf.ROSE
            allowed = bool(response)
            if allowed:
                yield None

    def choose_card(
        self, state: dict[str, object] | None = None
    ) -> Generator[Card | None, None, None]:
        assert state is not None
        allowed_cards = self.allowed_cards(cast("StatusDict", state))
        allowed = False
        while not allowed:
            response = yield allowed_cards[0]
            allowed = bool(response)
            if allowed:
                yield None

    def move_made(self, player_id: int, card: Card, state: dict[str, object]) -> None:
        del player_id, card, state

    def stich_over(self, state: dict[str, object] | None = None) -> None:
        del state

    def game_started(self) -> None:
        return None


def test_run_benchmark_summarizes_paired_results() -> None:
    pair_results = iter(
        [
            BenchmarkPairResult(
                seed=100,
                team_0_points=1200,
                team_1_points=900,
                illegal_moves=0,
                runtime_seconds=1.25,
                seat_hands_by_game=(),
            ),
            BenchmarkPairResult(
                seed=101,
                team_0_points=700,
                team_1_points=1100,
                illegal_moves=0,
                runtime_seconds=1.75,
                seat_hands_by_game=(),
            ),
        ]
    )
    used_seeds: list[int] = []

    def pair_runner(_seed: int) -> BenchmarkPairResult:
        used_seeds.append(_seed)
        return next(pair_results)

    result: BenchmarkResult = run_benchmark(
        BenchmarkConfig(pair_count=2, seed_start=100),
        pair_runner,
    )

    assert result.team_0_win_rate == 0.5
    assert result.team_0_average_point_difference == -50
    assert result.illegal_move_count == 0
    assert result.runtime_seconds == 3
    assert used_seeds == [100, 101]


def test_run_benchmark_pair_reuses_exact_seat_hands_with_swapped_teams() -> None:
    players = [DeterministicPlayer(name=str(index)) for index in range(4)]
    team_0 = Team(
        players=[
            cast("TypedDictPlayer", players[0]),
            cast("TypedDictPlayer", players[2]),
        ]
    )
    team_1 = Team(
        players=[
            cast("TypedDictPlayer", players[1]),
            cast("TypedDictPlayer", players[3]),
        ]
    )
    for player_id, player in enumerate(players):
        player.id = player_id

    first = run_benchmark_pair(seed=42, team_0=team_0, team_1=team_1)
    second = run_benchmark_pair(seed=42, team_0=team_0, team_1=team_1)

    assert first.seat_hands_by_game[0] == first.seat_hands_by_game[1]
    assert second.seat_hands_by_game == first.seat_hands_by_game
    assert first.team_0_points == second.team_0_points
    assert first.team_1_points == second.team_1_points
    assert first.illegal_moves == second.illegal_moves == 0


def test_run_benchmark_pair_restores_process_random_state() -> None:
    players = [DeterministicPlayer(name=str(index)) for index in range(4)]
    team_0 = Team(
        players=[
            cast("TypedDictPlayer", players[0]),
            cast("TypedDictPlayer", players[2]),
        ]
    )
    team_1 = Team(
        players=[
            cast("TypedDictPlayer", players[1]),
            cast("TypedDictPlayer", players[3]),
        ]
    )
    for player_id, player in enumerate(players):
        player.id = player_id

    seed_random(9876)
    random_state = getstate()

    run_benchmark_pair(seed=42, team_0=team_0, team_1=team_1)

    assert getstate() == random_state
