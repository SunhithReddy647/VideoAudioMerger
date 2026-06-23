"""
Folder Monitor Tab — Premium UI
"""
import os
import logging
import subprocess
import customtkinter as ctk
from gui.theme import (
    BG_CARD, BG_ELEVATED, BG_INPUT, BORDER_SUBTLE,
    ACCENT_PRIMARY, ACCENT_SECONDARY, ACCENT_HOVER,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    SUCCESS, SUCCESS_DIM, ERROR, ERROR_DIM,
    get_font, get_mono_font,
    style_card, create_section_label, create_secondary_button,
    ICON_MONITOR, ICON_FOLDER, ICON_PLAY, ICON_PAUSE, ICON_CHECK,
)


class MonitorTab(ctk.CTkFrame):
    """Premium folder-watch control panel."""

    def __init__(self, parent, config_manager, folder_monitor, queue_manager):
        super().__init__(parent, fg_color="transparent")
        self.config = config_manager
        self.monitor = folder_monitor
        self.queue_mgr = queue_manager

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_status()
        self._build_paths()
        self._build_activity()
        self._poll()

    # ── Status banner ─────────────────────────────────────────────────
    def _build_status(self):
        card = ctk.CTkFrame(self)
        card.grid(row=0, column=0, padx=8, pady=(8, 4), sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)

        left = ctk.CTkFrame(card, fg_color="transparent")
        left.grid(row=0, column=0, padx=18, pady=16, sticky="w")

        ctk.CTkLabel(left, text="Watcher Status",
                     font=get_font(13, "bold"), text_color=TEXT_SECONDARY).pack(side="left")

        self.status_pill = ctk.CTkFrame(left, fg_color=ERROR_DIM, corner_radius=14,
                                        border_width=1, border_color=ERROR)
        self.status_pill.pack(side="left", padx=14)
        self.status_dot = ctk.CTkLabel(self.status_pill, text="●",
                                       font=(None, 10), text_color=ERROR)
        self.status_dot.pack(side="left", padx=(10, 4))
        self.status_text = ctk.CTkLabel(self.status_pill, text="IDLE",
                                        font=get_font(11, "bold"), text_color=ERROR)
        self.status_text.pack(side="left", padx=(0, 12))

        right = ctk.CTkFrame(card, fg_color="transparent")
        right.grid(row=0, column=2, padx=18, pady=16, sticky="e")

        self.start_btn = ctk.CTkButton(
            right, text=f"{ICON_PLAY}  Start", font=get_font(12, "bold"),
            fg_color=SUCCESS_DIM, hover_color="#2E7D32",
            border_width=1, border_color=SUCCESS,
            corner_radius=10, width=120, height=38,
            command=self._start)
        self.start_btn.pack(side="left", padx=4)

        self.stop_btn = ctk.CTkButton(
            right, text=f"{ICON_PAUSE}  Stop", font=get_font(12, "bold"),
            fg_color=ERROR_DIM, hover_color="#C62828",
            border_width=1, border_color=ERROR,
            corner_radius=10, width=120, height=38,
            command=self._stop)
        self.stop_btn.pack(side="left", padx=4)

    # ── Watched paths ─────────────────────────────────────────────────
    def _build_paths(self):
        card = ctk.CTkFrame(self)
        card.grid(row=1, column=0, padx=8, pady=4, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)

        create_section_label(card, "Monitored Directories", ICON_FOLDER).grid(
            row=0, column=0, columnspan=3, padx=18, pady=(14, 8), sticky="w")

        self.path_labels = {}
        dirs = [
            ("Video Input", "video_input_dir"),
            ("Audio Source", "audio_input_dir"),
            ("Output",       "output_dir"),
        ]
        for i, (label, key) in enumerate(dirs, start=1):
            ctk.CTkLabel(card, text=label, font=get_font(11, "bold"),
                         text_color=TEXT_SECONDARY).grid(
                row=i, column=0, padx=18, pady=4, sticky="w")

            plbl = ctk.CTkLabel(card, text="", font=get_mono_font(10),
                                text_color=ACCENT_PRIMARY, anchor="w")
            plbl.grid(row=i, column=1, padx=8, pady=4, sticky="w")
            self.path_labels[key] = plbl

            create_secondary_button(
                card, "Open", lambda k=key: self._open(k), ICON_FOLDER, width=80
            ).grid(row=i, column=2, padx=18, pady=4)

        # Bottom padding row
        ctk.CTkFrame(card, fg_color="transparent", height=8).grid(
            row=len(dirs)+1, column=0, columnspan=3)

    # ── Activity log ──────────────────────────────────────────────────
    def _build_activity(self):
        card = ctk.CTkFrame(self)
        card.grid(row=2, column=0, padx=8, pady=(4, 8), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        style_card(card)

        create_section_label(card, "Auto-Matched Jobs", ICON_CHECK).grid(
            row=0, column=0, padx=18, pady=(14, 6), sticky="w")

        self.activity = ctk.CTkTextbox(
            card, fg_color=BG_INPUT, text_color=TEXT_SECONDARY,
            font=get_mono_font(10), corner_radius=10,
            border_width=1, border_color=BORDER_SUBTLE)
        self.activity.grid(row=1, column=0, padx=18, pady=(4, 16), sticky="nsew")
        self.activity.configure(state="disabled")

    # ── Actions ───────────────────────────────────────────────────────
    def _start(self):
        self.monitor.start()
        self._poll()
        logging.info("Folder monitoring started.")

    def _stop(self):
        self.monitor.stop()
        self._poll()
        logging.info("Folder monitoring stopped.")

    def _open(self, key):
        d = self.config.config[key]
        if os.path.exists(d):
            try: os.startfile(d)
            except Exception: subprocess.Popen(f'explorer "{d}"')

    # ── Polling ───────────────────────────────────────────────────────
    def _poll(self):
        # Path labels
        for key, lbl in self.path_labels.items():
            lbl.configure(text=self.config.config.get(key, ""))

        # Status pill
        if self.monitor.active:
            self.status_pill.configure(fg_color=SUCCESS_DIM, border_color=SUCCESS)
            self.status_dot.configure(text_color=SUCCESS)
            self.status_text.configure(text="WATCHING", text_color=SUCCESS)
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
        else:
            self.status_pill.configure(fg_color=ERROR_DIM, border_color=ERROR)
            self.status_dot.configure(text_color=ERROR)
            self.status_text.configure(text="IDLE", text_color=ERROR)
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")

        # Activity log
        pairs = self.monitor.session_queued_pairs
        self.activity.configure(state="normal")
        self.activity.delete("1.0", "end")

        if not pairs:
            self.activity.insert("end",
                "  No matched jobs yet this session.\n"
                "  Place files in input directories and start monitoring.")
        else:
            self.activity.insert("end", f"  Matched: {len(pairs)} pairs\n")
            self.activity.insert("end", "  " + "─" * 56 + "\n\n")
            for vp, ap in pairs:
                self.activity.insert("end", f"  🎬  {os.path.basename(vp)}\n")
                self.activity.insert("end", f"  🎵  {os.path.basename(ap)}\n")
                for job in self.queue_mgr.get_jobs_list():
                    if job["video_path"] == vp and job["audio_path"] == ap:
                        self.activity.insert("end",
                            f"  ↳  {job['status']}  {job['progress']:.0f}%  {job['speed']}\n")
                        break
                self.activity.insert("end", "\n")

        self.activity.configure(state="disabled")
        self.after(2000, self._poll)
