"""
Batch Queue Tab — Premium UI
"""
import os
import customtkinter as ctk
from gui.theme import (
    BG_CARD, BG_ELEVATED, BG_INPUT, BORDER_SUBTLE,
    ACCENT_PRIMARY, ACCENT_SECONDARY, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    SUCCESS, ERROR, get_font, get_mono_font,
    style_card, create_section_label, create_secondary_button,
    create_progress_bar, ICON_QUEUE, ICON_CHECK, ICON_CROSS,
)


class BatchTab(ctk.CTkFrame):
    """Premium batch queue view with individual job cards."""

    def __init__(self, parent, queue_manager):
        super().__init__(parent, fg_color="transparent")
        self.queue_mgr = queue_manager

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, padx=8, pady=(8, 4), sticky="ew")

        create_section_label(hdr, "Processing Queue", ICON_QUEUE).pack(side="left", padx=8)
        create_secondary_button(
            hdr, "Clear Finished", self.queue_mgr.clear_completed_jobs, ICON_CROSS, width=140
        ).pack(side="right", padx=8)

        # Scrollable job list
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_SUBTLE)
        self.scroll.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        self.job_rows = {}
        self.empty_lbl = None
        self._poll()

    # ──────────────────────────────────────────────────────────────────
    def _poll(self):
        jobs = self.queue_mgr.get_jobs_list()
        cur = {j["id"] for j in jobs}
        cached = set(self.job_rows.keys())

        if cur != cached:
            self._clear()
            if not jobs:
                self.empty_lbl = ctk.CTkLabel(
                    self.scroll,
                    text="Queue is empty\nAdd files from Single Merge or start Folder Watch",
                    font=get_font(13, "italic"), text_color=TEXT_DIM,
                    justify="center")
                self.empty_lbl.grid(row=0, column=0, padx=30, pady=60)
            else:
                for i, job in enumerate(jobs):
                    self._make_row(i, job)
        else:
            for job in jobs:
                row = self.job_rows.get(job["id"])
                if not row:
                    continue
                pct = job["progress"] / 100.0
                row["pbar"].set(pct)

                if job["status"] == "Processing":
                    txt = f"Merging  {job['progress']:.1f}%   {job['speed']}"
                    row["stat"].configure(text=txt, text_color=ACCENT_PRIMARY)
                elif job["status"] == "Completed":
                    row["stat"].configure(text=f"{ICON_CHECK}  Completed", text_color=SUCCESS)
                elif job["status"] == "Failed":
                    row["stat"].configure(
                        text=f"{ICON_CROSS}  {job['error_message'][:55]}", text_color=ERROR)
                else:
                    row["stat"].configure(text="Pending…", text_color=TEXT_DIM)

        self.after(500, self._poll)

    def _clear(self):
        for w in self.job_rows.values():
            try: w["frame"].destroy()
            except Exception: pass
        self.job_rows.clear()
        if self.empty_lbl:
            try: self.empty_lbl.destroy()
            except Exception: pass
            self.empty_lbl = None

    def _make_row(self, idx, job):
        fr = ctk.CTkFrame(self.scroll, fg_color=BG_ELEVATED, corner_radius=12,
                          height=76, border_width=1, border_color=BORDER_SUBTLE)
        fr.grid(row=idx, column=0, padx=10, pady=5, sticky="ew")
        fr.grid_columnconfigure(0, weight=1)
        fr.grid_propagate(False)

        vn = os.path.basename(job["video_path"])
        an = os.path.basename(job["audio_path"])
        title = ctk.CTkLabel(
            fr, text=f"🎬 {vn}   ◄   🎵 {an}",
            font=get_font(11, "bold"), text_color=TEXT_PRIMARY, anchor="w")
        title.grid(row=0, column=0, columnspan=2, padx=14, pady=(10, 3), sticky="ew")

        pbar = create_progress_bar(fr, height=8)
        pbar.grid(row=1, column=0, padx=14, pady=4, sticky="ew")
        pbar.set(job["progress"] / 100.0)

        stat = ctk.CTkLabel(fr, text="Pending…", font=get_mono_font(10),
                            text_color=TEXT_DIM, anchor="e")
        stat.grid(row=1, column=1, padx=14, pady=4, sticky="e")

        self.job_rows[job["id"]] = {"frame": fr, "pbar": pbar, "stat": stat}
