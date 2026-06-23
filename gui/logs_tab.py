"""
Logs Tab — Premium UI
"""
import os
import subprocess
import customtkinter as ctk
from gui.theme import (
    BG_CARD, BG_INPUT, BORDER_SUBTLE,
    ACCENT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    get_font, get_mono_font,
    style_card, create_section_label, create_secondary_button,
    ICON_LOGS, ICON_FOLDER, ICON_CROSS,
)
from utils.logger import gui_log_queue


class LogsTab(ctk.CTkFrame):
    """Premium live-scrolling application log viewer."""

    def __init__(self, parent, config_manager):
        super().__init__(parent, fg_color="transparent")
        self.config = config_manager

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── Header ────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, padx=8, pady=(8, 4), sticky="ew")

        create_section_label(hdr, "Application Event Log", ICON_LOGS).pack(
            side="left", padx=8)

        create_secondary_button(
            hdr, "Open Folder", self._open_dir, ICON_FOLDER, width=130
        ).pack(side="right", padx=4)

        create_secondary_button(
            hdr, "Clear", self._clear, ICON_CROSS, width=90
        ).pack(side="right", padx=4)

        # ── Log textbox ───────────────────────────────────────────────
        card = ctk.CTkFrame(self)
        card.grid(row=1, column=0, padx=8, pady=(4, 8), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)
        style_card(card)

        self.log_box = ctk.CTkTextbox(
            card,
            font=get_mono_font(11),
            text_color=ACCENT_PRIMARY,
            fg_color=BG_INPUT,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE,
            wrap="word",
        )
        self.log_box.grid(row=0, column=0, padx=14, pady=14, sticky="nsew")
        self.log_box.configure(state="disabled")

        self._poll()

    # ──────────────────────────────────────────────────────────────────
    def _poll(self):
        has_new = False
        self.log_box.configure(state="normal")
        while not gui_log_queue.empty():
            try:
                msg = gui_log_queue.get_nowait()
                self.log_box.insert("end", msg + "\n")
                has_new = True
            except Exception:
                break
        self.log_box.configure(state="disabled")
        if has_new:
            self.log_box.see("end")
        self.after(100, self._poll)

    def _clear(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def _open_dir(self):
        d = self.config.config["logs_dir"]
        if os.path.exists(d):
            try:
                os.startfile(d)
            except Exception:
                subprocess.Popen(f'explorer "{d}"')
