from __future__ import annotations

# Type Annotation
from typing import TYPE_CHECKING, Literal

from pyschieber.player.rulebased_player.helpers.state_dict_to_dataclass import (
    Status,
    StatusDict,
    translate_get_status_to_dataclass,
)
from pyschieber.player.rulebased_player.strategy.card_counter import CardCounter
from pyschieber.player.rulebased_player.strategy.mode.bottom_up_mode import BottomUpMode
from pyschieber.player.rulebased_player.strategy.mode.top_down_mode import TopDownMode
from pyschieber.player.rulebased_player.strategy.mode.trumpf_color_mode import (
    TrumpfColorMode,
)
from pyschieber.suit import Suit
from pyschieber.trumpf import Trumpf

if TYPE_CHECKING:
    from pyschieber.card import Card
    from pyschieber.player.base_player import BasePlayer
    from pyschieber.player.rulebased_player.strategy.mode.mode import Mode


class JassStrategy:
    def __init__(self, player: BasePlayer) -> None:
        self.player = player
        self.card_counter: CardCounter = CardCounter(player)

    def chose_trumpf(self, cards: list[Card], geschoben: bool) -> str:
        """Choose best possible suit to make trumpf.

        Args:
            cards (Cards, list): Handcards
            geschoben (bool): if partner has geschoben.

        Returns:
            Trumpf: chosen Trumpf
        """
        scores: list[tuple[Trumpf, int]] = []

        if not geschoben:
            scores.append((Trumpf.SCHIEBEN, 54))

        topdownmode = TopDownMode(self.card_counter)
        scores.append(
            (Trumpf.OBE_ABE, topdownmode.calculate_mode_score(cards, geschoben))
        )

        bottomupmode = BottomUpMode(self.card_counter)
        scores.append(
            (Trumpf.UNDE_UFE, bottomupmode.calculate_mode_score(cards, geschoben))
        )

        for suit in Suit:
            trumpfcolormode = TrumpfColorMode(suit, self.card_counter)
            scores.append(
                (
                    Trumpf[suit.name],
                    trumpfcolormode.calculate_mode_score(cards, geschoben),
                )
            )

        return max(scores, key=lambda x: x[1])[0]  # type: ignore[return-value]

    def get_mode(
        self,
        trumpf: Literal[
            "ROSE", "BELL", "ACORN", "SHIELD", "OBE_ABE", "UNDE_UFE", "SCHIEBEN"
        ],
    ) -> TopDownMode | BottomUpMode | TrumpfColorMode:
        """Returns the mode strategy object corresponding to the given trumpf.

        This function maps the trumpf value to its respective mode strategy class instance.

        Args:
            trumpf: The trumpf value indicating the current game mode.

        Returns:
            An instance of the mode strategy class corresponding to the trumpf.
        """
        modes: dict[str, TopDownMode | BottomUpMode | TrumpfColorMode] = {
            "OBE_ABE": TopDownMode(self.card_counter),
            "UNDE_UFE": BottomUpMode(self.card_counter),
            "ROSE": TrumpfColorMode(Suit["ROSE"], self.card_counter),
            "BELL": TrumpfColorMode(Suit["BELL"], self.card_counter),
            "ACORN": TrumpfColorMode(Suit["ACORN"], self.card_counter),
            "SHIELD": TrumpfColorMode(Suit["SHIELD"], self.card_counter),
        }
        return modes[trumpf]

    def choose_card(self, allowed_cards: list[Card], state: StatusDict) -> Card | None:
        """Choose a card to be played

        Args:
            allowed_cards (list, Cards): list of allowed cards to play
            state (dict): gamestate
            role (str): what role player plays.

        Returns:
            Card | None: best card to play or None if rule based approach did not find a best suited card to play. This behavior is intended!
        """
        status: Status = translate_get_status_to_dataclass(state)

        if len(allowed_cards) == 1:
            return allowed_cards[0]

        mode: Mode = self.get_mode(status.trumpf)
        return mode.get_card_to_play(allowed_cards, status, self.player.role or "")

    def move_made(self, player_id: int, card: Card, status: Status) -> None:
        """Keeps track of who did what (Players and played Cards).

        Args:
            player_id (int): ID of the player that took action.
            card (Card): The card they played.
            status(Status): current gamestate
        """
        mode: Mode = self.get_mode(status.trumpf)
        mode.card_played(player_id, card, status)


def main() -> None:
    print("This File cannot run on its own.")


if __name__ == "__main__":
    main()
