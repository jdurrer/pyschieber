"""Tests for the hardcoded tournament entrypoint in ``pyschieber.main``."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pyschieber.main as main_module
from pyschieber.player.challenge_player.challenge_player import ChallengePlayer
from pyschieber.player.gui_player import GuiPlayer
from pyschieber.player.treePlayer.treePlayer import TreePlayer


def test_get_players_returns_expected_default_lineup() -> None:
    """``get_players()`` returns the four configured players with hint bot."""
    players = main_module.get_players()

    assert len(players) == 4
    assert isinstance(players[0], GuiPlayer)
    assert isinstance(players[0].hint_player, TreePlayer)
    assert isinstance(players[1], ChallengePlayer)
    assert isinstance(players[2], TreePlayer)
    assert isinstance(players[3], ChallengePlayer)
    assert [player.name for player in players] == [
        "Human",
        "ChallengeA",
        "Partner",
        "ChallengeB",
    ]


def test_start_tournament_dispatches_to_gui_when_enabled() -> None:
    """When ``gui_enabled`` is True, ``start_tournament`` launches the GUI runner."""
    fake_players = [MagicMock(name=f"P{i}") for i in range(4)]
    fake_tournament = MagicMock()

    with (
        patch.object(main_module, "gui_enabled", True),
        patch.object(main_module, "get_players", return_value=fake_players),
        patch.object(main_module, "Tournament", return_value=fake_tournament),
        patch("pyschieber.gui.run_gui_tournament") as mock_run_gui,
    ):
        main_module.start_tournament(float("inf"))

    mock_run_gui.assert_called_once_with(
        fake_tournament,
        fake_players,
        rounds=main_module.Spielrunden,
        use_counting_factor=main_module.counting_factor_bool,
        allow_weis=main_module.weisen_bool,
        benchmark_enabled=main_module.benchmark_bool,
        delay_ms=main_module.gui_move_delay_ms,
    )
    fake_tournament.register_player.assert_not_called()
    fake_tournament.play.assert_not_called()


def test_start_tournament_runs_headless_when_gui_disabled() -> None:
    """When ``gui_enabled`` is False, players register and play directly."""
    fake_players = [MagicMock(name=f"P{i}") for i in range(4)]
    fake_tournament = MagicMock()

    with (
        patch.object(main_module, "gui_enabled", False),
        patch.object(main_module, "get_players", return_value=fake_players),
        patch.object(main_module, "Tournament", return_value=fake_tournament),
        patch("pyschieber.gui.run_gui_tournament") as mock_run_gui,
    ):
        main_module.start_tournament(1500.0)

    mock_run_gui.assert_not_called()
    assert fake_tournament.register_player.call_count == 4
    fake_tournament.play.assert_called_once_with(
        use_counting_factor=main_module.counting_factor_bool,
        allow_weis=main_module.weisen_bool,
        rounds=main_module.Spielrunden,
        benchmark_enabled=main_module.benchmark_bool,
    )


def test_main_starts_tournament_with_infinite_point_limit() -> None:
    """``main()`` delegates to ``start_tournament(float('inf'))``."""
    with patch.object(main_module, "start_tournament") as mock_start:
        main_module.main()

    mock_start.assert_called_once_with(float("inf"))
