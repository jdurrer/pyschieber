"""Optional Tkinter GUI package for live games and replays."""

from pyschieber.gui.app import JassGuiApp, launch_replay_gui, run_gui_tournament
from pyschieber.gui.assets import ensure_gui_dependencies
from pyschieber.gui.models import (
    BoardState,
    seat_layout,
    validate_gui_players,
    visible_hand,
)
from pyschieber.gui.replay import ReplayTimeline, load_replay_file
from pyschieber.gui.session import GuiClosedError, GuiSession, PacingController

__all__ = [
    "BoardState",
    "GuiClosedError",
    "GuiSession",
    "JassGuiApp",
    "PacingController",
    "ReplayTimeline",
    "ensure_gui_dependencies",
    "launch_replay_gui",
    "load_replay_file",
    "run_gui_tournament",
    "seat_layout",
    "validate_gui_players",
    "visible_hand",
]
