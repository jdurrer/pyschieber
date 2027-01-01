---
type: task
status: open
description: Diagnose the integrated Tkinter GUI and establish a reliable live and VS Code entrypoint.
---

# GUI Diagnosis

The GUI folder is integrated into master. The package imports, Tkinter window
creation, and headless GUI tests pass, but the live experience is not yet
verified as intended.

## Known entrypoints

- CLI:
  `.venv\Scripts\python.exe -m pyschieber.main --gui --players gui,challenge,rulebased,tree`
- VS Code:
  select `Run PySchieber GUI` in `.vscode/launch.json`
- Direct code:
  `main(["--players", "gui,challenge,rulebased,tree"], gui_enabled=True)`

## Confirmed facts

- Pillow is an optional GUI dependency and is listed in `pyproject.toml`.
- Pillow is installed in the repository `.venv`.
- `main(argv, gui_enabled=None)` supports direct GUI selection.
- A zero-human player list opens omniscient view.
- A `GuiPlayer` opens player view and requires an attached GUI session.
- `run_gui_tournament()` starts `Tournament.play()` on a worker thread.
- Tkinter updates run through `GuiSession.message_queue` and `root.after`.

## Reproduce

1. Use the repository `.venv`.
2. Run:
   `.venv\Scripts\python.exe -m pyschieber.main --gui --players gui,challenge,rulebased,tree`
3. Confirm the window appears.
4. Confirm the human seat is shown in player view.
5. Confirm trumpf and card prompts are accepted.
6. Confirm pause, resume, single-step, close, and hint behavior.
7. Run with no `GuiPlayer` and confirm omniscient view is intentional.

## Known open points

- `TournamentConfig.gui_enabled` currently defaults to true. It conflicts with
  the CLI opt-in behavior and the direct-construction test.
- Human seat and teammate hint setup must be confirmed in real play.
- The default player set has no human seat unless `gui` is passed explicitly.
- The CLI/GUI test suite is stronger than a real-window smoke test.
- Closing the window must stop or detach the worker cleanly.
- Worker errors must remain visible to the GUI and not become silent failures.
- Hint requests should be tested against real RuleBasedPlayer and TreePlayer
  state transitions.
- Replay mode and live mode should share the same card/status rendering contract.

## Intended acceptance

- Window opens through VS Code and direct Python entrypoints.
- One human player is visible in player view.
- AI-only runs use omniscient view.
- Human trumpf and card choices are accepted exactly once.
- Worker errors stop or surface clearly.
- Closing the window leaves no running tournament thread.
- Reopening, replay, pause, resume, step, and hint controls are verified.
