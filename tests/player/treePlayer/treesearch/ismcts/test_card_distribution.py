import numpy as np
import pytest

from pyschieber.player.treePlayer.treesearch.ismcts.card_distribution import (
    CardDistributionSolver,
    calculate_world_count,
)


def test_sample_returns_valid_hand_sizes_and_card_domains() -> None:
    hand_card_lengths = [2, 1]
    possibility_masks = [[1, 1], [1, 0], [1, 1]]
    solver = CardDistributionSolver(
        hand_card_lengths,
        possibility_masks,
        random_state=np.random.RandomState(7),
    )

    solution = solver.sample()

    for card_index, player_id in enumerate(solution):
        if player_id != 2:
            assert possibility_masks[card_index][player_id] == 1
    counts = [solution.count(player_id) for player_id in range(2)]
    assert counts == hand_card_lengths


def test_sample_is_uniform_for_a_two_world_case() -> None:
    hand_card_lengths = [1, 1]
    possibility_masks = [[1, 1], [1, 1]]
    solver = CardDistributionSolver(
        hand_card_lengths,
        possibility_masks,
        random_state=np.random.RandomState(19),
    )

    world_counts: dict[tuple[int, int], int] = dict.fromkeys(
        ((0, 1), (1, 0)),
        0,
    )
    for _ in range(6000):
        sample = solver.sample()
        assignment = (sample[0], sample[1])
        world_counts[assignment] += 1

    assert set(world_counts) == {(0, 1), (1, 0)}
    assert all(2850 <= count <= 3150 for count in world_counts.values())


def test_sample_is_seed_reproducible() -> None:
    hand_card_lengths = [1, 1]
    possibility_masks = [[1, 1], [1, 1]]
    first = CardDistributionSolver(
        hand_card_lengths,
        possibility_masks,
        random_state=np.random.RandomState(42),
    )
    second = CardDistributionSolver(
        hand_card_lengths,
        possibility_masks,
        random_state=np.random.RandomState(42),
    )

    assert [first.sample() for _ in range(20)] == [second.sample() for _ in range(20)]


def test_initialize_rejects_invalid_possibility_rows() -> None:
    with pytest.raises(ValueError, match="binary flag"):
        CardDistributionSolver([1, 1], [[1, 0], [1]])

    with pytest.raises(ValueError, match="binary flag"):
        CardDistributionSolver([1, 1], [[1, 2], [1, 1]])


def test_calculate_world_count_uses_exact_hand_constraints() -> None:
    solver = CardDistributionSolver(
        hand_card_lengths=[1, 1],
        possible_players_holding_card=[[1, 1], [1, 1], [0, 0]],
    )

    assert calculate_world_count(solver) == 2


def test_constructor_rejects_infeasible_card_distribution() -> None:
    with pytest.raises(ValueError, match="No feasible card distribution"):
        CardDistributionSolver(
            hand_card_lengths=[1, 1],
            possible_players_holding_card=[[1, 0], [1, 0]],
        )
