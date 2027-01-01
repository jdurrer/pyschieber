"""Pure data models and visibility helpers for the PySchieber GUI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from pyschieber.player.gui_player import GuiPlayer

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyschieber.card import Card
    from pyschieber.trumpf import Trumpf

GuiMode = Literal["live", "replay"]
ViewMode = Literal["player", "omniscient"]
SeatPosition = Literal["top", "right", "bottom", "left"]

DEFAULT_SEAT_LAYOUT: dict[SeatPosition, int] = {
    "top": 0,
    "right": 1,
    "bottom": 2,
    "left": 3,
}


@dataclass(frozen=True, slots=True)
class BoardState:
    """Unified, immutable table snapshot rendered in Live and Replay modes."""

    mode: GuiMode
    view_mode: ViewMode
    human_seat: int | None
    round_number: int
    total_rounds: int | None
    stich_number: int
    trumpf: Trumpf | None
    geschoben: bool
    players: tuple[tuple[int, str], ...]
    scores: tuple[int, int]
    hands: tuple[tuple[Card, ...], ...]
    table: tuple[tuple[int, Card], ...]
    stich_winner_id: int | None = None
    active_player_id: int | None = None
    status_text: str = ""
    card_count: int | None = None


def seat_layout(human_seat: int | None) -> dict[SeatPosition, int]:
    """Map table screen positions to player seat indices (0..3).

    In Omniscient and Replay views (``human_seat is None``), seats match the
    legacy fixed layout (0 top, 1 right, 2 bottom, 3 left). In Player view,
    the ring rotates clockwise so the human player always sits at the bottom.
    """
    if human_seat is None:
        return dict(DEFAULT_SEAT_LAYOUT)
    return {
        "bottom": human_seat % 4,
        "left": (human_seat + 1) % 4,
        "top": (human_seat + 2) % 4,
        "right": (human_seat + 3) % 4,
    }


def _card_sort_key(card: Card) -> tuple[int, int]:
    """Return a tuple key for sorting cards by suit and rank."""
    return (card.suit.value, card.value)


def visible_hand(
    hands: tuple[tuple[Card, ...], ...],
    seat_id: int,
    view_mode: ViewMode,
    human_seat: int | None,
) -> tuple[Card | None, ...]:
    """Return cards visible for a seat, replacing hidden cards with ``None``."""
    hand = hands[seat_id] if 0 <= seat_id < len(hands) else ()
    if view_mode == "omniscient" or human_seat == seat_id:
        return tuple(sorted(hand, key=_card_sort_key))
    return (None,) * len(hand)


def validate_gui_players(players: Sequence[object]) -> GuiPlayer | None:
    """Validate GUI player setup and return the single ``GuiPlayer``, if any.

    Ensures at most one ``GuiPlayer`` is registered and that its configured
    ``hint_player`` is not the same object as any seated player.
    """
    gui_players = [player for player in players if isinstance(player, GuiPlayer)]
    if len(gui_players) > 1:
        names = ", ".join(player.name for player in gui_players)
        raise ValueError(
            f"At most one GuiPlayer is supported per game; found {len(gui_players)}: {names}."
        )
    if not gui_players:
        return None
    gui_player = gui_players[0]
    if gui_player.hint_player is not None and any(
        seated is gui_player.hint_player for seated in players
    ):
        raise ValueError(
            "GuiPlayer hint_player must be a separate instance, not one of the seated players."
        )
    return gui_player


def team_label_for_seat(seat_id: int) -> str:
    """Return the team label (Team 1 for seats 0/2, Team 2 for seats 1/3)."""
    return "Team 1" if seat_id % 2 == 0 else "Team 2"
