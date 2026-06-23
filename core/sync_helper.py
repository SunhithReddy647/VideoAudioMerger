import os
import subprocess
import wave
import logging
import numpy as np
import threading

class SyncHelper:
    """Provides waveform comparisons and cross-correlation based automatic delay detection."""
    
    def __init__(self, config_manager):
        self.config = config_manager
        
    def extract_audio_clip(self, file_path, audio_stream_idx, output_wav, start_time=120, duration=30):
        """Extracts a mono 8kHz WAV audio clip from a file at a specific offset."""
        ffmpeg_path = self.config.get_ffmpeg_path()
        if not ffmpeg_path or not os.path.exists(ffmpeg_path):
            raise FileNotFoundError("FFmpeg path not configured.")
            
        cmd = [
            ffmpeg_path, "-y",
            "-ss", str(start_time),
            "-i", file_path,
            "-map", f"0:a:{audio_stream_idx}",
            "-t", str(duration),
            "-ac", "1",
            "-ar", "8000",
            "-c:a", "pcm_s16le",
            output_wav
        ]
        
        # Hide command window on Windows
        startupinfo = None
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
        logging.info(f"Extracting sync audio clip from {os.path.basename(file_path)}...")
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            startupinfo=startupinfo
        )
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            err_msg = stderr.decode('utf-8', errors='ignore')
            logging.error(f"Failed to extract audio clip: {err_msg}")
            raise RuntimeError(f"FFmpeg audio extraction failed: {err_msg}")

    def read_wav(self, path):
        """Reads mono WAV file and returns signal array and frame rate."""
        with wave.open(path, 'rb') as w:
            params = w.getparams()
            if params.nchannels != 1:
                raise ValueError("WAV file must be mono.")
            frames = w.readframes(params.nframes)
            data = np.frombuffer(frames, dtype=np.int16)
            return data.astype(np.float32), params.framerate

    def calculate_sync_offset(self, wav_path_a, wav_path_b, max_lag_sec=10):
        """
        Uses cross-correlation to find the delay of audio B relative to audio A.
        Returns suggested offset in seconds and correlation arrays for plotting.
        """
        data_a, rate_a = self.read_wav(wav_path_a)
        data_b, rate_b = self.read_wav(wav_path_b)
        
        if rate_a != rate_b:
            raise ValueError("Sample rates do not match.")
            
        rate = rate_a
        
        # Normalize signals
        sig_a = data_a - np.mean(data_a)
        std_a = np.std(sig_a)
        if std_a > 0:
            sig_a /= std_a
            
        sig_b = data_b - np.mean(data_b)
        std_b = np.std(sig_b)
        if std_b > 0:
            sig_b /= std_b
            
        # Limit search space to max_lag_sec to speed up correlate and avoid false alignments
        max_lag_samples = int(max_lag_sec * rate)
        
        # Perform cross correlation
        # Mode='full' outputs size len(sig_a) + len(sig_b) - 1
        # Argmax gives the index of peak correlation
        logging.info("Calculating cross-correlation between audio clips...")
        corr = np.correlate(sig_a, sig_b, mode='full')
        
        # Central index representing 0 delay
        center_idx = len(sig_b) - 1
        
        # Slice correlation to max search space
        start_search = max(0, center_idx - max_lag_samples)
        end_search = min(len(corr), center_idx + max_lag_samples + 1)
        
        search_corr = corr[start_search:end_search]
        peak_idx_search = np.argmax(search_corr)
        
        # Convert back to index in corr
        peak_idx = start_search + peak_idx_search
        
        # Lag of B relative to A: positive lag means B is delayed relative to A.
        lag = peak_idx - center_idx
        offset_seconds = lag / rate
        
        # Generate time vector for signal plotting (downsample for GUI performance)
        downsample_factor = 10
        times = np.arange(0, len(data_a)) / rate
        
        return {
            "offset_seconds": offset_seconds,
            "times": times[::downsample_factor],
            "sig_a": data_a[::downsample_factor],
            "sig_b": data_b[::downsample_factor],
            "sample_rate": rate
        }

    def run_auto_detect_thread(self, video_file, video_audio_idx, audio_file, audio_stream_idx, on_complete, on_error):
        """Runs the entire extraction and cross-correlation process in a background thread."""
        def worker():
            temp_dir = os.path.dirname(self.config.config_path)
            temp_wav_a = os.path.join(temp_dir, "temp_sync_a.wav")
            temp_wav_b = os.path.join(temp_dir, "temp_sync_b.wav")
            
            try:
                # Extract 30 seconds of audio from 2 minutes (120s) into both files
                self.extract_audio_clip(video_file, video_audio_idx, temp_wav_a, start_time=120, duration=30)
                self.extract_audio_clip(audio_file, audio_stream_idx, temp_wav_b, start_time=120, duration=30)
                
                # Perform correlation
                res = self.calculate_sync_offset(temp_wav_a, temp_wav_b)
                
                # Clean up files
                for p in [temp_wav_a, temp_wav_b]:
                    if os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass
                            
                on_complete(res)
                
            except Exception as e:
                logging.error(f"Error in automatic sync detection: {e}")
                # Clean up files
                for p in [temp_wav_a, temp_wav_b]:
                    if os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass
                on_error(str(e))
                
        t = threading.Thread(target=worker, name="SyncDetectionThread", daemon=True)
        t.start()
