"""Headless unit and integration tests for GUI hooks, player, models, replay, and session."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, ClassVar
from unittest.mock import patch

import pytest

from pyschieber.card import Card
from pyschieber.deck import Deck
from pyschieber.game import Game, GameEvent
from pyschieber.gui.assets import ASSETS_DIR, card_asset_name
from pyschieber.gui.models import (
    seat_layout,
    validate_gui_players,
    visible_hand,
)
from pyschieber.gui.replay import ReplayTimeline, load_replay_file
from pyschieber.gui.session import (
    GuiClosedError,
    GuiSession,
    HintResult,
    PacingController,
    PendingPrompt,
    TournamentFinished,
)
from pyschieber.player.greedy_player.greedy_player import GreedyPlayer
from pyschieber.player.gui_player import GuiPlayer
from pyschieber.player.random_player import RandomPlayer
from pyschieber.player.rulebased_player.rulebased_player import RuleBasedPlayer
from pyschieber.suit import Suit
from pyschieber.team import Team
from pyschieber.tournament import Tournament
from pyschieber.trumpf import Trumpf

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from pyschieber.trumpf import Trumpf as TrumpfType


class FakeInputSession:
    """Minimal GuiInputSession stub returning scripted responses."""

    def __init__(
        self,
        trumpfs: list[TrumpfType] | None = None,
        cards: list[Card] | None = None,
    ) -> None:
        self.trumpfs = list(trumpfs or [])
        self.cards = list(cards or [])
        self.received_allowed_trumpfs: list[tuple[TrumpfType, ...]] = []
        self.received_allowed_cards: list[tuple[Card, ...]] = []

    def request_trumpf(
        self,
        *,
        player_id: int,
        hand: tuple[Card, ...],
        geschoben: bool,
        allowed_trumpfs: tuple[TrumpfType, ...],
        hint_fn: object = None,
        hint_engine_name: str | None = None,
    ) -> TrumpfType:
        del player_id, hand, geschoben, hint_fn, hint_engine_name
        self.received_allowed_trumpfs.append(allowed_trumpfs)
        return self.trumpfs.pop(0)

    def request_card(
        self,
        *,
        player_id: int,
        hand: tuple[Card, ...],
        table: tuple[tuple[int, Card], ...],
        trumpf: TrumpfType | None,
        allowed_cards: tuple[Card, ...],
        hint_fn: object = None,
        hint_engine_name: str | None = None,
    ) -> Card:
        del player_id, hand, table, trumpf, hint_fn, hint_engine_name
        self.received_allowed_cards.append(allowed_cards)
        return self.cards.pop(0)


class PushFirstTrumpfPlayer(RandomPlayer):
    """Player that pushes (SCHIEBEN) when allowed."""

    def choose_trumpf(  # type: ignore[override]
        self, geschoben: bool = False
    ) -> Generator[TrumpfType | None, bool, None]:
        allowed: bool | None = False
        while not allowed:
            choice = Trumpf.ROSE if geschoben else Trumpf.SCHIEBEN
            allowed = yield choice
            if allowed:
                yield None


def test_game_observer_emits_full_lifecycle_events() -> None:
    events: list[GameEvent] = []
    players = [RandomPlayer(name=f"P{i}") for i in range(4)]
    players[0] = PushFirstTrumpfPlayer(name="P0")
    for idx, player in enumerate(players):
        player.id = idx
    teams = [
        Team(players=[players[0], players[2]]),  # type: ignore[list-item]
        Team(players=[players[1], players[3]]),  # type: ignore[list-item]
    ]
    game = Game(teams=teams, point_limit=1500)
    game.play(start_player_index=0, whole_rounds=True, observer=events.append)

    kinds = [event.kind for event in events]
    assert kinds[0] == "game_started"
    assert kinds.count("trumpf_chosen") == 2
    assert events[1].trumpf == Trumpf.SCHIEBEN
    assert events[1].geschoben is True
    assert events[2].trumpf != Trumpf.SCHIEBEN
    assert kinds.count("card_played") == 36
    assert kinds.count("stich_over") == 9
    assert kinds[-1] == "game_over"


def test_tournament_observer_emits_tournament_over_after_save(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    events: list[GameEvent] = []
    pickle_existed_on_finish = False

    def observer(event: GameEvent) -> None:
        nonlocal pickle_existed_on_finish
        events.append(event)
        if event.kind == "tournament_over":
            pickle_existed_on_finish = (tmp_path / "games.pickle").exists()

    tournament = Tournament(point_limit=1500)
    for i in range(4):
        tournament.register_player(RandomPlayer(name=f"Bot{i}"))  # type: ignore[arg-type]
    tournament.play(rounds=1, observer=observer)

    assert events[-1].kind == "tournament_over"
    assert pickle_existed_on_finish is True


def test_validate_gui_players_accepts_zero_or_one_and_rejects_multiple() -> None:
    bots = [RandomPlayer(name=f"B{i}") for i in range(4)]
    assert validate_gui_players(bots) is None

    human = GuiPlayer(name="Human")
    assert validate_gui_players([human, *bots[:3]]) is human

    with pytest.raises(ValueError, match="At most one GuiPlayer"):
        validate_gui_players([GuiPlayer("A"), GuiPlayer("B"), *bots[:2]])


def test_seat_layout_and_visible_hand_respect_view_mode() -> None:
    assert seat_layout(None) == {"top": 0, "right": 1, "bottom": 2, "left": 3}
    assert seat_layout(0) == {"bottom": 0, "left": 1, "top": 2, "right": 3}
    assert seat_layout(2) == {"bottom": 2, "left": 3, "top": 0, "right": 1}

    hands = (
        (Card(Suit.ROSE, 6),),
        (Card(Suit.BELL, 7),),
        (Card(Suit.ACORN, 8),),
        (Card(Suit.SHIELD, 9),),
    )
    assert visible_hand(hands, 0, "player", human_seat=0) == hands[0]
    assert visible_hand(hands, 1, "player", human_seat=0) == (None,)
    assert visible_hand(hands, 2, "player", human_seat=0) == (None,)
    assert visible_hand(hands, 3, "player", human_seat=0) == (None,)
    assert visible_hand(hands, 2, "omniscient", human_seat=None) == hands[2]


def test_gui_player_uses_session_and_filters_schieben_when_geschoben() -> None:
    player = GuiPlayer(name="Human")
    player.id = 2
    card = Card(Suit.BELL, 10)
    player.cards = [card]
    session = FakeInputSession(trumpfs=[Trumpf.BELL], cards=[card])
    player.attach_session(session)

    trumpf_gen = player.choose_trumpf(geschoben=True)
    chosen_trumpf = next(trumpf_gen)
    assert chosen_trumpf == Trumpf.BELL
    assert Trumpf.SCHIEBEN not in session.received_allowed_trumpfs[0]
    assert trumpf_gen.send(True) is None

    card_gen = player.choose_card(state=None)
    chosen_card = next(card_gen)
    assert chosen_card == card
    assert session.received_allowed_cards[0] == (card,)
    assert card_gen.send(True) is None


def test_gui_player_falls_back_to_cli_when_detached() -> None:
    player = GuiPlayer(name="Human")
    player.cards = [Card(Suit.ROSE, 6)]

    with patch.object(
        player._cli_fallback,
        "choose_card",
        return_value=iter([Card(Suit.ROSE, 6), None]),
    ) as mock_cli:
        gen = player.choose_card(state=None)
        assert next(gen) == Card(Suit.ROSE, 6)
        assert next(gen) is None
        mock_cli.assert_called_once_with(state=None)


def test_pacing_controller_pause_step_resume_and_stop() -> None:
    pacing = PacingController(delay_ms=0, paused=True)
    entered = threading.Event()
    finished = threading.Event()

    def waiter() -> None:
        entered.set()
        pacing.wait()
        finished.set()

    thread = threading.Thread(target=waiter)
    thread.start()
    assert entered.wait(timeout=1.0)
    assert not finished.wait(timeout=0.05)

    pacing.step_once()
    assert finished.wait(timeout=1.0)
    thread.join(timeout=1.0)

    pacing.stop()
    with pytest.raises(GuiClosedError):
        pacing.wait()


def test_replay_timeline_navigates_dataclass_games_and_rejects_legacy_tuples(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    tournament = Tournament(point_limit=1500)
    for i in range(4):
        tournament.register_player(RandomPlayer(name=f"R{i}"))  # type: ignore[arg-type]
    tournament.play(rounds=2)

    timeline = load_replay_file(tmp_path / "games.pickle")
    assert len(timeline) == 2

    start = timeline.current_state()
    assert start.round_number == 1
    assert start.stich_number == 1
    assert start.card_count == 0
    assert start.view_mode == "omniscient"

    step1 = timeline.next_card()
    assert step1.card_count == 1
    assert len(step1.table) == 1

    back = timeline.prev_card()
    assert back.card_count == 0
    assert len(back.table) == 0

    round2 = timeline.next_round()
    assert round2.round_number == 2
    assert timeline.goto_round(99).round_number == 2
    assert timeline.prev_round().round_number == 1

    class BadGame:
        stiche: ClassVar[list[tuple[str, list[object]]]] = [("legacy", [])]

    with pytest.raises(ValueError, match="dataclass Stich"):
        ReplayTimeline([BadGame()])  # type: ignore[list-item]


def test_gui_session_runs_live_human_game_on_worker_thread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    human = GuiPlayer(name="Human")
    players = [
        human,
        RandomPlayer(name="Bot1"),
        RandomPlayer(name="Bot2"),
        RandomPlayer(name="Bot3"),
    ]
    tournament = Tournament(point_limit=1500)
    for player in players:
        tournament.register_player(player)  # type: ignore[arg-type]

    session = GuiSession(human_seat=0, total_rounds=1, delay_ms=0)
    human.attach_session(session)
    errors: list[Exception] = []

    def worker() -> None:
        try:
            tournament.play(rounds=1, observer=session.on_game_event)
        except Exception as exc:
            errors.append(exc)
            session.close()

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    finished = False
    while not finished:
        message = session.message_queue.get(timeout=5.0)
        if isinstance(message, PendingPrompt):
            if message.kind == "trumpf":
                session.submit_trumpf(message.allowed_trumpfs[0])
            else:
                session.submit_card(message.allowed_cards[0])
        elif isinstance(message, TournamentFinished):
            finished = True
        assert not errors, f"Worker failed: {errors}"

    thread.join(timeout=2.0)
    human.detach_session()
    assert not thread.is_alive()
    assert errors == []
    assert (tmp_path / "games.pickle").exists()


def test_all_card_and_trumpf_assets_exist() -> None:
    deck = Deck()
    for card in deck.cards:
        stem = card_asset_name(card)
        assert (ASSETS_DIR / "cards" / f"{stem}.gif").is_file(), f"Missing {stem}.gif"

    assert (ASSETS_DIR / "cards" / f"{card_asset_name(None)}.gif").is_file()
    assert (ASSETS_DIR / "cards" / f"{card_asset_name(None, empty=True)}.gif").is_file()
    assert (ASSETS_DIR / "table.jpg").is_file()
    assert (ASSETS_DIR / "jassteppich.jpg").is_file()
    assert (ASSETS_DIR / "geschoben.jpg").is_file()
    for trumpf in Trumpf:
        expected = (
            "geschoben.jpg" if trumpf == Trumpf.SCHIEBEN else f"{trumpf.name}.jpg"
        )
        assert (ASSETS_DIR / expected).is_file(), f"Missing {expected}"


def test_validate_gui_players_rejects_shared_hint_player() -> None:
    shared_bot = GreedyPlayer(name="Bot")
    human = GuiPlayer(name="Human", hint_player=shared_bot)
    with pytest.raises(ValueError, match="separate instance"):
        validate_gui_players(
            [human, shared_bot, RandomPlayer("B2"), RandomPlayer("B3")]
        )


def test_gui_player_mirrors_lifecycle_to_hint_player_and_strips_on_pickle() -> None:
    advisor = RuleBasedPlayer(name="Hint")
    human = GuiPlayer(name="Human", hint_player=advisor)
    human.id = 1
    deck = Deck()

    for card in deck.cards[:9]:
        human.set_card(card)
    assert advisor.id == 1
    assert len(advisor.cards) == 9
    assert hasattr(advisor, "strategy")

    # Simulate Tournament.reset() clearing GuiPlayer.cards directly for round 2.
    human.cards = []
    human.set_card(deck.cards[9])
    assert len(advisor.cards) == 1

    state = human.__getstate__()
    assert state["_session"] is None
    assert state["hint_player"] is None


def test_gui_session_caches_hint_and_reports_errors_and_illegal_moves() -> None:
    card_a = Card(Suit.ROSE, 6)
    card_b = Card(Suit.BELL, 7)
    calls = 0

    def counting_hint() -> Card:
        nonlocal calls
        calls += 1
        return card_a

    session = GuiSession(human_seat=0, total_rounds=1, delay_ms=0, hint_configured=True)
    result_box: list[Card] = []

    def worker() -> None:
        result_box.append(
            session.request_card(
                player_id=0,
                hand=(card_a,),
                table=(),
                trumpf=Trumpf.ROSE,
                allowed_cards=(card_a,),
                hint_fn=counting_hint,
                hint_engine_name="GreedyPlayer",
            )
        )

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    prompt = session.message_queue.get(timeout=2.0)
    assert isinstance(prompt, PendingPrompt)
    assert prompt.hint_available is True

    session.request_hint()
    first_hint = session.message_queue.get(timeout=2.0)
    assert first_hint == HintResult(engine_name="GreedyPlayer", card=card_a)

    session.request_hint()
    second_hint = session.message_queue.get(timeout=2.0)
    assert second_hint == first_hint
    assert calls == 1

    session.submit_card(card_a)
    thread.join(timeout=2.0)
    assert result_box == [card_a]

    # Illegal move & exception error reporting
    err_session = GuiSession(
        human_seat=0, total_rounds=1, delay_ms=0, hint_configured=True
    )
    illegal = err_session._compute_hint(
        kind="card",
        allowed=(card_a,),
        hint_fn=lambda: card_b,
        hint_engine_name="BadBot",
    )
    assert illegal.error is not None
    assert "illegal move" in illegal.error

    def boom() -> Card:
        raise RuntimeError("strategy failed")

    failed = err_session._compute_hint(
        kind="card",
        allowed=(card_a,),
        hint_fn=boom,
        hint_engine_name="BrokenBot",
    )
    assert failed.error == "BrokenBot failed: strategy failed"


def test_gui_session_serves_stateful_hint_player_for_trumpf_and_cards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    advisor = GreedyPlayer(name="Hint")
    human = GuiPlayer(name="Human", hint_player=advisor)
    players = [
        human,
        RandomPlayer(name="Bot1"),
        RandomPlayer(name="Bot2"),
        RandomPlayer(name="Bot3"),
    ]
    tournament = Tournament(point_limit=1500)
    for player in players:
        tournament.register_player(player)  # type: ignore[arg-type]

    session = GuiSession(human_seat=0, total_rounds=1, delay_ms=0, hint_configured=True)
    human.attach_session(session)
    errors: list[Exception] = []
    hints_received: list[HintResult] = []

    def worker() -> None:
        try:
            tournament.play(rounds=1, observer=session.on_game_event)
        except Exception as exc:
            errors.append(exc)
            session.close()

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    finished = False
    awaiting_hint = False
    pending: PendingPrompt | None = None
    while not finished:
        message = session.message_queue.get(timeout=5.0)
        if isinstance(message, PendingPrompt):
            assert message.hint_available is True
            assert message.hint_engine_name == "GreedyPlayer"
            pending = message
            awaiting_hint = True
            session.request_hint()
        elif isinstance(message, HintResult):
            assert message.error is None
            hints_received.append(message)
            assert awaiting_hint and pending is not None
            awaiting_hint = False
            if pending.kind == "trumpf":
                assert message.trumpf in pending.allowed_trumpfs
                session.submit_trumpf(message.trumpf)
            else:
                assert message.card in pending.allowed_cards
                session.submit_card(message.card)
        elif isinstance(message, TournamentFinished):
            finished = True
        assert not errors, f"Worker failed: {errors}"

    thread.join(timeout=2.0)
    human.detach_session()
    assert not thread.is_alive()
    assert errors == []
    assert any(hint.trumpf is not None for hint in hints_received)
    assert sum(1 for hint in hints_received if hint.card is not None) == 9
    assert (tmp_path / "games.pickle").exists()
