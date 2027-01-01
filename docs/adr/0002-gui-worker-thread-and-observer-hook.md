---
status: accepted
---

# Worker-thread game loop with optional observer hook for the Tkinter GUI

`Tournament.play()` and `Game.play()` drive a synchronous loop over generator-based players, while Tkinter requires `mainloop()` on the main thread and slow bots such as `TreePlayer` would otherwise freeze the UI. We run `Tournament.play()` on a background worker thread, push read-only state snapshots to Tkinter over a thread-safe queue (`root.after`), and attach an optional observer hook to `Tournament` and `Game` (defaulting to `None` so benchmarks and tests stay untouched and 0-human AI-vs-AI live games still emit deal, trumpf, card, trick, game, and tournament events). `GuiPlayer` blocks on a thread-safe prompt/response channel when a GUI session is attached and delegates to `CliPlayer` when run with GUI disabled; at most one `GuiPlayer` is supported per game.

## Considered Options

- **Main-thread state machine**: refactoring `Game.play()` into a step-driven non-blocking state machine was rejected because it alters the core generator contract shared by all bots and tests and risks regressing engine behavior.
- **Player-only callbacks**: routing events solely through `GuiPlayer` was rejected because `Tournament.register_player()` enforces four players and 0-human live watch (`players8` in `pyschieber/main.py`) would have no event source.
- **Fail fast when `GuiPlayer` runs without GUI**: rejected in favor of falling back to `CliPlayer` so `get_players()` setups remain runnable in console mode.
