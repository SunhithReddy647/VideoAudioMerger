"""
Single Merge Tab — Premium UI
─────────────────────────────
Two-column file selector cards with animated drop zones,
stream metadata preview, synchronisation controls, and a
cinematic progress area.
"""
import os
import logging
import threading
import time
import customtkinter as ctk
from tkinter import filedialog, messagebox

from gui.theme import (
    BG_CARD, BG_ELEVATED, BG_INPUT, BG_CARD_HOVER, BORDER_SUBTLE,
    ACCENT_PRIMARY, ACCENT_SECONDARY, ACCENT_HOVER, ACCENT_GLOW,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    SUCCESS, SUCCESS_DIM, ERROR, ERROR_DIM,
    get_font, get_mono_font,
    style_card, create_section_label, create_accent_button,
    create_secondary_button, create_drop_zone, create_info_textbox,
    create_progress_bar,
    ICON_VIDEO, ICON_AUDIO, ICON_MERGE, ICON_DRAG, ICON_WAVE, ICON_CLOCK,
    ICON_CHECK,
)

# DnD availability
try:
    from tkinterdnd2 import DND_FILES
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False

# Matplotlib for sync popup
try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

from core.sync_helper import SyncHelper


def clean_dnd_path(path_str):
    path_str = path_str.strip()
    if path_str.startswith('{') and path_str.endswith('}'):
        path_str = path_str[1:-1]
    if path_str.startswith('"') and path_str.endswith('"'):
        path_str = path_str[1:-1]
    return os.path.normpath(path_str)


