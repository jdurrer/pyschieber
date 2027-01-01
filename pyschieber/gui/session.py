"""Thread-safe bridge between the worker game loop and the Tkinter GUI."""

from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from pyschieber.gui.models import BoardState, ViewMode

if TYPE_CHECKING:
    from collections.abc import Callable

    from pyschieber.card import Card
    from pyschieber.game import GameEvent
    from pyschieber.trumpf import Trumpf


class _HintRequest:
    """Sentinel sent over the response queue to compute a hint on the worker thread."""


_HINT_REQUEST = _HintRequest()


class GuiClosedError(RuntimeError):
    """Raised on the worker thread when the GUI window is closed."""


@dataclass(frozen=True, slots=True)
class PendingPrompt:
    """Interactive prompt waiting for a human click on the main thread."""

    kind: Literal["trumpf", "card"]
    player_id: int
    hand: tuple[Card, ...]
    table: tuple[tuple[int, Card], ...]
    trumpf: Trumpf | None
    geschoben: bool
    allowed_trumpfs: tuple[Trumpf, ...] = ()
    allowed_cards: tuple[Card, ...] = ()
    hint_available: bool = False
    hint_engine_name: str | None = None


@dataclass(frozen=True, slots=True)
class HintResult:
    """Result of a hint computation requested for the current human turn."""

    engine_name: str
    card: Card | None = None
    trumpf: Trumpf | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class PromptCleared:
    """Notification that the current human prompt has been answered."""


@dataclass(frozen=True, slots=True)
class TournamentFinished:
    """Notification that the background tournament thread completed cleanly."""

    scores: tuple[int, int]
    rounds_played: int


@dataclass(frozen=True, slots=True)
class WorkerError:
    """Notification that the background tournament raised an unexpected error."""

    message: str


GuiMessage = (
    BoardState
    | PendingPrompt
    | HintResult
    | PromptCleared
    | TournamentFinished
    | WorkerError
)


class PacingController:
    """Thread-safe delay, pause/resume, and single-step controller."""

    def __init__(self, delay_ms: int = 400, paused: bool = False) -> None:
        self._cond = threading.Condition()
        self._delay_ms = max(0, delay_ms)
        self._paused = paused
        self._step_credits = 0
        self._stopped = False

    @property
    def delay_ms(self) -> int:
        with self._cond:
            return self._delay_ms

    @property
    def paused(self) -> bool:
        with self._cond:
            return self._paused

    def set_delay_ms(self, delay_ms: int) -> None:
        with self._cond:
            self._delay_ms = max(0, delay_ms)
            self._cond.notify_all()

    def pause(self) -> None:
        with self._cond:
            self._paused = True
            self._cond.notify_all()

    def resume(self) -> None:
        with self._cond:
            self._paused = False
            self._step_credits = 0
            self._cond.notify_all()

    def toggle_pause(self) -> bool:
        with self._cond:
            self._paused = not self._paused
            if not self._paused:
                self._step_credits = 0
            self._cond.notify_all()
            return self._paused

    def step_once(self) -> None:
        with self._cond:
            self._step_credits += 1
            self._cond.notify_all()

    def stop(self) -> None:
        with self._cond:
            self._stopped = True
            self._cond.notify_all()

    def wait(self) -> None:
        """Pause or sleep between automated moves, waking early on control changes."""
        with self._cond:
            if self._stopped:
                raise GuiClosedError("GUI session closed.")
            if self._paused:
                while self._paused and self._step_credits == 0 and not self._stopped:
                    self._cond.wait()
                if self._stopped:
                    raise GuiClosedError("GUI session closed.")
                if self._step_credits > 0:
                    self._step_credits -= 1
                return
            remaining = self._delay_ms / 1000.0
            if remaining > 0:
                self._cond.wait(timeout=remaining)
            if self._stopped:
                raise GuiClosedError("GUI session closed.")


