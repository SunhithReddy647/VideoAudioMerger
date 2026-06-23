import os
import sys
import logging

# Ensure the root folder is in the Python path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.config_manager import ConfigManager
from utils.logger import setup_logger
from core.ffmpeg_runner import FFmpegRunner
from core.queue_manager import QueueManager
from core.folder_monitor import FolderMonitor
from gui.app import VideoAudioMergerApp

def main():
    try:
        # 1. Initialize configurations
        config = ConfigManager(ROOT_DIR)
        
        # 2. Setup application logging
        setup_logger(config.config["logs_dir"])
        logging.info("Starting Video Audio Merger application...")
        
        # 3. Instantiate FFmpeg Runner backend
        runner = FFmpegRunner(config)
        
        # 4. Instantiate Queue Manager
        queue_mgr = QueueManager(runner, config)
        
        # 5. Instantiate Folder Monitor watcher
        folder_monitor = FolderMonitor(config, queue_mgr, runner)
        
        # 6. Instantiate CustomTkinter main GUI
        app = VideoAudioMergerApp(config, runner, queue_mgr, folder_monitor)
        
        # 7. Start Tkinter Main Loop
        logging.info("GUI starting main loop. System ready.")
        app.mainloop()
        
    except Exception as e:
        import traceback
        err_msg = f"Fatal startup crash:\n{traceback.format_exc()}"
        print(err_msg, file=sys.stderr)
        
        # Try to show a simple tkinter error box if ctk crashed
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Fatal Startup Error", f"The application failed to start:\n\n{e}\n\nCheck console output for details.")
        except Exception:
            pass
        sys.exit(1)

if __name__ == "__main__":
    main()
