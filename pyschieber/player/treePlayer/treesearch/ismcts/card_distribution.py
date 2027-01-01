"""Uniform sampling for possible opponent card distributions."""

from __future__ import annotations

import numpy as np


class CardDistributionSolver:
    """Build exact completion counts and sample one feasible card distribution."""

    def __init__(
        self,
        hand_card_lengths: list[int],
        possible_players_holding_card: list[list[int]],
        random_state: np.random.RandomState | None = None,
    ) -> None:
        self.hand_card_lengths = hand_card_lengths
        self.possible_players_holding_card = possible_players_holding_card
        self.number_of_players = len(hand_card_lengths)
        self.number_of_cards = len(possible_players_holding_card)
        self._random_state = random_state or np.random.RandomState()
        self._completion_counts: dict[tuple[int, tuple[int, ...]], int] = {}

        self._validate_domains()
        self.world_count = calculate_world_count(self)
        if self.world_count == 0:
            raise ValueError("No feasible card distribution satisfies the constraints.")

    def _validate_domains(self) -> None:
        for flags in self.possible_players_holding_card:
            if len(flags) != self.number_of_players or any(
                flag not in (0, 1) for flag in flags
            ):
                raise ValueError(
                    "Each card possibility row must contain one binary flag "
                    "for every player."
                )

    def completion_count(
        self,
        card_index: int,
        counts: tuple[int, ...],
    ) -> int:
        """Count completions from a card index and current hand counts."""
        cache_key = (card_index, counts)
        if cache_key in self._completion_counts:
            return self._completion_counts[cache_key]

        if card_index == self.number_of_cards:
            result = int(counts == tuple(self.hand_card_lengths))
            self._completion_counts[cache_key] = result
            return result

        candidates = [
            player_id
            for player_id, allowed in enumerate(
                self.possible_players_holding_card[card_index]
            )
            if allowed
        ]
        if not candidates:
            result = self.completion_count(card_index + 1, counts)
            self._completion_counts[cache_key] = result
            return result

        total = 0
        targets = tuple(self.hand_card_lengths)
        for player_id in candidates:
            if counts[player_id] >= targets[player_id]:
                continue
            next_counts = list(counts)
            next_counts[player_id] += 1
            total += self.completion_count(
                card_index + 1,
                tuple(next_counts),
            )
        self._completion_counts[cache_key] = total
        return total

    def sample(self) -> list[int]:
        """Return exactly one uniformly sampled feasible card distribution."""
        counts = [0] * self.number_of_players
        assignment = [self.number_of_players] * self.number_of_cards

        for card_index, possibility_mask in enumerate(
            self.possible_players_holding_card
        ):
            candidates = [
                player_id
                for player_id, allowed in enumerate(possibility_mask)
                if allowed
            ]
            if not candidates:
                continue

            weighted_candidates: list[int] = []
            weights: list[int] = []
            for player_id in candidates:
                if counts[player_id] >= self.hand_card_lengths[player_id]:
                    continue
                next_counts = list(counts)
                next_counts[player_id] += 1
                completion_count = self.completion_count(
                    card_index + 1,
                    tuple(next_counts),
                )
                if completion_count:
                    weighted_candidates.append(player_id)
                    weights.append(completion_count)

            if not weighted_candidates:
                raise ValueError("No feasible card distribution remains.")

            probabilities = [weight / sum(weights) for weight in weights]
            player_id = int(
                self._random_state.choice(
                    weighted_candidates,
                    p=probabilities,
                )
            )
            assignment[card_index] = player_id
            counts[player_id] += 1

        if tuple(counts) != tuple(self.hand_card_lengths):
            raise ValueError("No feasible card distribution satisfies the constraints.")
        return assignment


def calculate_world_count(csp: CardDistributionSolver) -> int:
    """Return the exact number of feasible card distributions."""
    return csp.completion_count(0, (0,) * csp.number_of_players)
