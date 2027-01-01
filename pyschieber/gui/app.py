"""Tkinter GUI window and runner for PySchieber live games and replays."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import TYPE_CHECKING, Any

from pyschieber.gui.assets import AssetCache, ensure_gui_dependencies
from pyschieber.gui.models import (
    BoardState,
    SeatPosition,
    seat_layout,
    team_label_for_seat,
    validate_gui_players,
    visible_hand,
)
from pyschieber.gui.replay import ReplayTimeline, load_replay_file
from pyschieber.gui.session import (
    GuiClosedError,
    GuiSession,
    HintResult,
    PendingPrompt,
    PromptCleared,
    TournamentFinished,
    WorkerError,
)
from pyschieber.trumpf import Trumpf

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from pyschieber.card import Card
    from pyschieber.tournament import Tournament

TABLE_BG_COLOR = "#1c5a37"
PANEL_BG_COLOR = "#163f28"
HIGHLIGHT_COLOR = "#f0b429"
HINT_COLOR = "#38bdf8"
TEXT_COLOR = "#f4f6f4"
SUBTLE_TEXT_COLOR = "#c7d8cc"
POLL_INTERVAL_MS = 40
HAND_SLOTS = 9


class JassGuiApp:
    """Main Tkinter window supporting Live game and Replay modes."""

    def __init__(
        self,
        root: tk.Tk,
        *,
        session: GuiSession | None = None,
        replay: ReplayTimeline | None = None,
        on_close: Any = None,
    ) -> None:
        self.root = root
        self.assets = AssetCache()
        self.session = session
        self.replay = replay
        self._on_close = on_close
        self._current_board: BoardState | None = None
        self._pending_prompt: PendingPrompt | None = None
        self._current_hint: HintResult | None = None
        self._hint_loading = False
        self._poll_job: str | None = None
        self.hint_button: tk.Button | None = None

        self.root.title("PySchieber")
        self.root.geometry("1280x820")
        self.root.minsize(1040, 720)
        self.root.configure(bg=PANEL_BG_COLOR)
        self.root.protocol("WM_DELETE_WINDOW", self._handle_close)

        self._build_layout()
        if self.replay is not None:
            self._activate_replay_controls()
            self.render_board(self.replay.current_state())
        elif self.session is not None:
            self._activate_live_controls()
            self._schedule_poll()

    def _build_layout(self) -> None:
        # Outer background texture
        self._table_texture = self.assets.background_image(
            "table.jpg", size=(1280, 820)
        )
        self._carpet_texture = self.assets.background_image(
            "jassteppich.jpg", size=(960, 620)
        )

        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        main_frame = tk.Frame(self.root, bg=TABLE_BG_COLOR)
        main_frame.grid(row=0, column=0, sticky="nsew")
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        bg_label = tk.Label(main_frame, image=self._table_texture, borderwidth=0)
        bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        # Green carpet table container
        table = tk.Frame(
            main_frame,
            bg=TABLE_BG_COLOR,
            bd=2,
            relief=tk.RIDGE,
            padx=12,
            pady=10,
        )
        table.grid(row=0, column=0, padx=18, pady=12)

        # Corner badges (fixed-size frames prevent layout jump without
        # clipping images — Tk interprets Label width/height as pixels once
        # an image is attached).
        trumpf_container = tk.Frame(table, bg=TABLE_BG_COLOR, width=108, height=112)
        trumpf_container.grid(row=0, column=0, padx=6, pady=6)
        trumpf_container.pack_propagate(False)
        self.trumpf_label = tk.Label(
            trumpf_container,
            text="TRUMPF\n—",
            bg=PANEL_BG_COLOR,
            fg=TEXT_COLOR,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=6,
            compound=tk.TOP,
            bd=1,
            relief=tk.GROOVE,
        )
        self.trumpf_label.pack(fill=tk.BOTH, expand=True)

        geschoben_container = tk.Frame(table, bg=TABLE_BG_COLOR, width=108, height=112)
        geschoben_container.grid(row=0, column=2, padx=6, pady=6)
        geschoben_container.pack_propagate(False)
        self.geschoben_label = tk.Label(
            geschoben_container,
            text="",
            bg=TABLE_BG_COLOR,
            fg=HIGHLIGHT_COLOR,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=6,
            compound=tk.TOP,
        )
        self.geschoben_label.pack(fill=tk.BOTH, expand=True)

        self.score_team1_label = tk.Label(
            table,
            text="Team 1\n0 pts",
            bg=PANEL_BG_COLOR,
            fg=TEXT_COLOR,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
            bd=1,
            relief=tk.GROOVE,
        )
        self.score_team1_label.grid(row=2, column=0, padx=6, pady=6, sticky="ew")

        self.score_team2_label = tk.Label(
            table,
            text="Team 2\n0 pts",
            bg=PANEL_BG_COLOR,
            fg=TEXT_COLOR,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
            bd=1,
            relief=tk.GROOVE,
        )
        self.score_team2_label.grid(row=2, column=2, padx=6, pady=6, sticky="ew")

        # Hand button grids
        self.hand_buttons: dict[SeatPosition, list[tk.Button]] = {}
        self.name_labels: dict[SeatPosition, tk.Label] = {}
        self.table_cards: dict[SeatPosition, tk.Label] = {}

        top_hand_frame = tk.Frame(table, bg=TABLE_BG_COLOR)
        top_hand_frame.grid(row=0, column=1, pady=(2, 6))
        self.hand_buttons["top"] = self._create_hand_buttons(
            top_hand_frame, "top", horizontal=True
        )

        right_hand_frame = tk.Frame(table, bg=TABLE_BG_COLOR)
        right_hand_frame.grid(row=1, column=2, padx=(8, 2))
        self.hand_buttons["right"] = self._create_hand_buttons(
            right_hand_frame, "right", horizontal=False
        )

        bottom_hand_frame = tk.Frame(table, bg=TABLE_BG_COLOR)
        bottom_hand_frame.grid(row=2, column=1, pady=(6, 2))
        self.hand_buttons["bottom"] = self._create_hand_buttons(
            bottom_hand_frame, "bottom", horizontal=True
        )

        left_hand_frame = tk.Frame(table, bg=TABLE_BG_COLOR)
        left_hand_frame.grid(row=1, column=0, padx=(2, 8))
        self.hand_buttons["left"] = self._create_hand_buttons(
            left_hand_frame, "left", horizontal=False
        )

        # Center trick area
        center = tk.Frame(table, bg=TABLE_BG_COLOR, padx=14, pady=10)
        center.grid(row=1, column=1, padx=8, pady=8)

        self.name_labels["top"] = self._create_name_label(center)
        self.name_labels["top"].grid(row=0, column=1, pady=(0, 4))

        self.name_labels["left"] = self._create_name_label(center)
        self.name_labels["left"].grid(row=1, column=0, padx=(0, 6))

        self.name_labels["right"] = self._create_name_label(center)
        self.name_labels["right"].grid(row=1, column=2, padx=(6, 0))

        self.name_labels["bottom"] = self._create_name_label(center)
        self.name_labels["bottom"].grid(row=2, column=1, pady=(4, 0))

        self.trick_area = tk.Frame(center, bg=TABLE_BG_COLOR, width=280, height=220)
        self.trick_area.grid(row=1, column=1, padx=8, pady=8)

        self.table_cards["top"] = tk.Label(
            self.trick_area, bg=TABLE_BG_COLOR, borderwidth=0
        )
        self.table_cards["top"].grid(row=0, column=1, pady=2)

        self.table_cards["left"] = tk.Label(
            self.trick_area, bg=TABLE_BG_COLOR, borderwidth=0
        )
        self.table_cards["left"].grid(row=1, column=0, padx=2)

        self.winner_label = tk.Label(
            self.trick_area,
            text="",
            bg=TABLE_BG_COLOR,
            fg=HIGHLIGHT_COLOR,
            font=("Segoe UI", 9, "bold"),
            width=12,
        )
        self.winner_label.grid(row=1, column=1)

        self.table_cards["right"] = tk.Label(
            self.trick_area, bg=TABLE_BG_COLOR, borderwidth=0
        )
        self.table_cards["right"].grid(row=1, column=2, padx=2)

        self.table_cards["bottom"] = tk.Label(
            self.trick_area, bg=TABLE_BG_COLOR, borderwidth=0
        )
        self.table_cards["bottom"].grid(row=2, column=1, pady=2)

        # Inline trumpf picker overlay (hidden until human trumpf prompt)
        self.trumpf_overlay = tk.Frame(
            center,
            bg=PANEL_BG_COLOR,
            bd=2,
            relief=tk.RAISED,
            padx=12,
            pady=10,
        )
        self._build_trumpf_picker()

        # Status bar
        self.status_var = tk.StringVar(value="Starting PySchieber...")
        status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg=PANEL_BG_COLOR,
            fg=TEXT_COLOR,
            font=("Segoe UI", 10),
            anchor="w",
            padx=14,
            pady=6,
        )
        status_bar.grid(row=1, column=0, sticky="ew")

        # Bottom controls bar
        self.controls_bar = tk.Frame(self.root, bg="#0f2c1c", padx=12, pady=8)
        self.controls_bar.grid(row=2, column=0, sticky="ew")

    def _create_hand_buttons(
        self,
        parent: tk.Frame,
        position: SeatPosition,
        *,
        horizontal: bool,
    ) -> list[tk.Button]:
        buttons: list[tk.Button] = []
        rotation = 0 if horizontal else 90
        empty_img = self.assets.card_image(
            None, rotation=rotation, scale=0.40, empty=True
        )
        for index in range(HAND_SLOTS):

            def handle_click(pos: SeatPosition = position, idx: int = index) -> None:
                self._on_card_clicked(pos, idx)

            button = tk.Button(
                parent,
                image=empty_img,
                borderwidth=1,
                relief=tk.FLAT,
                highlightthickness=0,
                bg=TABLE_BG_COLOR,
                activebackground=HIGHLIGHT_COLOR,
                command=handle_click,
            )
            if horizontal:
                button.grid(row=0, column=index, padx=1)
            else:
                button.grid(row=index, column=0, pady=1)
            button.configure(state=tk.DISABLED)
            buttons.append(button)
        return buttons

    def _create_name_label(self, parent: tk.Frame) -> tk.Label:
        return tk.Label(
            parent,
            text="",
            bg=PANEL_BG_COLOR,
            fg=TEXT_COLOR,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            bd=1,
            relief=tk.GROOVE,
        )

    def _build_trumpf_picker(self) -> None:
        title = tk.Label(
            self.trumpf_overlay,
            text="Choose Trumpf",
            bg=PANEL_BG_COLOR,
            fg=HIGHLIGHT_COLOR,
            font=("Segoe UI", 11, "bold"),
        )
        title.grid(row=0, column=0, columnspan=4, pady=(0, 8))

        self.trumpf_buttons: dict[Trumpf, tk.Button] = {}
        ordered_trumpfs = [
            Trumpf.ROSE,
            Trumpf.BELL,
            Trumpf.ACORN,
            Trumpf.SHIELD,
            Trumpf.OBE_ABE,
            Trumpf.UNDE_UFE,
            Trumpf.SCHIEBEN,
        ]
        for idx, trumpf in enumerate(ordered_trumpfs):
            row = 1 + (idx // 4)
            col = idx % 4
            icon = self.assets.trumpf_image(trumpf, size=(60, 60))

            def handle_trumpf(choice: Trumpf = trumpf) -> None:
                self._on_trumpf_clicked(choice)

            button = tk.Button(
                self.trumpf_overlay,
                text=trumpf.name,
                image=icon,
                compound=tk.TOP,
                bg="#214f35",
                fg=TEXT_COLOR,
                font=("Segoe UI", 8, "bold"),
                activebackground=HIGHLIGHT_COLOR,
                padx=6,
                pady=4,
                command=handle_trumpf,
            )
            button.grid(row=row, column=col, padx=4, pady=4)
            self.trumpf_buttons[trumpf] = button

    def _clear_controls_bar(self) -> None:
        for child in self.controls_bar.winfo_children():
            child.destroy()

    def _activate_live_controls(self) -> None:
        self._clear_controls_bar()
        assert self.session is not None

        self.pause_button = tk.Button(
            self.controls_bar,
            text="Pause",
            width=10,
            command=self._on_toggle_pause,
        )
        self.pause_button.pack(side=tk.LEFT, padx=4)

        step_button = tk.Button(
            self.controls_bar,
            text="Step",
            width=8,
            command=self._on_step,
        )
        step_button.pack(side=tk.LEFT, padx=4)

        if self.session.hint_configured:
            self.hint_button = tk.Button(
                self.controls_bar,
                text="Hint",
                width=8,
                state=tk.DISABLED,
                command=self._on_request_hint,
            )
            self.hint_button.pack(side=tk.LEFT, padx=4)
        else:
            self.hint_button = None

        delay_label = tk.Label(
            self.controls_bar,
            text="Move delay (ms):",
            bg="#0f2c1c",
            fg=SUBTLE_TEXT_COLOR,
            font=("Segoe UI", 9),
        )
        delay_label.pack(side=tk.LEFT, padx=(16, 4))

        self.delay_var = tk.IntVar(value=self.session.pacing.delay_ms)
        delay_scale = tk.Scale(
            self.controls_bar,
            from_=0,
            to=2000,
            resolution=50,
            orient=tk.HORIZONTAL,
            length=220,
            variable=self.delay_var,
            bg="#0f2c1c",
            fg=TEXT_COLOR,
            troughcolor=PANEL_BG_COLOR,
            highlightthickness=0,
            command=lambda val: self._on_delay_change(int(float(val))),
        )
        delay_scale.pack(side=tk.LEFT, padx=4)

        open_replay_button = tk.Button(
            self.controls_bar,
            text="Open Replay...",
            command=self._on_open_replay,
        )
        open_replay_button.pack(side=tk.RIGHT, padx=4)

    def _activate_replay_controls(self) -> None:
        self._clear_controls_bar()
        buttons = [
            ("<<-", self._on_prev_round),
            ("<-", self._on_prev_card),
        ]
        for label, cmd in buttons:
            tk.Button(self.controls_bar, text=label, width=6, command=cmd).pack(
                side=tk.LEFT, padx=3
            )

        self.round_entry = tk.Entry(self.controls_bar, width=8)
        self.round_entry.pack(side=tk.LEFT, padx=(10, 3))
        tk.Button(
            self.controls_bar, text="Go Round", width=10, command=self._on_goto_round
        ).pack(side=tk.LEFT, padx=3)

        for label, cmd in [
            ("->", self._on_next_card),
            ("->>", self._on_next_round),
        ]:
            tk.Button(self.controls_bar, text=label, width=6, command=cmd).pack(
                side=tk.LEFT, padx=3
            )

        tk.Button(
            self.controls_bar,
            text="Open Replay...",
            command=self._on_open_replay,
        ).pack(side=tk.RIGHT, padx=4)

    def _schedule_poll(self) -> None:
        if self.session is None:
            return
        self._poll_messages()
        self._poll_job = self.root.after(POLL_INTERVAL_MS, self._schedule_poll)

    def _poll_messages(self) -> None:
        if self.session is None:
            return
        message_queue = self.session.message_queue
        while not message_queue.empty():
            try:
                message = message_queue.get_nowait()
            except queue.Empty:
                return
            if isinstance(message, BoardState):
                self.render_board(message)
            elif isinstance(message, PendingPrompt):
                self._show_prompt(message)
            elif isinstance(message, HintResult):
                self._show_hint(message)
            elif isinstance(message, PromptCleared):
                self._clear_prompt()
            elif isinstance(message, TournamentFinished):
                self.status_var.set(
                    f"Tournament finished ({message.rounds_played} rounds) | "
                    f"Team 1: {message.scores[0]} — Team 2: {message.scores[1]}"
                )
            elif isinstance(message, WorkerError):
                self.status_var.set(f"Error: {message.message}")
                messagebox.showerror("PySchieber Error", message.message)

    def _show_prompt(self, prompt: PendingPrompt) -> None:
        self._pending_prompt = prompt
        self._current_hint = None
        self._hint_loading = False
        if self.hint_button is not None:
            self.hint_button.configure(
                state=tk.NORMAL if prompt.hint_available else tk.DISABLED,
                text="Hint",
            )
        if prompt.kind == "trumpf":
            allowed = set(prompt.allowed_trumpfs)
            for trumpf, button in self.trumpf_buttons.items():
                is_allowed = trumpf in allowed
                icon = self.assets.trumpf_image(
                    trumpf, size=(60, 60), dimmed=not is_allowed
                )
                button.configure(
                    image=icon,
                    bg="#214f35",
                    fg=TEXT_COLOR,
                    state=tk.NORMAL if is_allowed else tk.DISABLED,
                )
            self.trumpf_overlay.grid(row=1, column=1)
            self.trumpf_overlay.tkraise()
        else:
            self.trumpf_overlay.grid_forget()
        if self._current_board is not None:
            self.render_board(self._current_board)

    def _show_hint(self, hint: HintResult) -> None:
        self._hint_loading = False
        self._current_hint = hint
        if self.hint_button is not None:
            self.hint_button.configure(
                state=(
                    tk.NORMAL
                    if self._pending_prompt is not None
                    and self._pending_prompt.hint_available
                    else tk.DISABLED
                ),
                text="Hint",
            )
        if hint.error is not None:
            self.status_var.set(f"Hint error: {hint.error}")
            return
        if hint.trumpf is not None:
            for trumpf, button in self.trumpf_buttons.items():
                if trumpf == hint.trumpf:
                    button.configure(bg=HINT_COLOR, fg="#0f2c1c")
                else:
                    button.configure(bg="#214f35", fg=TEXT_COLOR)
            self.status_var.set(f"Hint ({hint.engine_name}): {hint.trumpf.name}")
            return
        if hint.card is not None:
            self.status_var.set(f"Hint ({hint.engine_name}): {hint.card}")
            if self._current_board is not None:
                self.render_board(self._current_board)

    def _clear_prompt(self) -> None:
        self._pending_prompt = None
        self._current_hint = None
        self._hint_loading = False
        if self.hint_button is not None:
            self.hint_button.configure(state=tk.DISABLED, text="Hint")
        for button in self.trumpf_buttons.values():
            button.configure(bg="#214f35", fg=TEXT_COLOR)
        self.trumpf_overlay.grid_forget()
        if self._current_board is not None:
            self.render_board(self._current_board)

    def render_board(self, board: BoardState) -> None:
        """Render a complete ``BoardState`` snapshot onto the Tkinter table."""
        self._current_board = board
        layout = seat_layout(board.human_seat)
        player_names = dict(board.players)
        table_by_seat = dict(board.table)
        allowed_card_set: set[Card] | None = None
        if (
            self._pending_prompt is not None
            and self._pending_prompt.kind == "card"
            and board.human_seat is not None
        ):
            allowed_card_set = set(self._pending_prompt.allowed_cards)

        # Corner trumpf badge
        if board.trumpf is not None:
            trumpf_icon = self.assets.trumpf_image(board.trumpf, size=(72, 72))
            self.trumpf_label.configure(image=trumpf_icon, text=board.trumpf.name)
        else:
            self.trumpf_label.configure(image="", text="TRUMPF\n—")

        # Corner geschoben badge
        if board.geschoben:
            geschoben_icon = self.assets.geschoben_image(size=(72, 72))
            self.geschoben_label.configure(image=geschoben_icon, text="GESCHOBEN")
        else:
            self.geschoben_label.configure(image="", text="")

        # Team scores
        p0 = player_names.get(0, "P0")
        p1 = player_names.get(1, "P1")
        p2 = player_names.get(2, "P2")
        p3 = player_names.get(3, "P3")
        self.score_team1_label.configure(
            text=f"Team 1 ({p0} & {p2})\n{board.scores[0]} pts"
        )
        self.score_team2_label.configure(
            text=f"Team 2 ({p1} & {p3})\n{board.scores[1]} pts"
        )

        # Trick winner label
        if board.stich_winner_id is not None:
            winner_name = player_names.get(board.stich_winner_id, "")
            self.winner_label.configure(text=f"Trick:\n{winner_name}")
        else:
            self.winner_label.configure(text="")

        # Seats, hands, and center table cards
        for position, seat_id in layout.items():
            name = player_names.get(seat_id, f"Player {seat_id}")
            is_active = board.active_player_id == seat_id
            you_tag = " (You)" if board.human_seat == seat_id else ""
            self.name_labels[position].configure(
                text=f"{name}{you_tag}\nSeat {seat_id} · {team_label_for_seat(seat_id)}",
                bg=HIGHLIGHT_COLOR if is_active else PANEL_BG_COLOR,
                fg="#102016" if is_active else TEXT_COLOR,
            )

            horizontal = position in {"top", "bottom"}
            rotation = 0 if horizontal else 90
            hand = visible_hand(board.hands, seat_id, board.view_mode, board.human_seat)
            is_human_card_turn = (
                allowed_card_set is not None and board.human_seat == seat_id
            )

            hinted_card = (
                self._current_hint.card
                if self._current_hint is not None
                and self._current_hint.error is None
                and is_human_card_turn
                else None
            )

            for slot_idx, button in enumerate(self.hand_buttons[position]):
                if slot_idx < len(hand):
                    card = hand[slot_idx]
                    dimmed = bool(
                        is_human_card_turn
                        and card is not None
                        and allowed_card_set is not None
                        and card not in allowed_card_set
                    )
                    img = self.assets.card_image(
                        card,
                        rotation=rotation,
                        scale=0.40,
                        dimmed=dimmed,
                    )
                    clickable = bool(
                        is_human_card_turn
                        and card is not None
                        and allowed_card_set is not None
                        and card in allowed_card_set
                    )
                    is_hinted = bool(
                        clickable and hinted_card is not None and card == hinted_card
                    )
                    button.configure(
                        image=img,
                        state=tk.NORMAL if clickable else tk.DISABLED,
                        relief=tk.SOLID
                        if is_hinted
                        else (tk.RAISED if clickable else tk.FLAT),
                        bd=3 if is_hinted else (2 if clickable else 0),
                        bg=HINT_COLOR
                        if is_hinted
                        else (HIGHLIGHT_COLOR if clickable else TABLE_BG_COLOR),
                        activebackground=HINT_COLOR if is_hinted else HIGHLIGHT_COLOR,
                    )
                else:
                    empty_img = self.assets.card_image(
                        None,
                        rotation=rotation,
                        scale=0.40,
                        empty=True,
                    )
                    button.configure(
                        image=empty_img,
                        state=tk.DISABLED,
                        relief=tk.FLAT,
                        bd=0,
                        bg=TABLE_BG_COLOR,
                    )

            played_card = table_by_seat.get(seat_id)
            if played_card is not None:
                center_img = self.assets.card_image(
                    played_card,
                    rotation=rotation,
                    scale=0.46,
                )
            else:
                center_img = self.assets.card_image(
                    None,
                    rotation=rotation,
                    scale=0.46,
                    empty=True,
                )
            self.table_cards[position].configure(image=center_img)

        if board.status_text:
            self.status_var.set(board.status_text)

    def _on_card_clicked(self, position: SeatPosition, slot_index: int) -> None:
        if (
            self.session is None
            or self._pending_prompt is None
            or self._pending_prompt.kind != "card"
            or self._current_board is None
        ):
            return
        layout = seat_layout(self._current_board.human_seat)
        seat_id = layout[position]
        if seat_id != self._pending_prompt.player_id:
            return
        board = self._current_board
        hand = visible_hand(board.hands, seat_id, board.view_mode, board.human_seat)
        if slot_index >= len(hand):
            return
        chosen = hand[slot_index]
        if chosen is None:
            return
        if chosen in self._pending_prompt.allowed_cards:
            self.session.submit_card(chosen)

    def _on_trumpf_clicked(self, trumpf: Trumpf) -> None:
        if (
            self.session is None
            or self._pending_prompt is None
            or self._pending_prompt.kind != "trumpf"
        ):
            return
        if trumpf in self._pending_prompt.allowed_trumpfs:
            self.session.submit_trumpf(trumpf)

    def _on_toggle_pause(self) -> None:
        if self.session is None:
            return
        paused = self.session.pacing.toggle_pause()
        self.pause_button.configure(text="Resume" if paused else "Pause")

    def _on_step(self) -> None:
        if self.session is None:
            return
        if not self.session.pacing.paused:
            self.session.pacing.pause()
            self.pause_button.configure(text="Resume")
        self.session.pacing.step_once()

    def _on_request_hint(self) -> None:
        if (
            self.session is None
            or self._pending_prompt is None
            or not self._pending_prompt.hint_available
            or self._hint_loading
        ):
            return
        if self._current_hint is not None:
            self._show_hint(self._current_hint)
            return
        self._hint_loading = True
        if self.hint_button is not None:
            self.hint_button.configure(state=tk.DISABLED, text="...")
        engine = self._pending_prompt.hint_engine_name or "Hint"
        self.status_var.set(f"Computing hint ({engine})...")
        self.session.request_hint()

    def _on_delay_change(self, delay_ms: int) -> None:
        if self.session is not None:
            self.session.pacing.set_delay_ms(delay_ms)

    def _on_open_replay(self) -> None:
        filepath = filedialog.askopenfilename(
            title="Open games.pickle replay",
            filetypes=[("Pickle files", "*.pickle *.pkl"), ("All files", "*.*")],
        )
        if not filepath:
            return
        try:
            timeline = load_replay_file(filepath)
        except Exception as exc:
            messagebox.showerror("Replay Load Error", f"Could not load replay:\n{exc}")
            return
        if self.session is not None:
            self.session.close()
            self.session = None
        if self._poll_job is not None:
            self.root.after_cancel(self._poll_job)
            self._poll_job = None
        self._pending_prompt = None
        self.trumpf_overlay.grid_forget()
        self.replay = timeline
        self._activate_replay_controls()
        self.render_board(timeline.current_state())

    def _on_next_card(self) -> None:
        if self.replay is not None:
            self.render_board(self.replay.next_card())

    def _on_prev_card(self) -> None:
        if self.replay is not None:
            self.render_board(self.replay.prev_card())

    def _on_next_round(self) -> None:
        if self.replay is not None:
            self.render_board(self.replay.next_round())

    def _on_prev_round(self) -> None:
        if self.replay is not None:
            self.render_board(self.replay.prev_round())

    def _on_goto_round(self) -> None:
        if self.replay is None:
            return
        raw = self.round_entry.get().strip()
        try:
            round_number = int(raw)
        except ValueError:
            messagebox.showwarning(
                "Invalid round", "Please enter a 1-based round number."
            )
            return
        self.render_board(self.replay.goto_round(round_number - 1))

    def _handle_close(self) -> None:
        if self._poll_job is not None:
            self.root.after_cancel(self._poll_job)
            self._poll_job = None
        if self.session is not None:
            self.session.close()
        if self._on_close is not None:
            self._on_close()
        self.root.destroy()


def run_gui_tournament(
    tournament: Tournament,
    players: Sequence[Any],
    *,
    rounds: int = 0,
    use_counting_factor: bool = True,
    allow_weis: bool = False,
    benchmark_enabled: bool = False,
    delay_ms: int = 400,
) -> None:
    """Launch a live PySchieber tournament in the Tkinter GUI."""
    ensure_gui_dependencies()
    gui_player = validate_gui_players(players)

    for player in players:
        tournament.register_player(player)

    human_seat = gui_player.id if gui_player is not None else None
    session = GuiSession(
        human_seat=human_seat,
        total_rounds=rounds if rounds > 0 else None,
        delay_ms=delay_ms,
        hint_configured=gui_player is not None and gui_player.hint_player is not None,
    )
    if gui_player is not None:
        gui_player.attach_session(session)

    def worker() -> None:
        try:
            tournament.play(
                rounds=rounds,
                use_counting_factor=use_counting_factor,
                allow_weis=allow_weis,
                benchmark_enabled=benchmark_enabled,
                observer=session.on_game_event,
            )
        except GuiClosedError:
            return
        except Exception as exc:
            session.message_queue.put(WorkerError(message=str(exc)))
        finally:
            if gui_player is not None:
                gui_player.detach_session()

    thread = threading.Thread(target=worker, daemon=True, name="pyschieber-game-loop")
    root = tk.Tk()
    JassGuiApp(root, session=session, on_close=session.close)
    thread.start()
    try:
        root.mainloop()
    finally:
        session.close()
        if gui_player is not None:
            gui_player.detach_session()


def launch_replay_gui(filepath: str | Path | None = None) -> None:
    """Open the Tkinter GUI directly in Replay mode."""
    ensure_gui_dependencies()
    root = tk.Tk()
    if filepath is None:
        selected = filedialog.askopenfilename(
            title="Open games.pickle replay",
            filetypes=[("Pickle files", "*.pickle *.pkl"), ("All files", "*.*")],
        )
        if not selected:
            root.destroy()
            return
        filepath = selected
    timeline = load_replay_file(filepath)
    JassGuiApp(root, replay=timeline)
    root.mainloop()
