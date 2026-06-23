import os
import sys
import unittest
import tempfile
import shutil

# Ensure ROOT_DIR is in path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.config_manager import ConfigManager
from core.folder_monitor import FolderMonitor
from core.queue_manager import QueueManager
from core.ffmpeg_runner import FFmpegRunner

class TestVideoAudioMerger(unittest.TestCase):
    
    def setUp(self):
        # Create a temp directory for workspace mocking
        self.test_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        # Clean up temp files
        shutil.rmtree(self.test_dir)

    def test_config_manager_creation(self):
        """Verifies that config manager initializes correctly and creates the default folders."""
        config = ConfigManager(self.test_dir)
        
        # Check files
        self.assertTrue(os.path.exists(config.config_path), "config.json should be created.")
        
        # Check default paths
        self.assertEqual(config.config["video_input_dir"], os.path.join(self.test_dir, "input", "video"))
        self.assertEqual(config.config["audio_input_dir"], os.path.join(self.test_dir, "input", "audio_source"))
        self.assertEqual(config.config["output_dir"], os.path.join(self.test_dir, "output"))
        self.assertEqual(config.config["logs_dir"], os.path.join(self.test_dir, "logs"))
        
        # Check folder creation
        self.assertTrue(os.path.exists(config.config["video_input_dir"]), "Video input dir should exist.")
        self.assertTrue(os.path.exists(config.config["audio_input_dir"]), "Audio input dir should exist.")
        self.assertTrue(os.path.exists(config.config["output_dir"]), "Output dir should exist.")
        self.assertTrue(os.path.exists(config.config["logs_dir"]), "Logs dir should exist.")
        
    def test_filename_similarity_matching(self):
        """Verifies similarity scoring is working between video and audio names."""
        config = ConfigManager(self.test_dir)
        # Mock dependencies for FolderMonitor initialization
        runner = FFmpegRunner(config)
        queue_mgr = QueueManager(runner, config)
        monitor = FolderMonitor(config, queue_mgr, runner)
        
        # Exact Match
        self.assertGreaterEqual(monitor.get_similarity("MyMovie_2026.mp4", "mymovie_2026.mkv"), 0.99)
        
        # High Similarity Match
        score1 = monitor.get_similarity("MovieTitle_1080p_HQ_Remux.mp4", "MovieTitle_Preferred_Audio.mkv")
        self.assertGreaterEqual(score1, 0.50, "Files with same title but different qualities should match above 50%")
        
        # Dissimilar files should not match
        score2 = monitor.get_similarity("Inception.mp4", "The_Matrix.mkv")
        self.assertLess(score2, 0.50, "Unrelated movies should have a low matching score.")

    def test_queue_manager_add_and_list(self):
        """Verifies that jobs can be successfully queued, tracked, and reported."""
        config = ConfigManager(self.test_dir)
        runner = FFmpegRunner(config)
        queue_mgr = QueueManager(runner, config)
        
        video_p = os.path.join(self.test_dir, "movie.mp4")
        audio_p = os.path.join(self.test_dir, "audio.mkv")
        output_p = os.path.join(self.test_dir, "out.mkv")
        
        options = {
            "audio_stream_index": 0,
            "audio_delay": 2.5,
            "copy_video": True,
            "copy_audio": True,
            "subtitle_option": "all"
        }
        
        # Add to queue
        success, job_id = queue_mgr.add_job(video_p, audio_p, output_p, options)
        self.assertTrue(success)
        self.assertTrue(job_id.startswith("job_"))
        
        # Check job in memory list
        jobs = queue_mgr.get_jobs_list()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["video_path"], video_p)
        self.assertEqual(jobs[0]["audio_path"], audio_p)
        self.assertIn(jobs[0]["status"], ["Pending", "Processing", "Failed"])
        
        # Check CSV reporting initialization
        self.assertTrue(os.path.exists(queue_mgr.csv_path), "CSV report file should exist.")

if __name__ == "__main__":
    unittest.main()
