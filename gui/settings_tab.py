import os
import logging
import customtkinter as ctk
from tkinter import filedialog, messagebox
from gui.theme import BG_CARD, get_font, style_card, ACCENT_COLOR, ACCENT_HOVER, SUCCESS_COLOR, ERROR_COLOR

class SettingsTab(ctk.CTkFrame):
    """GUI Tab for adjusting paths, preferences, and system binary configuration."""
    
    def __init__(self, parent, config_manager):
        super().__init__(parent, fg_color="transparent")
        self.config = config_manager
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Scrollable container for settings
        self.scroll_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(0, weight=1)
        
        # 1. FFmpeg Configuration Card
        self.create_ffmpeg_card()
        
        # 2. Workspace Folders Card
        self.create_folders_card()
        
        # 3. Processing Preferences Card
        self.create_preferences_card()
        
        # 4. Save Controls
        self.save_btn = ctk.CTkButton(
            self.scroll_frame,
            text="Save and Apply Settings",
            font=get_font(13, "bold"),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            height=40,
            command=self.save_settings
        )
        self.save_btn.grid(row=3, column=0, padx=10, pady=(20, 10), sticky="ew")

    def create_ffmpeg_card(self):
        card = ctk.CTkFrame(self.scroll_frame)
        card.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)
        
        label = ctk.CTkLabel(card, text="FFmpeg Backend Settings", font=get_font(14, "bold"))
        label.grid(row=0, column=0, columnspan=3, padx=15, pady=(15, 10), sticky="w")
        
        # FFmpeg Path
        ctk.CTkLabel(card, text="FFmpeg Path:", font=get_font(12, "bold")).grid(row=1, column=0, padx=15, pady=5, sticky="w")
        self.ffmpeg_entry = ctk.CTkEntry(card, placeholder_text="Path to ffmpeg.exe")
        self.ffmpeg_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        self.ffmpeg_entry.insert(0, self.config.config["ffmpeg_path"])
        
        ffmpeg_browse = ctk.CTkButton(card, text="Browse", width=80, command=self.browse_ffmpeg)
        ffmpeg_browse.grid(row=1, column=2, padx=15, pady=5)
        
        # FFprobe Path
        ctk.CTkLabel(card, text="FFprobe Path:", font=get_font(12, "bold")).grid(row=2, column=0, padx=15, pady=5, sticky="w")
        self.ffprobe_entry = ctk.CTkEntry(card, placeholder_text="Path to ffprobe.exe")
        self.ffprobe_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        self.ffprobe_entry.insert(0, self.config.config["ffprobe_path"])
        
        ffprobe_browse = ctk.CTkButton(card, text="Browse", width=80, command=self.browse_ffprobe)
        ffprobe_browse.grid(row=2, column=2, padx=15, pady=5)
        
        # Auto-detect and status
        self.status_label = ctk.CTkLabel(card, text="", font=get_font(12, "italic"))
        self.status_label.grid(row=3, column=1, padx=5, pady=10, sticky="w")
        
        auto_detect = ctk.CTkButton(card, text="Auto Detect", width=100, fg_color="#3A3A45", hover_color="#4A4A55", command=self.run_auto_detect)
        auto_detect.grid(row=3, column=2, padx=15, pady=10)
        
        self.update_binary_status()

    def create_folders_card(self):
        card = ctk.CTkFrame(self.scroll_frame)
        card.grid(row=1, column=0, padx=10, pady=10, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)
        
        label = ctk.CTkLabel(card, text="Default Workspace Folders", font=get_font(14, "bold"))
        label.grid(row=0, column=0, columnspan=3, padx=15, pady=(15, 10), sticky="w")
        
        # Video Input Folder
        ctk.CTkLabel(card, text="Video Input Folder:", font=get_font(12, "bold")).grid(row=1, column=0, padx=15, pady=5, sticky="w")
        self.video_dir_entry = ctk.CTkEntry(card)
        self.video_dir_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        self.video_dir_entry.insert(0, self.config.config["video_input_dir"])
        ctk.CTkButton(card, text="Browse", width=80, command=lambda: self.browse_folder(self.video_dir_entry)).grid(row=1, column=2, padx=15, pady=5)
        
        # Audio Input Folder
        ctk.CTkLabel(card, text="Audio Source Folder:", font=get_font(12, "bold")).grid(row=2, column=0, padx=15, pady=5, sticky="w")
        self.audio_dir_entry = ctk.CTkEntry(card)
        self.audio_dir_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        self.audio_dir_entry.insert(0, self.config.config["audio_input_dir"])
        ctk.CTkButton(card, text="Browse", width=80, command=lambda: self.browse_folder(self.audio_dir_entry)).grid(row=2, column=2, padx=15, pady=5)
        
        # Output Folder
        ctk.CTkLabel(card, text="Output Folder:", font=get_font(12, "bold")).grid(row=3, column=0, padx=15, pady=5, sticky="w")
        self.output_dir_entry = ctk.CTkEntry(card)
        self.output_dir_entry.grid(row=3, column=1, padx=5, pady=5, sticky="ew")
        self.output_dir_entry.insert(0, self.config.config["output_dir"])
        ctk.CTkButton(card, text="Browse", width=80, command=lambda: self.browse_folder(self.output_dir_entry)).grid(row=3, column=2, padx=15, pady=5)
        
        # Logs Folder
        ctk.CTkLabel(card, text="Logs Folder:", font=get_font(12, "bold")).grid(row=4, column=0, padx=15, pady=5, sticky="w")
        self.logs_dir_entry = ctk.CTkEntry(card)
        self.logs_dir_entry.grid(row=4, column=1, padx=5, pady=5, sticky="ew")
        self.logs_dir_entry.insert(0, self.config.config["logs_dir"])
        ctk.CTkButton(card, text="Browse", width=80, command=lambda: self.browse_folder(self.logs_dir_entry)).grid(row=4, column=2, padx=15, pady=5)

    def create_preferences_card(self):
        card = ctk.CTkFrame(self.scroll_frame)
        card.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        style_card(card)
        
        label = ctk.CTkLabel(card, text="Processing Preferences", font=get_font(14, "bold"))
        label.grid(row=0, column=0, columnspan=2, padx=15, pady=(15, 10), sticky="w")
        
        # Preferred Language Track
        ctk.CTkLabel(card, text="Preferred Audio Lang Code:", font=get_font(12, "bold")).grid(row=1, column=0, padx=15, pady=8, sticky="w")
        self.lang_entry = ctk.CTkEntry(card, placeholder_text="e.g. hin, spa, eng, und")
        self.lang_entry.grid(row=1, column=1, padx=15, pady=8, sticky="w")
        self.lang_entry.insert(0, self.config.config.get("preferred_language", "und"))
        
        # Theme Setting
        ctk.CTkLabel(card, text="Application Theme:", font=get_font(12, "bold")).grid(row=2, column=0, padx=15, pady=8, sticky="w")
        self.theme_combo = ctk.CTkComboBox(card, values=["dark", "light"], width=100)
        self.theme_combo.grid(row=2, column=1, padx=15, pady=8, sticky="w")
        self.theme_combo.set(self.config.config.get("theme", "dark"))

    def browse_ffmpeg(self):
        filepath = filedialog.askopenfilename(
            title="Locate ffmpeg.exe",
            filetypes=[("Executable Files", "*.exe"), ("All Files", "*.*")]
        )
        if filepath:
            self.ffmpeg_entry.delete(0, "end")
            self.ffmpeg_entry.insert(0, os.path.abspath(filepath))
            self.update_binary_status()
            
    def browse_ffprobe(self):
        filepath = filedialog.askopenfilename(
            title="Locate ffprobe.exe",
            filetypes=[("Executable Files", "*.exe"), ("All Files", "*.*")]
        )
        if filepath:
            self.ffprobe_entry.delete(0, "end")
            self.ffprobe_entry.insert(0, os.path.abspath(filepath))
            self.update_binary_status()
            
    def browse_folder(self, entry_widget):
        folder = filedialog.askdirectory(title="Select Folder")
        if folder:
            entry_widget.delete(0, "end")
            entry_widget.insert(0, os.path.abspath(folder))
            
    def run_auto_detect(self):
        self.config.auto_detect_ffmpeg()
        self.ffmpeg_entry.delete(0, "end")
        self.ffmpeg_entry.insert(0, self.config.config["ffmpeg_path"])
        self.ffprobe_entry.delete(0, "end")
        self.ffprobe_entry.insert(0, self.config.config["ffprobe_path"])
        self.update_binary_status()
        
    def update_binary_status(self):
        ff = self.ffmpeg_entry.get().strip()
        fp = self.ffprobe_entry.get().strip()
        
        ff_exists = ff and os.path.exists(ff)
        fp_exists = fp and os.path.exists(fp)
        
        if ff_exists and fp_exists:
            self.status_label.configure(text="● FFmpeg & FFprobe verified", text_color=SUCCESS_COLOR)
        elif ff_exists:
            self.status_label.configure(text="● FFprobe missing/invalid", text_color=ERROR_COLOR)
        elif fp_exists:
            self.status_label.configure(text="● FFmpeg missing/invalid", text_color=ERROR_COLOR)
        else:
            self.status_label.configure(text="● Binaries not found! Please locate manually.", text_color=ERROR_COLOR)
            
    def save_settings(self):
        ff = self.ffmpeg_entry.get().strip()
        fp = self.ffprobe_entry.get().strip()
        
        video_dir = self.video_dir_entry.get().strip()
        audio_dir = self.audio_dir_entry.get().strip()
        output_dir = self.output_dir_entry.get().strip()
        logs_dir = self.logs_dir_entry.get().strip()
        
        lang = self.lang_entry.get().strip() or "und"
        theme = self.theme_combo.get()
        
        self.config.set_ffmpeg_paths(ff, fp)
        self.config.update_folders(video_dir, audio_dir, output_dir, logs_dir)
        self.config.config["preferred_language"] = lang
        self.config.config["theme"] = theme
        self.config.save_config()
        
        # Apply theme
        ctk.set_appearance_mode(theme)
        
        self.update_binary_status()
        messagebox.showinfo("Settings Saved", "Application settings have been updated and saved successfully.")
        logging.info("Settings updated and saved to config.json.")
