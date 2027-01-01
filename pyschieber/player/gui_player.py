"""Human player controlled through the GUI with console fallback."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from pyschieber.card import Card, from_string_to_card
from pyschieber.player.base_player import BasePlayer
from pyschieber.player.cli_player import CliPlayer
from pyschieber.rules.trumpf_rules import trumpf_allowed
from pyschieber.trumpf import Trumpf

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

    from pyschieber.game import StatusDict


class GuiInputSession(Protocol):
    """Protocol implemented by the live GUI session to collect human moves."""

    def request_trumpf(
        self,
        *,
        player_id: int,
        hand: tuple[Card, ...],
        geschoben: bool,
        allowed_trumpfs: tuple[Trumpf, ...],
        hint_fn: Callable[[], Trumpf] | None = None,
        hint_engine_name: str | None = None,
    ) -> Trumpf:
        """Prompt the human player to choose a trumpf."""

    def request_card(
        self,
        *,
        player_id: int,
        hand: tuple[Card, ...],
        table: tuple[tuple[int, Card], ...],
        trumpf: Trumpf | None,
        allowed_cards: tuple[Card, ...],
        hint_fn: Callable[[], Card] | None = None,
        hint_engine_name: str | None = None,
    ) -> Card:
        """Prompt the human player to choose a card to play."""


class GuiPlayer(BasePlayer):
    """Interactive human player backed by a GUI session or CLI fallback.

    When a GUI session is attached, move prompts are routed to the Tkinter UI.
    When no session is attached (e.g., ``gui_enabled = False``), prompts fall
    back automatically to ``CliPlayer``.

    An optional ``hint_player`` acts as a shadow advisor synchronized with
    dealt cards and game notifications so hints work for both stateless and
    stateful bots (``RuleBasedPlayer``, ``ChallengePlayer``, ``TreePlayer``).
    """

    def __init__(
        self,
        name: str = "Human",
        hint_player: BasePlayer | None = None,
    ) -> None:
        super().__init__(name=name)
        self._cli_fallback = CliPlayer(name=name)
        self._session: GuiInputSession | None = None
        self.hint_player: BasePlayer | None = hint_player

    @property
    def hint_engine_name(self) -> str | None:
        """Return the display name for the configured hint engine, if any."""
        if self.hint_player is None:
            return None
        return type(self.hint_player).__name__

    def __getstate__(self) -> dict[str, object]:
        """Exclude live session and hint engine so played games remain pickleable."""
        state = dict(self.__dict__)
        state["_session"] = None
        state["hint_player"] = None
        return state

    def attach_session(self, session: GuiInputSession) -> None:
        """Attach an active GUI session to receive human move prompts."""
        self._session = session

    def detach_session(self) -> None:
        """Detach the active GUI session so future calls fall back to CLI."""
        self._session = None

    def set_card(self, card: Card) -> None:
        """Record a dealt card and mirror it into the shadow hint engine."""
        super().set_card(card)
        advisor = self.hint_player
        if advisor is None:
            return
        advisor.id = self.id
        # Tournament.reset() clears self.cards directly between rounds; reset
        # the advisor's hand on the first dealt card so 9-card strategy init runs.
        if len(self.cards) == 1:
            advisor.cards = []
        advisor.set_card(card)

    def move_made(self, player_id: int, card: Card, state: dict[str, object]) -> None:
        """Mirror move notifications into the shadow hint engine."""
        advisor = self.hint_player
        if advisor is None:
            return
        advisor.id = self.id
        advisor.move_made(player_id, card, state)

    def stich_over(self, state: dict[str, object] | None = None) -> None:
        """Mirror trick-over notifications into the shadow hint engine."""
        advisor = self.hint_player
        if advisor is None:
            return
        advisor.id = self.id
        advisor.stich_over(state=state)

    def game_started(self) -> None:
        """Mirror game-start notifications into the shadow hint engine."""
        advisor = self.hint_player
        if advisor is None:
            return
        advisor.id = self.id
        advisor.game_started()

    def _suggest_trumpf(self, geschoben: bool) -> Trumpf:
        advisor = self.hint_player
        assert advisor is not None
        advisor.id = self.id
        advisor.cards = list(self.cards)
        generator = advisor.choose_trumpf(geschoben=geschoben)
        try:
            choice = next(generator)
        finally:
            generator.close()
        if not isinstance(choice, Trumpf):
            raise ValueError(
                f"{type(advisor).__name__} did not return a Trumpf (got {choice!r})."
            )
        return choice

    def _suggest_card(self, state: StatusDict | None) -> Card:
        advisor = self.hint_player
        assert advisor is not None
        advisor.id = self.id
        advisor.cards = list(self.cards)
        generator = advisor.choose_card(state=state)  # type: ignore[arg-type]
        try:
            choice = next(generator)
        finally:
            generator.close()
        if not isinstance(choice, Card):
            raise ValueError(
                f"{type(advisor).__name__} did not return a Card (got {choice!r})."
            )
        return choice

    def choose_trumpf(  # type: ignore[override]
        self, geschoben: bool = False
    ) -> Generator[Trumpf | None, bool, None]:
        """Yield chosen trumpfs until the engine accepts the move."""
        session = self._session
        if session is None:
            self._cli_fallback.cards = self.cards
            yield from self._cli_fallback.choose_trumpf(geschoben=geschoben)  # type: ignore[no-untyped-call]
            return

        player_id = 0 if self.id is None else self.id
        allowed_trumpfs = tuple(
            trumpf
            for trumpf in self.trumpf_list
            if trumpf_allowed(chosen_trumpf=trumpf, geschoben=geschoben)  # type: ignore[no-untyped-call]
        )
        hint_fn = (
            (lambda: self._suggest_trumpf(geschoben))
            if self.hint_player is not None
            else None
        )
        allowed = False
        while not allowed:
            move = session.request_trumpf(
                player_id=player_id,
                hand=tuple(self.cards),
                geschoben=geschoben,
                allowed_trumpfs=allowed_trumpfs,
                hint_fn=hint_fn,
                hint_engine_name=self.hint_engine_name,
            )
            allowed = yield move
            if allowed:
                yield None

    def choose_card(  # type: ignore[override]
        self, state: StatusDict | None = None
    ) -> Generator[Card | None, bool, None]:
        """Yield chosen cards until the engine accepts the move."""
        session = self._session
        if session is None:
            self._cli_fallback.cards = self.cards
            yield from self._cli_fallback.choose_card(state=state)  # type: ignore[no-untyped-call]
            return

        player_id = 0 if self.id is None else self.id
        if state is not None:
            legal_cards = tuple(self.allowed_cards(state))
            raw_table: list[dict[str, object]] = state["table"]  # type: ignore[assignment]
            table = tuple(
                (
                    0 if entry["player_id"] is None else int(str(entry["player_id"])),
                    from_string_to_card(str(entry["card"])),
                )
                for entry in raw_table
            )
            trumpf: Trumpf | None = Trumpf[state["trumpf"]]
        else:
            legal_cards = tuple(self.cards)
            table = ()
            trumpf = None

        hint_fn = (
            (lambda: self._suggest_card(state))
            if self.hint_player is not None
            else None
        )
        allowed = False
        while not allowed:
            move = session.request_card(
                player_id=player_id,
                hand=tuple(self.cards),
                table=table,
                trumpf=trumpf,
                allowed_cards=legal_cards,
                hint_fn=hint_fn,
                hint_engine_name=self.hint_engine_name,
            )
            allowed = yield move
            if allowed:
                yield None
