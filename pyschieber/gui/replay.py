"""Replay loader and timeline for dataclass-based ``games.pickle`` files."""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import TYPE_CHECKING

from pyschieber.gui.models import BoardState
from pyschieber.stich import PlayedCard, Stich

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyschieber.card import Card
    from pyschieber.game import Game


def _validate_game_schema(game: object) -> None:
    stiche = getattr(game, "stiche", None)
    if stiche is None:
        raise ValueError("Unsupported replay object: missing 'stiche' attribute.")
    for stich in stiche:
        if not isinstance(stich, Stich):
            raise ValueError(
                "Unsupported replay format: expected dataclass Stich entries "
                "(legacy tuple pickles are not supported)."
            )
        for played_card in stich.played_cards:
            if not isinstance(played_card, PlayedCard):
                raise ValueError(
                    "Unsupported replay format: expected dataclass PlayedCard entries."
                )


def _player_seat_id(game: Game, player: object) -> int:
    player_id = getattr(player, "id", None)
    if isinstance(player_id, int):
        return player_id
    return game.players.index(player)  # type: ignore[arg-type]


class ReplayTimeline:
    """Interactive cursor over completed PySchieber games."""

    def __init__(self, games: Sequence[Game]) -> None:
        if not games:
            raise ValueError("Replay file contains no games.")
        for game in games:
            _validate_game_schema(game)
        self.games: list[Game] = list(games)
        self.round_index = 0
        self.stich_index = 0
        self.card_count = 0

    def __len__(self) -> int:
        return len(self.games)

    def current_state(self) -> BoardState:
        """Build a ``BoardState`` snapshot for the current replay cursor."""
        game = self.games[self.round_index]
        players = tuple(
            (_player_seat_id(game, player), str(player.name)) for player in game.players
        )
        scores = (int(game.teams[0].points), int(game.teams[1].points))

        if not game.stiche:
            return BoardState(
                mode="replay",
                view_mode="omniscient",
                human_seat=None,
                round_number=self.round_index + 1,
                total_rounds=len(self.games),
                stich_number=0,
                trumpf=game.trumpf,
                geschoben=bool(game.geschoben),
                players=players,
                scores=scores,
                hands=((), (), (), ()),
                table=(),
                status_text=f"Replay round {self.round_index + 1}/{len(self.games)} (no tricks recorded)",
                card_count=0,
            )

        max_stich = len(game.stiche) - 1
        self.stich_index = min(max(self.stich_index, 0), max_stich)
        current_stich = game.stiche[self.stich_index]
        max_cards = len(current_stich.played_cards)
        self.card_count = min(max(self.card_count, 0), max_cards)

        table = tuple(
            (_player_seat_id(game, played.player), played.card)
            for played in current_stich.played_cards[: self.card_count]
        )

        hands: list[list[Card]] = [[], [], [], []]
        for played in current_stich.played_cards[self.card_count :]:
            seat = _player_seat_id(game, played.player)
            hands[seat].append(played.card)
        for future_stich in game.stiche[self.stich_index + 1 :]:
            for played in future_stich.played_cards:
                seat = _player_seat_id(game, played.player)
                hands[seat].append(played.card)

        stich_winner_id = _player_seat_id(game, current_stich.player)
        winner_name = str(current_stich.player.name)
        status = (
            f"Replay | Round {self.round_index + 1}/{len(self.games)} | "
            f"Trick {self.stich_index + 1}/{len(game.stiche)} | "
            f"Cards {self.card_count}/{max_cards} | Winner: {winner_name}"
        )

        return BoardState(
            mode="replay",
            view_mode="omniscient",
            human_seat=None,
            round_number=self.round_index + 1,
            total_rounds=len(self.games),
            stich_number=self.stich_index + 1,
            trumpf=game.trumpf,
            geschoben=bool(game.geschoben),
            players=players,
            scores=scores,
            hands=tuple(tuple(hand) for hand in hands),
            table=table,
            stich_winner_id=stich_winner_id,
            status_text=status,
            card_count=self.card_count,
        )

    def next_card(self) -> BoardState:
        """Advance by one played card (or trick/round at boundaries)."""
        game = self.games[self.round_index]
        if not game.stiche:
            return self.next_round()
        max_cards = len(game.stiche[self.stich_index].played_cards)
        if self.card_count < max_cards:
            self.card_count += 1
        elif self.stich_index < len(game.stiche) - 1:
            self.stich_index += 1
            self.card_count = 0
        elif self.round_index < len(self.games) - 1:
            self.round_index += 1
            self.stich_index = 0
            self.card_count = 0
        return self.current_state()

    def prev_card(self) -> BoardState:
        """Step backward by one played card (or trick/round at boundaries)."""
        if self.card_count > 0:
            self.card_count -= 1
        elif self.stich_index > 0:
            self.stich_index -= 1
            prev_stich = self.games[self.round_index].stiche[self.stich_index]
            self.card_count = max(len(prev_stich.played_cards) - 1, 0)
        elif self.round_index > 0:
            self.round_index -= 1
            prev_game = self.games[self.round_index]
            self.stich_index = max(len(prev_game.stiche) - 1, 0)
            if prev_game.stiche:
                self.card_count = max(
                    len(prev_game.stiche[self.stich_index].played_cards) - 1, 0
                )
            else:
                self.card_count = 0
        return self.current_state()

    def next_round(self) -> BoardState:
        """Jump to the start of the next round."""
        if self.round_index < len(self.games) - 1:
            self.round_index += 1
            self.stich_index = 0
            self.card_count = 0
        return self.current_state()

    def prev_round(self) -> BoardState:
        """Jump to the start of the previous round."""
        if self.round_index > 0:
            self.round_index -= 1
        self.stich_index = 0
        self.card_count = 0
        return self.current_state()

    def goto_round(self, round_index: int) -> BoardState:
        """Jump to a clamped 0-based round index."""
        self.round_index = min(max(round_index, 0), len(self.games) - 1)
        self.stich_index = 0
        self.card_count = 0
        return self.current_state()


def load_replay_file(filepath: str | Path) -> ReplayTimeline:
    """Load a ``games.pickle`` file into a ``ReplayTimeline``."""
    path = Path(filepath)
    with path.open("rb") as handle:
        loaded = pickle.load(handle)
    games = loaded if isinstance(loaded, list) else [loaded]
    return ReplayTimeline(games)