class SingleTab(ctk.CTkFrame):
    """Premium single-merge workspace."""

    def __init__(self, parent, config_manager, ffmpeg_runner, queue_manager):
        super().__init__(parent, fg_color="transparent")
        self.config = config_manager
        self.runner = ffmpeg_runner
        self.queue_mgr = queue_manager
        self.sync_helper = SyncHelper(config_manager)

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self.video_data = None
        self.audio_data = None

        self._build_file_cards()
        self._build_settings()
        self._build_output()
        self._build_progress()

    # ──────────────────────────────────────────────────────────────────
    #  File selector cards
    # ──────────────────────────────────────────────────────────────────
    def _build_file_cards(self):
        # ── VIDEO card (left) ─────────────────────────────────────────
        vc = ctk.CTkFrame(self)
        vc.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        vc.grid_columnconfigure(0, weight=1)
        style_card(vc)

        create_section_label(vc, "High-Quality Video", ICON_VIDEO).grid(
            row=0, column=0, padx=18, pady=(16, 6), sticky="w")

        dnd_txt = f"{ICON_DRAG}  Drop video file here" if DND_AVAILABLE else "Select high-quality video"
        self.video_drop_frame, self.video_drop_lbl = create_drop_zone(vc, dnd_txt)
        self.video_drop_frame.grid(row=1, column=0, padx=18, pady=6, sticky="ew")

        if DND_AVAILABLE:
            try:
                self.video_drop_frame.drop_target_register(DND_FILES)
                self.video_drop_frame.dnd_bind('<<Drop>>', lambda e: self.load_video(clean_dnd_path(e.data)))
            except Exception:
                pass

        create_secondary_button(vc, "Browse Video", self.browse_video, ICON_VIDEO, width=0
        ).grid(row=2, column=0, padx=18, pady=6, sticky="ew")

        self.video_meta_txt = create_info_textbox(vc, height=115)
        self.video_meta_txt.grid(row=3, column=0, padx=18, pady=(4, 16), sticky="ew")

        # ── AUDIO card (right) ────────────────────────────────────────
        ac = ctk.CTkFrame(self)
        ac.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        ac.grid_columnconfigure(0, weight=1)
        style_card(ac)

        create_section_label(ac, "Preferred Audio Source", ICON_AUDIO).grid(
            row=0, column=0, padx=18, pady=(16, 6), sticky="w")

        dnd_txt = f"{ICON_DRAG}  Drop audio/video file here" if DND_AVAILABLE else "Select audio source"
        self.audio_drop_frame, self.audio_drop_lbl = create_drop_zone(ac, dnd_txt)
        self.audio_drop_frame.grid(row=1, column=0, padx=18, pady=6, sticky="ew")

        if DND_AVAILABLE:
            try:
                self.audio_drop_frame.drop_target_register(DND_FILES)
                self.audio_drop_frame.dnd_bind('<<Drop>>', lambda e: self.load_audio(clean_dnd_path(e.data)))
            except Exception:
                pass

        create_secondary_button(ac, "Browse Audio", self.browse_audio, ICON_AUDIO, width=0
        ).grid(row=2, column=0, padx=18, pady=6, sticky="ew")

        self.audio_meta_txt = create_info_textbox(ac, height=115)
        self.audio_meta_txt.grid(row=3, column=0, padx=18, pady=(4, 16), sticky="ew")

    # ──────────────────────────────────────────────────────────────────
    #  Stream & sync settings
    # ──────────────────────────────────────────────────────────────────
    def _build_settings(self):
        card = ctk.CTkFrame(self)
        card.grid(row=1, column=0, columnspan=2, padx=8, pady=4, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)

        create_section_label(card, "Streams & Synchronisation", ICON_WAVE).grid(
            row=0, column=0, columnspan=4, padx=18, pady=(14, 8), sticky="w")

        # Audio track selector
        ctk.CTkLabel(card, text="Audio Track", font=get_font(12, "bold"),
                     text_color=TEXT_SECONDARY).grid(row=1, column=0, padx=18, pady=6, sticky="w")
        self.audio_combo = ctk.CTkComboBox(
            card, values=["No audio source loaded"], width=340,
            fg_color=BG_INPUT, border_color=BORDER_SUBTLE, button_color=BG_ELEVATED,
            dropdown_fg_color=BG_CARD, dropdown_hover_color=BG_CARD_HOVER)
        self.audio_combo.grid(row=1, column=1, padx=6, pady=6, sticky="w")

        # Delay slider
        ctk.CTkLabel(card, text="Audio Delay", font=get_font(12, "bold"),
                     text_color=TEXT_SECONDARY).grid(row=2, column=0, padx=18, pady=6, sticky="w")
        delay_fr = ctk.CTkFrame(card, fg_color="transparent")
        delay_fr.grid(row=2, column=1, padx=6, pady=6, sticky="w")

        self.delay_slider = ctk.CTkSlider(
            delay_fr, from_=-10.0, to=10.0, width=220,
            button_color=ACCENT_PRIMARY, button_hover_color=ACCENT_HOVER,
            progress_color=ACCENT_SECONDARY, fg_color=BG_INPUT,
            command=self._on_slider)
        self.delay_slider.pack(side="left", padx=(0, 12))
        self.delay_slider.set(0.0)

        self.delay_entry = ctk.CTkEntry(
            delay_fr, width=72, fg_color=BG_INPUT, border_color=BORDER_SUBTLE,
            placeholder_text="0.0")
        self.delay_entry.pack(side="left", padx=4)
        self.delay_entry.insert(0, "0.0")
        self.delay_entry.bind("<KeyRelease>", self._on_entry)

        ctk.CTkLabel(delay_fr, text="sec", font=get_font(11),
                     text_color=TEXT_DIM).pack(side="left", padx=6)

        # Subtitle selector
        ctk.CTkLabel(card, text="Subtitles", font=get_font(12, "bold"),
                     text_color=TEXT_SECONDARY).grid(row=3, column=0, padx=18, pady=(6, 14), sticky="w")
        self.subtitle_combo = ctk.CTkComboBox(
            card, values=["Do not copy", "From Video A", "From Audio B", "Copy all"],
            width=200, fg_color=BG_INPUT, border_color=BORDER_SUBTLE,
            button_color=BG_ELEVATED, dropdown_fg_color=BG_CARD,
            dropdown_hover_color=BG_CARD_HOVER)
        self.subtitle_combo.grid(row=3, column=1, padx=6, pady=(6, 14), sticky="w")
        self.subtitle_combo.set("Copy all")

        # Sync helper button
        self.sync_btn = create_secondary_button(
            card, "Auto-Sync Detect", self._open_sync, ICON_WAVE, width=160)
        self.sync_btn.grid(row=2, column=2, columnspan=2, padx=18, pady=6, sticky="e")
        self.sync_btn.configure(state="disabled")

    # ──────────────────────────────────────────────────────────────────
    #  Output path
    # ──────────────────────────────────────────────────────────────────
    def _build_output(self):
        card = ctk.CTkFrame(self)
        card.grid(row=2, column=0, columnspan=2, padx=8, pady=4, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)

        create_section_label(card, "Output Destination", "💾").grid(
            row=0, column=0, columnspan=3, padx=18, pady=(14, 8), sticky="w")

        ctk.CTkLabel(card, text="Save As", font=get_font(12, "bold"),
                     text_color=TEXT_SECONDARY).grid(row=1, column=0, padx=18, pady=(6, 14), sticky="w")
        self.output_entry = ctk.CTkEntry(
            card, placeholder_text="Output file path…",
            fg_color=BG_INPUT, border_color=BORDER_SUBTLE)
        self.output_entry.grid(row=1, column=1, padx=6, pady=(6, 14), sticky="ew")

        create_secondary_button(card, "Browse", self.browse_output, "📁", width=110
        ).grid(row=1, column=2, padx=18, pady=(6, 14))

    # ──────────────────────────────────────────────────────────────────
    #  Progress & action buttons
    # ──────────────────────────────────────────────────────────────────
    def _build_progress(self):
        card = ctk.CTkFrame(self)
        card.grid(row=3, column=0, columnspan=2, padx=8, pady=(4, 8), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        style_card(card)

        # Buttons row
        btn_fr = ctk.CTkFrame(card, fg_color="transparent")
        btn_fr.grid(row=0, column=0, padx=18, pady=(16, 10), sticky="ew")
        btn_fr.grid_columnconfigure(0, weight=1)

        self.queue_btn = create_secondary_button(
            btn_fr, "Add to Queue", self.queue_job, ICON_MERGE, width=160)
        self.queue_btn.grid(row=0, column=1, padx=6)

        self.merge_btn = create_accent_button(
            btn_fr, "Start Merge", self.start_merge, ICON_MERGE, width=180, height=44)
        self.merge_btn.grid(row=0, column=2, padx=6)

        # Progress bar
        self.pbar = create_progress_bar(card, height=12)
        self.pbar.grid(row=1, column=0, padx=18, pady=(4, 6), sticky="ew")

        # Status row
        stat_fr = ctk.CTkFrame(card, fg_color="transparent")
        stat_fr.grid(row=2, column=0, padx=18, pady=(0, 14), sticky="ew")
        stat_fr.grid_columnconfigure(0, weight=1)

        self.status_lbl = ctk.CTkLabel(stat_fr, text="Ready", font=get_font(12, "bold"),
                                       text_color=TEXT_SECONDARY)
        self.status_lbl.grid(row=0, column=0, sticky="w")

        self.speed_lbl = ctk.CTkLabel(stat_fr, text="", font=get_mono_font(11),
                                      text_color=TEXT_DIM)
        self.speed_lbl.grid(row=0, column=1, padx=12, sticky="e")

        self.eta_lbl = ctk.CTkLabel(stat_fr, text="", font=get_mono_font(11),
                                    text_color=ACCENT_PRIMARY)
        self.eta_lbl.grid(row=0, column=2, sticky="e")

    # ══════════════════════════════════════════════════════════════════
    #  Actions
    # ══════════════════════════════════════════════════════════════════
    def browse_video(self):
        fp = filedialog.askopenfilename(
            title="Select High-Quality Video",
            filetypes=[("Video Files", "*.mp4 *.mkv *.avi *.mov"), ("All", "*.*")])
        if fp:
            self.load_video(os.path.abspath(fp))

    def browse_audio(self):
        fp = filedialog.askopenfilename(
            title="Select Audio Source",
            filetypes=[("Media", "*.mp4 *.mkv *.avi *.mov *.mp3 *.aac *.m4a"), ("All", "*.*")])
        if fp:
            self.load_audio(os.path.abspath(fp))

    def load_video(self, filepath):
        name = os.path.basename(filepath)
        self.video_drop_lbl.configure(text=f"{ICON_CHECK}  {name}", text_color=ACCENT_PRIMARY)
        self.video_drop_frame.configure(border_color=ACCENT_SECONDARY)
        def worker():
            try:
                self.video_data = self.runner.get_media_info(filepath)
                self.after(0, lambda: self._show_meta("video", self.video_data))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Probe Error", str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def load_audio(self, filepath):
        name = os.path.basename(filepath)
        self.audio_drop_lbl.configure(text=f"{ICON_CHECK}  {name}", text_color=ACCENT_PRIMARY)
        self.audio_drop_frame.configure(border_color=ACCENT_SECONDARY)
        def worker():
            try:
                self.audio_data = self.runner.get_media_info(filepath)
                self.after(0, lambda: self._show_meta("audio", self.audio_data))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Probe Error", str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def _show_meta(self, mode, data):
        tb = self.video_meta_txt if mode == "video" else self.audio_meta_txt
        tb.configure(state="normal")
        tb.delete("1.0", "end")

        dur = time.strftime("%H:%M:%S", time.gmtime(data["duration"]))
        tb.insert("end", f"  {data['file_name']}\n")
        tb.insert("end", f"  Duration: {dur}\n")
        if data["video_streams"]:
            v = data["video_streams"][0]
            tb.insert("end", f"  Video: {v['codec']} · {v['resolution']} · {v['fps']} fps\n")
        tb.insert("end", f"  Audio ({len(data['audio_streams'])} tracks):\n")
        for s in data["audio_streams"]:
            t = f" — {s['title']}" if s["title"] != f"Stream #{s['index']}" else ""
            tb.insert("end", f"    [{s['index']}] {s['language']}  {s['codec']}  {s['channels']}ch{t}\n")
        if data["subtitle_streams"]:
            tb.insert("end", f"  Subtitles ({len(data['subtitle_streams'])}):\n")
            for sub in data["subtitle_streams"]:
                tb.insert("end", f"    [{sub['index']}] {sub['language']}  {sub['codec']}\n")
        tb.configure(state="disabled")

        if mode == "audio":
            vals = [f"Track {i}: {s['language']} ({s['codec']}, {s['channels']}ch)"
                    for i, s in enumerate(data["audio_streams"])]
            self.audio_combo.configure(values=vals)
            self.audio_combo.set(vals[0])

        self._auto_output()
        self._check_sync()

    def _check_sync(self):
        ok = (self.video_data and self.audio_data and
              self.video_data["audio_streams"] and self.audio_data["audio_streams"])
        self.sync_btn.configure(state="normal" if ok else "disabled")

    def _auto_output(self):
        if self.video_data and self.audio_data:
            base = os.path.splitext(self.video_data["file_name"])[0]
            sel = self.audio_combo.get()
            lang = "audio"
            if sel and ":" in sel:
                try: lang = sel.split(":")[1].split("(")[0].strip()
                except Exception: pass
            lang = lang.split("-")[0].strip() or "audio"
            out = os.path.join(self.config.config["output_dir"],
                               f"{base}_{lang}_HQ.mkv")
            self.output_entry.delete(0, "end")
            self.output_entry.insert(0, out)

    def browse_output(self):
        fp = filedialog.asksaveasfilename(
            title="Save Merged Movie",
            initialdir=self.config.config["output_dir"],
            filetypes=[("MKV", "*.mkv"), ("MP4", "*.mp4"), ("All", "*.*")],
            defaultextension=".mkv")
        if fp:
            self.output_entry.delete(0, "end")
            self.output_entry.insert(0, os.path.abspath(fp))

    def _on_slider(self, val):
        self.delay_entry.delete(0, "end")
        self.delay_entry.insert(0, f"{float(val):.2f}")

    def _on_entry(self, event):
        try:
            v = float(self.delay_entry.get())
            if -10 <= v <= 10:
                self.delay_slider.set(v)
        except ValueError:
            pass

    def _get_options(self):
        if not self.video_data or not self.audio_data:
            return None
        idx = 0
        cv = self.audio_combo.get()
        if cv and "Track" in cv:
            try: idx = int(cv.split(":")[0].replace("Track", "").strip())
            except Exception: pass
        try: delay = float(self.delay_entry.get())
        except ValueError: delay = 0.0
        sub_map = {"From Video A": "video", "From Audio B": "audio",
                   "Copy all": "all", "Do not copy": "none"}
        return {
            "audio_stream_index": idx,
            "audio_delay": delay,
            "copy_video": True,
            "copy_audio": True,
            "subtitle_option": sub_map.get(self.subtitle_combo.get(), "all"),
        }

    def queue_job(self):
        if not self.video_data or not self.audio_data:
            messagebox.showwarning("Missing Files", "Load both video and audio first.")
            return
        out = self.output_entry.get().strip()
        if not out:
            messagebox.showwarning("No Output", "Set output path first.")
            return
        ok, msg = self.queue_mgr.add_job(
            self.video_data["file_path"], self.audio_data["file_path"],
            out, self._get_options())
        if ok:
            messagebox.showinfo("Queued", "Job added to the batch queue.")
        else:
            messagebox.showerror("Error", msg)

    def start_merge(self):
        if not self.video_data or not self.audio_data:
            messagebox.showwarning("Missing Files", "Load both video and audio first.")
            return
        out = self.output_entry.get().strip()
        if not out:
            messagebox.showwarning("No Output", "Set output path first.")
            return
        if os.path.exists(out):
            if not messagebox.askyesno("Overwrite?",
                    f"Overwrite existing file?\n{os.path.basename(out)}"):
                return

        opts = self._get_options()
        self.merge_btn.configure(state="disabled")
        self.queue_btn.configure(state="disabled")
        self.pbar.set(0.0)
        self.status_lbl.configure(text="Initialising…", text_color=ACCENT_PRIMARY)
        t0 = time.time()

        def prog(pct, done, total):
            self.pbar.set(pct / 100.0)
            self.status_lbl.configure(text=f"Merging  {pct:.1f}%")
            el = time.time() - t0
            if done > 0 and el > 0:
                spd = done / el
                self.speed_lbl.configure(text=f"{spd:.1f}×")
                rem = (total - done) / spd if spd > 0 else 0
                self.eta_lbl.configure(
                    text=f"{ICON_CLOCK} {time.strftime('%H:%M:%S', time.gmtime(max(0, rem)))}")

        def stat(msg):
            self.speed_lbl.configure(text=msg)

        def worker():
            ok, msg = self.runner.run_merge(
                self.video_data["file_path"], self.audio_data["file_path"],
                out, opts, prog, stat)
            def done():
                self.merge_btn.configure(state="normal")
                self.queue_btn.configure(state="normal")
                if ok:
                    self.pbar.set(1.0)
                    self.status_lbl.configure(text=f"{ICON_CHECK}  Merge Complete!", text_color=SUCCESS)
                    self.eta_lbl.configure(text="")
                    self.config.add_recent_project(
                        self.video_data["file_path"], self.audio_data["file_path"], out)
                    messagebox.showinfo("Success", f"Created:\n{os.path.basename(out)}")
                else:
                    self.status_lbl.configure(text="Merge Failed", text_color=ERROR)
                    messagebox.showerror("Failed", msg)
            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    # ── Sync helper popup ─────────────────────────────────────────────
    def _open_sync(self):
        if not self.video_data or not self.audio_data:
            return
        v_idx = self.video_data["audio_streams"][0]["index"]
        a_idx = 0
        cv = self.audio_combo.get()
        if cv and "Track" in cv:
            try: a_idx = int(cv.split(":")[0].replace("Track", "").strip())
            except Exception: pass

        popup = ctk.CTkToplevel(self)
        popup.title("Waveform Sync Helper")
        popup.geometry("740x520")
        popup.minsize(640, 420)
        popup.configure(fg_color=BG_CARD)
        popup.grab_set()
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - 370
        y = (popup.winfo_screenheight() // 2) - 260
        popup.geometry(f"+{x}+{y}")

        popup.grid_columnconfigure(0, weight=1)
        popup.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(popup, text=f"{ICON_WAVE}  Automatic Sync Detection",
                     font=get_font(15, "bold"), text_color=ACCENT_PRIMARY
                     ).grid(row=0, column=0, padx=24, pady=(18, 4), sticky="w")

        self._sync_status = ctk.CTkLabel(popup,
            text="Extracting audio samples…", font=get_font(12, "italic"),
            text_color=TEXT_SECONDARY)
        self._sync_status.grid(row=1, column=0, padx=24, pady=4, sticky="w")

        plot_fr = ctk.CTkFrame(popup, fg_color=BG_INPUT, corner_radius=12,
                               border_width=1, border_color=BORDER_SUBTLE)
        plot_fr.grid(row=2, column=0, padx=24, pady=8, sticky="nsew")
        plot_fr.grid_columnconfigure(0, weight=1)
        plot_fr.grid_rowconfigure(0, weight=1)

        ctrl = ctk.CTkFrame(popup, fg_color="transparent")
        ctrl.grid(row=3, column=0, padx=24, pady=(4, 18), sticky="ew")

        apply_btn = create_accent_button(ctrl, "Apply Delay", None, ICON_CHECK, width=160)
        apply_btn.pack(side="right", padx=4)
        apply_btn.configure(state="disabled")
        create_secondary_button(ctrl, "Close", popup.destroy, width=90).pack(side="right", padx=4)

        suggested = [0.0]

        def on_ok(result):
            suggested[0] = result["offset_seconds"]
            def ui():
                d = "delayed" if suggested[0] > 0 else "advanced"
                self._sync_status.configure(
                    text=f"Audio B is {d} by {abs(suggested[0]):.3f}s  →  "
                         f"Suggested offset: {-suggested[0]:.3f}s",
                    text_color=ACCENT_PRIMARY)
                if HAS_MATPLOTLIB:
                    try:
                        fig = Figure(figsize=(6, 3), dpi=100, facecolor=BG_INPUT)
                        ax1 = fig.add_subplot(211)
                        ax1.plot(result["times"], result["sig_a"],
                                 color=ACCENT_PRIMARY, alpha=.85, lw=.7)
                        ax1.set_title("Video Audio", color=TEXT_SECONDARY, fontsize=9)
                        ax1.set_facecolor(BG_INPUT)
                        ax1.tick_params(colors=TEXT_DIM, labelsize=7)
                        for s in ax1.spines.values(): s.set_color(BORDER_SUBTLE)

                        ax2 = fig.add_subplot(212, sharex=ax1)
                        ax2.plot(result["times"] + result["offset_seconds"],
                                 result["sig_b"], color="#FFA040", alpha=.85, lw=.7)
                        ax2.set_title(f"Audio Source (shifted {result['offset_seconds']:.3f}s)",
                                      color=TEXT_SECONDARY, fontsize=9)
                        ax2.set_facecolor(BG_INPUT)
                        ax2.tick_params(colors=TEXT_DIM, labelsize=7)
                        for s in ax2.spines.values(): s.set_color(BORDER_SUBTLE)

                        fig.tight_layout()
                        canvas = FigureCanvasTkAgg(fig, master=plot_fr)
                        canvas.draw()
                        canvas.get_tk_widget().pack(fill="both", expand=True)
                    except Exception:
                        ctk.CTkLabel(plot_fr, text="Plot failed",
                                     text_color=TEXT_DIM).pack(pady=40)
                apply_btn.configure(state="normal")
            popup.after(0, ui)

        def on_err(err):
            popup.after(0, lambda: self._sync_status.configure(
                text=f"Detection failed: {err}", text_color=ERROR))

        def apply():
            val = -suggested[0]
            self.delay_entry.delete(0, "end")
            self.delay_entry.insert(0, f"{val:.3f}")
            if -10 <= val <= 10: self.delay_slider.set(val)
            popup.destroy()

        apply_btn.configure(command=apply)
        self.sync_helper.run_auto_detect_thread(
            self.video_data["file_path"], v_idx,
            self.audio_data["file_path"], a_idx, on_ok, on_err)
