import os
import logging
import queue
from datetime import datetime

class ThreadSafeQueueHandler(logging.Handler):
    """Logging handler that puts logs in a queue for background threads to safely update the GUI."""
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue
        
    def emit(self, record):
        self.log_queue.put(self.format(record))

# A global queue to share logs with the UI
gui_log_queue = queue.Queue()

def setup_logger(logs_dir):
    """Sets up root logging to both console, log file, and GUI queue."""
    os.makedirs(logs_dir, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Clear any existing handlers
    root_logger.handlers = []
    
    # Log filename format: app_YYYY-MM-DD.log
    log_file = os.path.join(logs_dir, f"app_{datetime.now().strftime('%Y-%m-%d')}.log")
    
    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_formatter = logging.Formatter('%(asctime)s [%(levelname)s] (%(threadName)s) %(message)s')
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    
    # Stream (console) handler
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', '%H:%M:%S')
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(logging.INFO)
    root_logger.addHandler(console_handler)
    
    # GUI queue handler
    gui_handler = ThreadSafeQueueHandler(gui_log_queue)
    gui_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', '%H:%M:%S')
    gui_handler.setFormatter(gui_formatter)
    gui_handler.setLevel(logging.INFO)
    root_logger.addHandler(gui_handler)
    
    logging.info(f"Logger initialized. Saving to log file: {log_file}")
    return gui_log_queue
