import os
import csv
import logging
import threading
import time
from datetime import datetime
from core.notifier import Notifier

class QueueManager:
    """Manages sequential queue of merge jobs in a background worker thread."""
    
    def __init__(self, ffmpeg_runner, config_manager):
        self.runner = ffmpeg_runner
        self.config = config_manager
        self.jobs = []
        self.active_job = None
        self.lock = threading.Lock()
        self.worker_thread = None
        self.running = False
        
        # Callbacks
        self.on_queue_changed = None      # Called when queue list is updated
        self.on_job_progress = None       # Called with (job_id, percentage, speed_msg)
        self.on_job_completed = None      # Called with (job_id, success, message)
        
        self.csv_path = os.path.join(self.config.config["logs_dir"], "jobs_report.csv")
        self.init_csv_report()
        
    def init_csv_report(self):
        """Creates the job report CSV with headers if it doesn't exist."""
        os.makedirs(os.path.dirname(self.csv_path), exist_ok=True)
        if not os.path.exists(self.csv_path):
            try:
                with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Timestamp", "Video File", "Audio File", "Output File", "Status", "Duration (s)", "Processing Time (s)", "Error Message"])
            except Exception as e:
                logging.error(f"Failed to initialize CSV report: {e}")
                
    def log_job_to_csv(self, video_file, audio_file, output_file, status, duration, processing_time, error_msg=""):
        """Logs a completed/failed job to the CSV report."""
        try:
            with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    os.path.basename(video_file),
                    os.path.basename(audio_file),
                    os.path.basename(output_file),
                    status,
                    f"{duration:.1f}",
                    f"{processing_time:.1f}",
                    error_msg
                ])
        except Exception as e:
            logging.error(f"Failed to log job to CSV: {e}")
            
    def add_job(self, video_path, audio_path, output_path, options):
        """Adds a job to the processing queue."""
        with self.lock:
            # Check if job is already in queue (same video & audio path)
            for job in self.jobs:
                if job["video_path"] == video_path and job["audio_path"] == audio_path:
                    if job["status"] in ["Pending", "Processing"]:
                        return False, "Job is already in queue."
            
            job_id = f"job_{int(time.time() * 1000)}"
            job = {
                "id": job_id,
                "video_path": video_path,
                "audio_path": audio_path,
                "output_path": output_path,
                "options": options,
                "status": "Pending",
                "progress": 0.0,
                "speed": "Waiting...",
                "error_message": "",
                "added_at": datetime.now()
            }
            self.jobs.append(job)
            logging.info(f"Added job {job_id} to queue: {os.path.basename(video_path)}")
            
        if self.on_queue_changed:
            self.on_queue_changed()
            
        self.start_worker()
        return True, job_id
        
    def start_worker(self):
        """Starts the background worker thread if not already running."""
        with self.lock:
            if not self.running:
                self.running = True
                self.worker_thread = threading.Thread(target=self._worker_loop, name="QueueWorkerThread", daemon=True)
                self.worker_thread.start()
                logging.info("Background queue worker thread started.")
                
    def stop_worker(self):
        """Stops the worker loop (does not kill active subprocess instantly, but prevents new ones)."""
        with self.lock:
            self.running = False
            logging.info("Stopping background queue worker thread.")
            
    def clear_completed_jobs(self):
        """Removes completed/failed jobs from the memory list."""
        with self.lock:
            self.jobs = [j for j in self.jobs if j["status"] in ["Pending", "Processing"]]
        if self.on_queue_changed:
            self.on_queue_changed()
            
    def get_jobs_list(self):
        """Returns a copy of the current jobs list."""
        with self.lock:
            return list(self.jobs)
            
    def _worker_loop(self):
        """Background loop that processes jobs sequentially."""
        while True:
            # Check if running
            with self.lock:
                if not self.running:
                    break
                    
                # Find the next pending job
                self.active_job = None
                for job in self.jobs:
                    if job["status"] == "Pending":
                        self.active_job = job
                        break
                        
                if not self.active_job:
                    # No pending jobs, worker goes idle
                    self.running = False
                    logging.info("No more pending jobs in queue. Worker thread sleeping.")
                    break
                    
                # Update status of active job
                self.active_job["status"] = "Processing"
                
            if self.on_queue_changed:
                self.on_queue_changed()
                
            # Process the job outside lock to keep other operations responsive
            self._process_job(self.active_job)
            
            # Pause briefly between jobs
            time.sleep(0.5)
            
    def _process_job(self, job):
        """Executes a single merge job."""
        video_file = job["video_path"]
        audio_file = job["audio_path"]
        output_file = job["output_path"]
        options = job["options"]
        
        logging.info(f"Processing job {job['id']}: video='{os.path.basename(video_file)}' audio='{os.path.basename(audio_file)}'")
        
        # 1. Skip if already processed
        if os.path.exists(output_file):
            logging.info(f"Output file already exists, skipping: {output_file}")
            job["status"] = "Completed"
            job["progress"] = 100.0
            job["speed"] = "Skipped (Exists)"
            self.log_job_to_csv(video_file, audio_file, output_file, "Skipped", 0.0, 0.0, "File already exists")
            if self.on_job_completed:
                self.on_job_completed(job["id"], True, "Output file already exists. Skipped.")
            if self.on_queue_changed:
                self.on_queue_changed()
            return
            
        start_time = time.time()
        video_duration = 0.0
        
        # Probing video file for stats reporting
        try:
            video_info = self.runner.get_media_info(video_file)
            video_duration = video_info["duration"]
        except Exception as e:
            logging.warning(f"Could not probe video file duration for queue reporting: {e}")
            
        def progress_cb(pct, done, total):
            job["progress"] = pct
            if self.on_job_progress:
                self.on_job_progress(job["id"], pct, job["speed"])
                
        def status_cb(msg):
            job["speed"] = msg
            if self.on_job_progress:
                self.on_job_progress(job["id"], job["progress"], msg)
                
        # Run FFmpeg
        try:
            success, message = self.runner.run_merge(
                video_file=video_file,
                audio_file=audio_file,
                output_file=output_file,
                config_options=options,
                progress_callback=progress_cb,
                status_callback=status_cb
            )
        except Exception as e:
            success = False
            message = str(e)
            logging.error(f"Error executing queue job: {e}")
        
        processing_time = time.time() - start_time
        
        # Update final status
        if success:
            job["status"] = "Completed"
            job["progress"] = 100.0
            job["speed"] = "Finished"
            self.config.add_recent_project(video_file, audio_file, output_file)
            self.log_job_to_csv(video_file, audio_file, output_file, "Completed", video_duration, processing_time)
            
            # Send Notification
            movie_name = os.path.splitext(os.path.basename(video_file))[0]
            Notifier.send_notification(
                "Merge Completed Successfully",
                f"Merged movie: {movie_name}"
            )
        else:
            job["status"] = "Failed"
            job["error_message"] = message
            job["speed"] = "Error"
            self.log_job_to_csv(video_file, audio_file, output_file, "Failed", video_duration, processing_time, message)
            
            # Send Notification
            movie_name = os.path.splitext(os.path.basename(video_file))[0]
            Notifier.send_notification(
                "Merge Failed",
                f"Failed to merge {movie_name}: {message[:60]}"
            )
            
        if self.on_job_completed:
            self.on_job_completed(job["id"], success, message)
            
        if self.on_queue_changed:
            self.on_queue_changed()
