from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, NoReturn  # Required for Python < 3.9

if TYPE_CHECKING:
    from collections.abc import Generator

    from pyschieber.card import Card
    from pyschieber.game import StatusDict
    from pyschieber.trumpf import Trumpf


def main() -> None:
    print("This file is a helper file for typehinting.")


if __name__ == "__main__":
    main()


@dataclass(slots=True)
class TypedDictPlayer:
    name: str
    cards: list[Card]
    trumpf_list: list[Trumpf]
    id: int | None

    def get_dict(self) -> dict[str, type]:
        raise NotImplementedError

    def set_card(self, card: Card) -> None: ...

    def choose_trumpf(self, geschoben: bool) -> NoReturn:
        raise NotImplementedError

    def choose_card(self, state: StatusDict) -> Generator[Card | None, bool, None]:
        raise NotImplementedError

    def move_made(self, player_id: int, card: Card, state: StatusDict) -> None: ...

    def stich_over(self, state: StatusDict) -> None: ...

    def game_started(self) -> None: ...

    def allowed_cards(self, state: dict[str, object]) -> list[Card]:
        raise NotImplementedError

    def choose_card_treesearch(self, state: StatusDict) -> list[Card]:
        raise NotImplementedError
