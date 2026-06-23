import os
import sys
import logging
import threading
import subprocess
import customtkinter as ctk
from PIL import Image, ImageDraw
from tkinter import messagebox

try:
    import pystray
    from pystray import MenuItem as item
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False
    logging.warning("pystray is not installed. System tray features will be disabled.")

from gui.theme import (
    BG_ROOT, BG_DARK, BG_CARD, BG_ELEVATED, BORDER_SUBTLE,
    ACCENT_PRIMARY, ACCENT_SECONDARY, ACCENT_HOVER, ACCENT_GLOW,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    SUCCESS, ERROR, get_font, get_mono_font,
    ICON_VIDEO, ICON_AUDIO, ICON_MERGE, ICON_QUEUE, ICON_MONITOR,
    ICON_SETTINGS, ICON_LOGS,
)
from gui.single_tab import SingleTab, DND_AVAILABLE
from gui.batch_tab import BatchTab
from gui.monitor_tab import MonitorTab
from gui.logs_tab import LogsTab
from gui.settings_tab import SettingsTab


class VideoAudioMergerApp(ctk.CTk):
    """Main application container with premium dark UI."""

    def __init__(self, config_manager, ffmpeg_runner, queue_manager, folder_monitor):
        super().__init__()

        self.config = config_manager
        self.runner = ffmpeg_runner
        self.queue_mgr = queue_manager
        self.monitor = folder_monitor

        # ── Window ────────────────────────────────────────────────────
        self.title("Video Audio Merger")
        self.geometry("1100x760")
        self.minsize(960, 680)
        self.configure(fg_color=BG_ROOT)

        theme = self.config.config.get("theme", "dark")
        ctk.set_appearance_mode(theme)
        ctk.set_default_color_theme("blue")

        # ── DnD bootstrap ─────────────────────────────────────────────
        if DND_AVAILABLE:
            try:
                from tkinterdnd2 import TkinterDnD
                self.TkdndVersion = TkinterDnD._require(self)
                logging.info("TkinterDnD libraries loaded.")
            except Exception as e:
                logging.warning(f"TkinterDnD unavailable: {e}")

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Tray state
        self.tray_icon = None
        self.tray_thread = None
        self.exiting = False

        # ── Build UI ──────────────────────────────────────────────────
        self._build_header()
        self._build_tabs()

        if self.config.config.get("auto_start_monitoring", False):
            self.monitor.start()

    # ──────────────────────────────────────────────────────────────────
    #  Header
    # ──────────────────────────────────────────────────────────────────
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=BG_DARK, height=70, corner_radius=0,
                              border_width=0)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        # Left — branding
        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.pack(side="left", padx=24, pady=8)

        icon_lbl = ctk.CTkLabel(brand, text="⚡", font=(None, 28), text_color=ACCENT_PRIMARY)
        icon_lbl.pack(side="left", padx=(0, 12))

        text_box = ctk.CTkFrame(brand, fg_color="transparent")
        text_box.pack(side="left")
        ctk.CTkLabel(text_box, text="VIDEO  AUDIO  MERGER",
                     font=get_font(18, "bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        ctk.CTkLabel(text_box, text="Stream Copy  ·  Sync Alignment  ·  Batch Processing",
                     font=get_font(10), text_color=TEXT_DIM).pack(anchor="w")

        # Right — status pill
        pill = ctk.CTkFrame(header, fg_color=BG_ELEVATED, corner_radius=20,
                            border_width=1, border_color=BORDER_SUBTLE)
        pill.pack(side="right", padx=24, pady=18)

        self.status_dot = ctk.CTkLabel(pill, text="●", font=(None, 10),
                                       text_color=SUCCESS)
        self.status_dot.pack(side="left", padx=(14, 6))

        self.status_bar_lbl = ctk.CTkLabel(pill, text="Backend Ready",
                                           font=get_font(11), text_color=TEXT_SECONDARY)
        self.status_bar_lbl.pack(side="left", padx=(0, 14))

        # Separator line
        sep = ctk.CTkFrame(self, fg_color=BORDER_SUBTLE, height=1, corner_radius=0)
        sep.pack(fill="x")

    # ──────────────────────────────────────────────────────────────────
    #  Tabs
    # ──────────────────────────────────────────────────────────────────
    def _build_tabs(self):
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=BG_ROOT,
            segmented_button_fg_color=BG_DARK,
            segmented_button_selected_color=ACCENT_SECONDARY,
            segmented_button_selected_hover_color=ACCENT_HOVER,
            segmented_button_unselected_color=BG_ELEVATED,
            segmented_button_unselected_hover_color=BG_CARD,
            corner_radius=14,
            border_width=0,
        )
        self.tabview.pack(fill="both", expand=True, padx=18, pady=(8, 18))

        tab_defs = [
            (f"{ICON_MERGE} Single Merge",  "single"),
            (f"{ICON_QUEUE} Batch Queue",    "batch"),
            (f"{ICON_MONITOR} Folder Watch", "monitor"),
            (f"{ICON_SETTINGS} Settings",    "settings"),
            (f"{ICON_LOGS} Logs",            "logs"),
        ]
        for label, _ in tab_defs:
            self.tabview.add(label)

        names = [l for l, _ in tab_defs]

        self.single_tab = SingleTab(self.tabview.tab(names[0]),
                                    self.config, self.runner, self.queue_mgr)
        self.single_tab.pack(fill="both", expand=True)

        self.batch_tab = BatchTab(self.tabview.tab(names[1]), self.queue_mgr)
        self.batch_tab.pack(fill="both", expand=True)

        self.monitor_tab = MonitorTab(self.tabview.tab(names[2]),
                                      self.config, self.monitor, self.queue_mgr)
        self.monitor_tab.pack(fill="both", expand=True)

        self.settings_tab = SettingsTab(self.tabview.tab(names[3]), self.config)
        self.settings_tab.pack(fill="both", expand=True)

        self.logs_tab = LogsTab(self.tabview.tab(names[4]), self.config)
        self.logs_tab.pack(fill="both", expand=True)

    # ──────────────────────────────────────────────────────────────────
    #  Window lifecycle
    # ──────────────────────────────────────────────────────────────────
    def on_close(self):
        if self.monitor.active:
            self.minimize_to_tray()
        else:
            active = [j for j in self.queue_mgr.get_jobs_list()
                      if j["status"] in ("Pending", "Processing")]
            if active:
                messagebox.showwarning(
                    "Active Jobs",
                    "Merge jobs are still running.\nMinimizing to system tray."
                )
                self.minimize_to_tray()
            else:
                self.exit_app()

    def exit_app(self):
        self.exiting = True
        self.monitor.stop()
        self.queue_mgr.stop_worker()
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        logging.info("Exiting application.")
        self.quit()
        self.destroy()
        sys.exit(0)

    # ── System tray ───────────────────────────────────────────────────
    def minimize_to_tray(self):
        self.withdraw()
        logging.info("Minimized to system tray.")
        if not PYSTRAY_AVAILABLE:
            self.iconify()
            return
        if self.tray_icon is None:
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle([4, 4, 60, 60], radius=12,
                                   fill=(0, 173, 181), outline=(0, 210, 255), width=2)
            draw.text((18, 14), "VA", fill="white")
            menu = pystray.Menu(
                item("Open Application", self._tray_restore, default=True),
                item("Start Monitoring", self._tray_start_mon),
                item("Stop Monitoring",  self._tray_stop_mon),
                item("Open Output",      self._tray_open_output),
                item("Exit",             self._tray_exit),
            )
            self.tray_icon = pystray.Icon("vam", img, "Video Audio Merger", menu)
        self.tray_thread = threading.Thread(target=self.tray_icon.run,
                                           daemon=True, name="TrayThread")
        self.tray_thread.start()

    def _tray_restore(self, icon=None, item=None):
        if self.tray_icon:
            try: self.tray_icon.stop()
            except Exception: pass
            self.tray_icon = None
        self.after(0, self._do_restore)

    def _do_restore(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def _tray_start_mon(self, icon=None, item=None):
        self.after(0, self.monitor.start)

    def _tray_stop_mon(self, icon=None, item=None):
        self.after(0, self.monitor.stop)

    def _tray_open_output(self, icon=None, item=None):
        d = self.config.config["output_dir"]
        if os.path.exists(d):
            try: os.startfile(d)
            except Exception: subprocess.Popen(f'explorer "{d}"')

    def _tray_exit(self, icon=None, item=None):
        self.after(0, self.exit_app)
