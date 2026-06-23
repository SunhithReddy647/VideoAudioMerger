import os
import json
import shutil
import sys

class ConfigManager:
    """Manages application settings, folders, and FFmpeg configuration."""
    
    DEFAULT_CONFIG_FILE = "config.json"
    
    def __init__(self, workspace_dir=None):
        if workspace_dir is None:
            # Default to the directory of this script or current working directory
            workspace_dir = os.path.abspath(os.getcwd())
        
        self.workspace_dir = workspace_dir
        self.config_path = os.path.join(self.workspace_dir, self.DEFAULT_CONFIG_FILE)
        
        self.config = {
            "ffmpeg_path": "",
            "ffprobe_path": "",
            "video_input_dir": os.path.join(self.workspace_dir, "input", "video"),
            "audio_input_dir": os.path.join(self.workspace_dir, "input", "audio_source"),
            "output_dir": os.path.join(self.workspace_dir, "output"),
            "logs_dir": os.path.join(self.workspace_dir, "logs"),
            "theme": "dark",
            "recent_projects": []
        }
        
        self.load_config()
        self.create_required_folders()
        self.auto_detect_ffmpeg()
        
    def load_config(self):
        """Loads configuration from config.json, or creates a default one if not exists."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    saved_config = json.load(f)
                    # Merge saved configurations with defaults in case of new fields
                    for key, val in saved_config.items():
                        self.config[key] = val
            except Exception as e:
                print(f"Error loading configuration: {e}")
                self.save_config()
        else:
            self.save_config()
            
    def save_config(self):
        """Saves configuration back to config.json."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving configuration: {e}")
            
    def create_required_folders(self):
        """Creates the default input/video, input/audio_source, output, and logs directories."""
        folders = [
            self.config["video_input_dir"],
            self.config["audio_input_dir"],
            self.config["output_dir"],
            self.config["logs_dir"]
        ]
        for folder in folders:
            if not os.path.exists(folder):
                try:
                    os.makedirs(folder, exist_ok=True)
                except Exception as e:
                    print(f"Error creating folder {folder}: {e}")
                    
    def auto_detect_ffmpeg(self):
        """Attempts to auto-detect ffmpeg and ffprobe paths if not already configured.
        
        Search priority:
        1. Already-saved path in config (if it still exists on disk)
        2. Project root directory (portable / bundled binaries)
        3. System PATH via shutil.which
        4. Common Windows install locations
        """
        # --- helper --------------------------------------------------------
        def _find_binary(name):
            """Return the first existing path for *name* (.exe on Windows)."""
            exe = name if name.endswith(".exe") else f"{name}.exe"
            
            # 1. Project root (highest priority for bundled binaries)
            local = os.path.join(self.workspace_dir, exe)
            if os.path.isfile(local):
                return os.path.abspath(local)
            
            # 2. System PATH
            which = shutil.which(name)
            if which and os.path.isfile(which):
                return os.path.abspath(which)
            
            # 3. Common fixed locations on Windows
            user_profile = os.environ.get("USERPROFILE", "")
            local_appdata = os.environ.get("LOCALAPPDATA", "")
            choco = os.environ.get("ChocolateyInstall", r"C:\ProgramData\chocolatey")
            
            search_dirs = [
                r"C:\ffmpeg\bin",
                r"C:\ffmpeg",
                r"C:\Program Files\ffmpeg\bin",
                r"C:\Program Files (x86)\ffmpeg\bin",
                os.path.join(choco, "bin"),
                os.path.join(user_profile, "scoop", "shims"),
                os.path.join(user_profile, "scoop", "apps", "ffmpeg", "current", "bin"),
                os.path.join(local_appdata, "Microsoft", "WinGet", "Links"),
                os.path.join(user_profile, "Desktop", "ffmpeg", "bin"),
                os.path.join(user_profile, "Downloads", "ffmpeg", "bin"),
            ]
            
            # Also search any WinGet package directories (glob-like)
            winget_pkg = os.path.join(local_appdata, "Microsoft", "WinGet", "Packages")
            if os.path.isdir(winget_pkg):
                for entry in os.listdir(winget_pkg):
                    candidate_dir = os.path.join(winget_pkg, entry)
                    if os.path.isdir(candidate_dir):
                        # Try bin sub-folder and root
                        search_dirs.append(os.path.join(candidate_dir, "bin"))
                        search_dirs.append(candidate_dir)
            
            for d in search_dirs:
                candidate = os.path.join(d, exe)
                if os.path.isfile(candidate):
                    return os.path.abspath(candidate)
            
            return ""
        
        # --- main logic ----------------------------------------------------
        # Invalidate saved paths that no longer exist on disk
        if self.config["ffmpeg_path"] and not os.path.isfile(self.config["ffmpeg_path"]):
            self.config["ffmpeg_path"] = ""
        if self.config["ffprobe_path"] and not os.path.isfile(self.config["ffprobe_path"]):
            self.config["ffprobe_path"] = ""
        
        # If both are already valid, nothing to do
        if self.config["ffmpeg_path"] and self.config["ffprobe_path"]:
            return
        
        # Detect missing binaries
        if not self.config["ffmpeg_path"]:
            self.config["ffmpeg_path"] = _find_binary("ffmpeg")
        if not self.config["ffprobe_path"]:
            self.config["ffprobe_path"] = _find_binary("ffprobe")
        
        # Save whatever we found
        self.save_config()
        
    def set_ffmpeg_paths(self, ffmpeg_path, ffprobe_path):
        """Sets user-defined ffmpeg and ffprobe paths and saves config."""
        self.config["ffmpeg_path"] = ffmpeg_path
        self.config["ffprobe_path"] = ffprobe_path
        self.save_config()

    def get_ffmpeg_path(self):
        return self.config["ffmpeg_path"]
        
    def get_ffprobe_path(self):
        return self.config["ffprobe_path"]
        
    def update_folders(self, video_dir, audio_dir, output_dir, logs_dir):
        """Updates directory paths and re-creates them if necessary."""
        self.config["video_input_dir"] = video_dir
        self.config["audio_input_dir"] = audio_dir
        self.config["output_dir"] = output_dir
        self.config["logs_dir"] = logs_dir
        self.save_config()
        self.create_required_folders()
        
    def add_recent_project(self, video_path, audio_path, output_path):
        """Adds a project to recent projects lists and limits to 5 items."""
        project = {
            "video_path": video_path,
            "audio_path": audio_path,
            "output_path": output_path
        }
        recents = self.config["recent_projects"]
        # Remove duplicates
        recents = [r for r in recents if not (r["video_path"] == video_path and r["audio_path"] == audio_path)]
        recents.insert(0, project)
        self.config["recent_projects"] = recents[:5]  # limit to 5
        self.save_config()
