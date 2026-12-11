"""Backward-compatible import for the misspelled historical CLI player module."""

from pyschieber.player.cli_player import CliPlayer, move_allowed

__all__ = ["CliPlayer", "move_allowed"]
