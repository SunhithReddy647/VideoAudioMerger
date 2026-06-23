import os
import time
import logging
import threading
from datetime import datetime

try:
    import Levenshtein
    HAS_LEVENSHTEIN = True
except ImportError:
    import difflib
    HAS_LEVENSHTEIN = False
    logging.warning("Levenshtein library not found. Falling back to difflib.SequenceMatcher for filename matching.")

class FolderMonitor:
    """Watches input folders, matches files, and queues them for unattended merging."""
    
    SUPPORTED_EXTENSIONS = ('.mp4', '.mkv', '.avi', '.mov')
    
    def __init__(self, config_manager, queue_manager, ffmpeg_runner):
        self.config = config_manager
        self.queue_manager = queue_manager
        self.runner = ffmpeg_runner
        
        self.active = False
        self.monitor_thread = None
        
        # Track file sizes to ensure they are fully copied (settling check)
        # {file_path: (last_size, stable_ticks)}
        self.file_size_history = {}
        
        # Keep track of files queued during this session
        self.session_queued_pairs = set() 
        
    def get_similarity(self, name1, name2):
        """Computes similarity ratio between two filenames."""
        # Normalize names (lowercase, remove extension)
        n1 = os.path.splitext(name1.lower())[0]
        n2 = os.path.splitext(name2.lower())[0]
        
        if HAS_LEVENSHTEIN:
            return Levenshtein.ratio(n1, n2)
        else:
            return difflib.SequenceMatcher(None, n1, n2).ratio()
            
    def is_file_stable(self, file_path):
        """Checks if a file is finished writing by monitoring its size over consecutive polls."""
        try:
            current_size = os.path.getsize(file_path)
        except Exception:
            return False  # Cannot read file (locked or copy in progress)
            
        if file_path not in self.file_size_history:
            self.file_size_history[file_path] = (current_size, 0)
            return False
            
        last_size, ticks = self.file_size_history[file_path]
        if current_size == last_size:
            ticks += 1
            self.file_size_history[file_path] = (current_size, ticks)
            # Must remain the same size for at least 2 ticks (10 seconds)
            return ticks >= 2
        else:
            # Size changed, reset ticks
            self.file_size_history[file_path] = (current_size, 0)
            return False

    def scan_and_process(self):
        """Scans input directories, matches files, and queues merge operations."""
        logging.debug("Starting folder monitoring scan...")
        
        video_dir = self.config.config["video_input_dir"]
        audio_dir = self.config.config["audio_input_dir"]
        output_dir = self.config.config["output_dir"]
        
        if not os.path.exists(video_dir) or not os.path.exists(audio_dir):
            logging.error("Input directories do not exist. Skipping scan.")
            return
            
        # 1. List files in both directories
        try:
            video_files = [f for f in os.listdir(video_dir) if f.lower().endswith(self.SUPPORTED_EXTENSIONS)]
            audio_files = [f for f in os.listdir(audio_dir) if f.lower().endswith(self.SUPPORTED_EXTENSIONS)]
        except Exception as e:
            logging.error(f"Error scanning directories: {e}")
            return
            
        # 2. Filter stable video files
        stable_video_paths = []
        for vf in video_files:
            full_path = os.path.join(video_dir, vf)
            if self.is_file_stable(full_path):
                stable_video_paths.append(full_path)
                
        # 3. Filter stable audio files
        stable_audio_paths = []
        for af in audio_files:
            full_path = os.path.join(audio_dir, af)
            if self.is_file_stable(full_path):
                stable_audio_paths.append(full_path)
                
        if not stable_video_paths:
            logging.debug("No stable video files found to process.")
            return
            
        # Retrieve preferred language from settings (default to "und" or "spa"/"hin")
        preferred_lang = self.config.config.get("preferred_language", "und").lower()
        
        # 4. Attempt to match files
        for video_path in stable_video_paths:
            v_name = os.path.basename(video_path)
            
            best_match_path = None
            best_score = 0.0
            
            for audio_path in stable_audio_paths:
                a_name = os.path.basename(audio_path)
                score = self.get_similarity(v_name, a_name)
                if score > best_score:
                    best_score = score
                    best_match_path = audio_path
            
            # Minimum similarity threshold of 50%
            if best_match_path and best_score >= 0.50:
                a_name = os.path.basename(best_match_path)
                pair_key = (video_path, best_match_path)
                
                # Check if this pair is already in queue in memory
                if pair_key in self.session_queued_pairs:
                    continue
                    
                logging.info(f"Matched files: video='{v_name}' audio='{a_name}' (Score: {best_score:.2f})")
                
                # Analyze streams to find language
                try:
                    audio_info = self.runner.get_media_info(best_match_path)
                    audio_streams = audio_info.get("audio_streams", [])
                    
                    if not audio_streams:
                        logging.warning(f"No audio streams found in matched file: {a_name}")
                        continue
                        
                    # Find preferred language or default
                    selected_stream_idx = 0
                    selected_lang = "und"
                    
                    # Search for preferred language
                    found_preferred = False
                    for stream in audio_streams:
                        lang = stream.get("language", "und").lower()
                        if preferred_lang != "und" and (preferred_lang in lang or lang in preferred_lang):
                            selected_stream_idx = stream["index"]
                            selected_lang = lang
                            found_preferred = True
                            break
                            
                    # If not found, use first audio stream
                    if not found_preferred:
                        # Find stream index mapping
                        # (Note that get_media_info stream index is the actual stream index from ffprobe)
                        # We need the relative audio index or the absolute index?
                        # In run_merge, we pass mapping like -map 1:a:relative_idx.
                        # Wait, let's see. In ffmpeg_runner.py, we mapped with "-map 1:a:{audio_stream_idx}".
                        # The relative index of the audio stream is its index in the audio_streams list!
                        # Let's verify. Yes, "-map 1:a:0" maps the 1st audio stream, "-map 1:a:1" maps the 2nd.
                        # So selected_stream_idx should be the relative index (index in the audio_streams list).
                        # Let's check:
                        relative_idx = 0
                        for i, stream in enumerate(audio_streams):
                            lang = stream.get("language", "und").lower()
                            if preferred_lang != "und" and (preferred_lang in lang or lang in preferred_lang):
                                relative_idx = i
                                selected_lang = lang
                                found_preferred = True
                                break
                        if not found_preferred:
                            relative_idx = 0
                            selected_lang = audio_streams[0].get("language", "und")
                            
                    # Clean up language label for filename
                    clean_lang = selected_lang.split('-')[0].strip()
                    if not clean_lang or clean_lang == "und":
                        clean_lang = "audio"
                        
                    # Build output file name
                    v_base = os.path.splitext(v_name)[0]
                    # MovieName_[PreferredLanguage]_HQ.mkv
                    out_filename = f"{v_base}_{clean_lang}_HQ.mkv"
                    out_path = os.path.join(output_dir, out_filename)
                    
                    # Check if output already exists (Skip processed files)
                    if os.path.exists(out_path):
                        logging.debug(f"Output file already exists, skipping: {out_filename}")
                        continue
                        
                    # Setup options
                    options = {
                        "audio_stream_index": relative_idx,
                        "audio_delay": 0.0,
                        "copy_video": True,
                        "copy_audio": True,
                        "subtitle_option": "all"
                    }
                    
                    # Queue the job
                    success, job_id = self.queue_manager.add_job(
                        video_path=video_path,
                        audio_path=best_match_path,
                        output_path=out_path,
                        options=options
                    )
                    
                    if success:
                        self.session_queued_pairs.add(pair_key)
                        logging.info(f"Automatically queued merge job for {v_base}")
                        
                except Exception as e:
                    logging.error(f"Error preparing automatic merge for {v_name}: {e}")

    def start(self):
        """Starts the folder monitor background scanning loop."""
        if self.active:
            return
            
        self.active = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, name="FolderMonitorThread", daemon=True)
        self.monitor_thread.start()
        logging.info("Folder monitoring monitor thread started.")
        
    def stop(self):
        """Stops the folder monitor scanning loop."""
        self.active = False
        logging.info("Stopping folder monitor thread.")
        
    def _monitor_loop(self):
        """Continuous scanning loop with size settling delays."""
        while self.active:
            try:
                self.scan_and_process()
            except Exception as e:
                logging.error(f"Error in folder monitor scan loop: {e}")
            
            # Poll every 5 seconds
            time.sleep(5.0)