class GuiSession:
    """Connects a background ``Tournament.play()`` thread to the Tkinter main loop."""

    def __init__(
        self,
        *,
        human_seat: int | None = None,
        total_rounds: int | None = None,
        delay_ms: int = 400,
        hint_configured: bool = False,
    ) -> None:
        self.human_seat = human_seat
        self.view_mode: ViewMode = "player" if human_seat is not None else "omniscient"
        self.total_rounds = total_rounds
        self.hint_configured = hint_configured
        self.pacing = PacingController(delay_ms=delay_ms)
        self.message_queue: queue.Queue[GuiMessage] = queue.Queue()
        self._response_queue: queue.Queue[Trumpf | Card | _HintRequest | None] = (
            queue.Queue()
        )
        self._closed = threading.Event()
        self._last_state: BoardState | None = None

    @property
    def closed(self) -> bool:
        return self._closed.is_set()

    def close(self) -> None:
        """Signal the worker thread to stop and unblock any pending human prompt."""
        self._closed.set()
        self.pacing.stop()
        self._response_queue.put(None)

    def submit_trumpf(self, trumpf: Trumpf) -> None:
        """Deliver the human player's trumpf selection from the UI thread."""
        self._response_queue.put(trumpf)

    def submit_card(self, card: Card) -> None:
        """Deliver the human player's card selection from the UI thread."""
        self._response_queue.put(card)

    def request_hint(self) -> None:
        """Ask the worker thread to compute a hint for the active human prompt."""
        self._response_queue.put(_HINT_REQUEST)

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
        """Block the worker thread until the human chooses a trumpf."""
        if self._closed.is_set():
            raise GuiClosedError("GUI session closed.")
        self._drain_stale_responses()
        if self._last_state is not None:
            self.message_queue.put(
                BoardState(
                    mode="live",
                    view_mode=self.view_mode,
                    human_seat=self.human_seat,
                    round_number=self._last_state.round_number,
                    total_rounds=self.total_rounds,
                    stich_number=self._last_state.stich_number,
                    trumpf=None,
                    geschoben=geschoben,
                    players=self._last_state.players,
                    scores=self._last_state.scores,
                    hands=self._last_state.hands,
                    table=(),
                    active_player_id=player_id,
                    status_text=(
                        "Your turn: choose trumpf (partner pushed — Schieben disabled)"
                        if geschoben
                        else "Your turn: choose trumpf or Schieben"
                    ),
                )
            )
        self.message_queue.put(
            PendingPrompt(
                kind="trumpf",
                player_id=player_id,
                hand=hand,
                table=(),
                trumpf=None,
                geschoben=geschoben,
                allowed_trumpfs=allowed_trumpfs,
                hint_available=hint_fn is not None,
                hint_engine_name=hint_engine_name,
            )
        )
        response = self._wait_for_response(
            kind="trumpf",
            allowed=allowed_trumpfs,
            hint_fn=hint_fn,
            hint_engine_name=hint_engine_name,
        )
        self.message_queue.put(PromptCleared())
        return response  # type: ignore[return-value]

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
        """Block the worker thread until the human plays a card."""
        if self._closed.is_set():
            raise GuiClosedError("GUI session closed.")
        self._drain_stale_responses()
        if self._last_state is not None:
            self.message_queue.put(
                BoardState(
                    mode="live",
                    view_mode=self.view_mode,
                    human_seat=self.human_seat,
                    round_number=self._last_state.round_number,
                    total_rounds=self.total_rounds,
                    stich_number=self._last_state.stich_number,
                    trumpf=trumpf,
                    geschoben=self._last_state.geschoben,
                    players=self._last_state.players,
                    scores=self._last_state.scores,
                    hands=self._last_state.hands,
                    table=table,
                    stich_winner_id=self._last_state.stich_winner_id,
                    active_player_id=player_id,
                    status_text="Your turn: click a highlighted card to play",
                )
            )
        self.message_queue.put(
            PendingPrompt(
                kind="card",
                player_id=player_id,
                hand=hand,
                table=table,
                trumpf=trumpf,
                geschoben=self._last_state.geschoben if self._last_state else False,
                allowed_cards=allowed_cards,
                hint_available=hint_fn is not None,
                hint_engine_name=hint_engine_name,
            )
        )
        response = self._wait_for_response(
            kind="card",
            allowed=allowed_cards,
            hint_fn=hint_fn,
            hint_engine_name=hint_engine_name,
        )
        self.message_queue.put(PromptCleared())
        return response  # type: ignore[return-value]

    def on_game_event(self, event: GameEvent) -> None:
        """Observer callback invoked by ``Game`` and ``Tournament``."""
        if self._closed.is_set():
            raise GuiClosedError("GUI session closed.")
        board = self._event_to_board_state(event)
        self._last_state = board
        self.message_queue.put(board)

        if event.kind == "tournament_over":
            self.message_queue.put(
                TournamentFinished(
                    scores=event.scores,
                    rounds_played=event.round_number,
                )
            )
            return

        if event.kind in {"trumpf_chosen", "card_played", "stich_over"}:
            human_acted = (
                self.human_seat is not None and event.last_actor_id == self.human_seat
            )
            if not (human_acted and event.kind in {"trumpf_chosen", "card_played"}):
                self.pacing.wait()

    def _event_to_board_state(self, event: GameEvent) -> BoardState:
        names = dict(event.players)
        round_label = (
            f"Round {event.round_number}/{self.total_rounds}"
            if self.total_rounds
            else f"Round {event.round_number}"
        )
        if event.kind == "game_started":
            status = f"{round_label} | Cards dealt"
        elif event.kind == "trumpf_chosen":
            actor = names.get(event.last_actor_id or -1, "?")
            trumpf_name = event.trumpf.name if event.trumpf else "?"
            status = f"{round_label} | {actor} chose {trumpf_name}"
        elif event.kind == "card_played":
            actor = names.get(event.last_actor_id or -1, "?")
            card_str = str(event.last_card) if event.last_card else ""
            status = f"{round_label} | Trick {event.stich_number + 1}/9 | {actor}: {card_str}"
        elif event.kind == "stich_over":
            winner = names.get(event.stich_winner_id or -1, "?")
            status = f"{round_label} | Trick {event.stich_number + 1}/9 won by {winner}"
        elif event.kind == "game_over":
            status = (
                f"{round_label} complete | "
                f"Team 1: {event.scores[0]} — Team 2: {event.scores[1]}"
            )
        else:
            status = (
                f"Tournament finished ({event.round_number} rounds) | "
                f"Team 1: {event.scores[0]} — Team 2: {event.scores[1]}"
            )

        return BoardState(
            mode="live",
            view_mode=self.view_mode,
            human_seat=self.human_seat,
            round_number=event.round_number,
            total_rounds=self.total_rounds,
            stich_number=event.stich_number
            + (1 if event.kind != "game_started" else 0),
            trumpf=event.trumpf,
            geschoben=event.geschoben,
            players=event.players,
            scores=event.scores,
            hands=event.hands,
            table=event.table,
            stich_winner_id=event.stich_winner_id,
            active_player_id=event.last_actor_id,
            status_text=status,
        )

    def _drain_stale_responses(self) -> None:
        while not self._response_queue.empty():
            try:
                self._response_queue.get_nowait()
            except queue.Empty:
                return

    def _compute_hint(
        self,
        *,
        kind: Literal["trumpf", "card"],
        allowed: tuple[Trumpf, ...] | tuple[Card, ...],
        hint_fn: Callable[[], Trumpf] | Callable[[], Card] | None,
        hint_engine_name: str | None,
    ) -> HintResult:
        engine = hint_engine_name or "Hint"
        if hint_fn is None:
            return HintResult(engine_name=engine, error="No hint engine configured.")
        try:
            suggestion = hint_fn()
        except Exception as exc:
            return HintResult(engine_name=engine, error=f"{engine} failed: {exc}")
        if suggestion not in allowed:
            return HintResult(
                engine_name=engine,
                error=f"{engine} suggested an illegal move: {suggestion}",
            )
        if kind == "trumpf":
            return HintResult(engine_name=engine, trumpf=suggestion)  # type: ignore[arg-type]
        return HintResult(engine_name=engine, card=suggestion)  # type: ignore[arg-type]

    def _wait_for_response(
        self,
        *,
        kind: Literal["trumpf", "card"],
        allowed: tuple[Trumpf, ...] | tuple[Card, ...],
        hint_fn: Callable[[], Trumpf] | Callable[[], Card] | None,
        hint_engine_name: str | None,
    ) -> Trumpf | Card:
        cached_hint: HintResult | None = None
        while not self._closed.is_set():
            item = self._response_queue.get()
            if item is None or self._closed.is_set():
                raise GuiClosedError("GUI session closed.")
            if isinstance(item, _HintRequest):
                if cached_hint is None:
                    cached_hint = self._compute_hint(
                        kind=kind,
                        allowed=allowed,
                        hint_fn=hint_fn,
                        hint_engine_name=hint_engine_name,
                    )
                self.message_queue.put(cached_hint)
                continue
            return item
        raise GuiClosedError("GUI session closed.")
