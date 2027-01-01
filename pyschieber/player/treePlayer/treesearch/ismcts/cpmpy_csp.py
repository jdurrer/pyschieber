"""
CARD DISTRIBUTION Constraint Satisfaction Problem (CSP) USING CPMPY
=============================================================
GitHub: https://github.com/CPMpy/cpmpy
PyPI: https://pypi.org/project/cpmpy/
"""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

import cpmpy as cp

if TYPE_CHECKING:
    from cpmpy.expressions.variables import NDVarArray


class CardDistributionSolver:
    """Represent a card distribution constraint satisfaction problem instance.

    This class encapsulates the configuration and solving of a CSP that models how
    cards can be distributed among players while respecting hand sizes and card
    holding possibilities.

    Args:
        hand_card_lengths: A list containing the number of cards expected in each players hand, starting at player_id 0.
        possible_players_holding_card: A list of binary flag lists, where each inner list represents a card and each position represents a player. A value of 1 means that the player may hold the card.
    """

    def __init__(
        self,
        hand_card_lengths: list[int],
        possible_players_holding_card: list[list[int]],
    ) -> None:
        """Initialize a new card distribution constraint satisfaction problem instance.

        This constructor prepares the internal state required to model card distributions
        as a constraint satisfaction problem for the given player and game status.

        Args:
            hand_card_lengths: A list containing the number of cards expected in each players hand, starting at player_id 0.
                Example at start of the game: [9, 9, 9, 9], because player1, player2, player3, player4 all have 9 handcards.
            possible_players_holding_card: A list of binary flag lists, where each inner list represents a card and each position represents a player. For example, [1, 0, 1, 1] means players 0, 2, and 3 may hold the card.
        """
        self.hand_card_lengths = hand_card_lengths
        self.possible_players_holding_card = possible_players_holding_card
        self.number_of_players = len(hand_card_lengths)
        self.number_of_cards = len(possible_players_holding_card)
        # The extra value represents cards that have already been played.
        self.cards: NDVarArray = cp.intvar(
            0, self.number_of_players, shape=self.number_of_cards
        )
        self.model: cp.Model = cp.Model()
        self.solver: cp.SolverLookup = cp.SolverLookup.get("ortools", self.model)
        self._initialize_problem()
        self._seen_solutions: set[tuple[int, ...]] = set()
        self.world_count = calculate_world_count(self)
        if self.world_count == 0:
            raise ValueError("No feasible card distribution satisfies the constraints.")

    def _initialize_problem(self) -> None:
        """Set up the CSP variables and constraints for card distribution.

        This method restricts each card variable to its candidate players and adds a
        global cardinality constraint to enforce the configured hand sizes.
        """
        for card, flags in zip(
            self.cards, self.possible_players_holding_card, strict=True
        ):
            if len(flags) != self.number_of_players or any(
                flag not in (0, 1) for flag in flags
            ):
                raise ValueError(
                    "Each card possibility row must contain one binary flag "
                    "for every player."
                )

            candidates = [
                player_id for player_id, allowed in enumerate(flags) if allowed
            ] or [self.number_of_players]
            self.model += cp.InDomain(card, candidates)

        self.model += cp.GlobalCardinalityCount(
            list(self.cards),
            list(range(self.number_of_players)),
            self.hand_card_lengths,
        )

        self.solver = cp.SolverLookup.get("ortools", self.model)

    def solve_iter(self) -> list[int]:
        """Return the next unseen feasible card distribution.

        Previously returned distributions are excluded from the solver model.
        When every feasible distribution has been returned, an empty list is
        returned.

        Returns:
            One feasible card distribution, or an empty list when exhausted.
        """
        if len(self._seen_solutions) >= self.world_count:
            return []

        while self.solver.solve():
            solution = tuple(int(card.value()) for card in self.cards)
            if solution not in self._seen_solutions:
                self._seen_solutions.add(solution)
                return list(solution)

            self.model += (
                cp.sum(
                    [
                        card != value
                        for card, value in zip(self.cards, solution, strict=True)
                    ]
                )
                >= 1
            )
            self.solver = cp.SolverLookup.get("ortools", self.model)

        return []


def calculate_world_count(csp: CardDistributionSolver) -> int:
    """Count exact feasible card distributions without generating them.

    Cards without a candidate player are already played and consume no hand slot.
    The remaining cards are assigned through four hand-count states.

    Args:
        csp: Card distribution CSP.

    Returns:
        The exact number of feasible card distributions.
    """
    targets = tuple(csp.hand_card_lengths)

    @cache
    def count(card_index: int, counts: tuple[int, ...]) -> int:
        if card_index == csp.number_of_cards:
            return int(counts == targets)

        candidates = [
            player_id
            for player_id, allowed in enumerate(
                csp.possible_players_holding_card[card_index]
            )
            if allowed
        ]
        if not candidates:
            return count(card_index + 1, counts)

        total = 0
        for player_id in candidates:
            if counts[player_id] >= targets[player_id]:
                continue
            next_counts = list(counts)
            next_counts[player_id] += 1
            total += count(card_index + 1, tuple(next_counts))
        return total

    return count(0, (0,) * csp.number_of_players)


def main() -> None:  # sourcery skip: use-named-expression
    print("Test CardDistributionSolver with a small example:")
    solver = CardDistributionSolver(
        hand_card_lengths=[2, 2],
        possible_players_holding_card=[[0, 1], [1, 1], [1, 1], [1, 0]],
    )

    status = solver.solve_iter()
    if status:
        # Extract the optimized card distribution: card_idx -> player_idx
        solution = [int(card.value()) for card in solver.cards]
        card_to_player = dict(enumerate(solution))
        print(card_to_player)

    print("World count:", calculate_world_count(solver))


if __name__ == "__main__":
    main()
