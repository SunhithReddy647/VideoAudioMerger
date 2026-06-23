import os
import subprocess
import json
import logging
import re
import threading
import time

class FFmpegRunner:
    """Handles communication with FFmpeg and FFprobe binaries."""
    
    def __init__(self, config_manager):
        self.config = config_manager
        
    def get_ffmpeg_path(self):
        return self.config.get_ffmpeg_path()
        
    def get_ffprobe_path(self):
        return self.config.get_ffprobe_path()
        
    def check_binaries(self):
        """Verifies if both ffmpeg and ffprobe paths exist and are executable."""
        ffmpeg_path = self.get_ffmpeg_path()
        ffprobe_path = self.get_ffprobe_path()
        
        if not ffmpeg_path or not os.path.exists(ffmpeg_path):
            return False, "FFmpeg path is invalid or not set."
        if not ffprobe_path or not os.path.exists(ffprobe_path):
            return False, "FFprobe path is invalid or not set."
        return True, "Binaries found."

    def get_media_info(self, file_path):
        """Probes a media file and returns details of its streams and duration."""
        is_ok, msg = self.check_binaries()
        if not is_ok:
            raise FileNotFoundError(msg)
            
        ffprobe_cmd = [
            self.get_ffprobe_path(),
            "-v", "error",
            "-show_format",
            "-show_streams",
            "-of", "json",
            file_path
        ]
        
        try:
            # On Windows, hide command window
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
            process = subprocess.Popen(
                ffprobe_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                startupinfo=startupinfo
            )
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                raise RuntimeError(f"FFprobe failed: {stderr}")
                
            data = json.loads(stdout)
            
            # Format and return parsed info
            duration = float(data.get("format", {}).get("duration", 0.0))
            
            video_streams = []
            audio_streams = []
            subtitle_streams = []
            
            for stream in data.get("streams", []):
                codec_type = stream.get("codec_type")
                index = int(stream.get("index", 0))
                codec_name = stream.get("codec_name", "unknown")
                
                tags = stream.get("tags", {})
                language = tags.get("language", "und")
                title = tags.get("title", f"Stream #{index}")
                
                if codec_type == "video":
                    width = stream.get("width", 0)
                    height = stream.get("height", 0)
                    r_frame_rate = stream.get("r_frame_rate", "0/0")
                    fps = 0.0
                    if "/" in r_frame_rate:
                        try:
                            num, den = map(float, r_frame_rate.split("/"))
                            if den != 0:
                                fps = num / den
                        except ValueError:
                            pass
                    
                    video_streams.append({
                        "index": index,
                        "codec": codec_name,
                        "resolution": f"{width}x{height}",
                        "fps": round(fps, 2),
                        "bitrate": stream.get("bit_rate")
                    })
                    
                elif codec_type == "audio":
                    channels = stream.get("channels", 2)
                    audio_streams.append({
                        "index": index,
                        "codec": codec_name,
                        "language": language,
                        "channels": channels,
                        "title": title,
                        "bitrate": stream.get("bit_rate")
                    })
                    
                elif codec_type == "subtitle":
                    subtitle_streams.append({
                        "index": index,
                        "codec": codec_name,
                        "language": language,
                        "title": title
                    })
            
            # Fallback for duration if format duration is missing
            if duration <= 0:
                for s in data.get("streams", []):
                    d = float(s.get("duration", 0.0))
                    if d > duration:
                        duration = d
                        
            return {
                "file_path": file_path,
                "file_name": os.path.basename(file_path),
                "duration": duration,
                "video_streams": video_streams,
                "audio_streams": audio_streams,
                "subtitle_streams": subtitle_streams
            }
            
        except Exception as e:
            logging.error(f"Failed to probe file {file_path}: {e}")
            raise e

    def run_merge(self, video_file, audio_file, output_file, config_options, progress_callback=None, status_callback=None):
        """
        Executes FFmpeg to merge high quality video and preferred language audio.
        Supports delay, subtitle mapping, stream copying.
        Runs synchronously. Call in a background thread to prevent UI freezing.
        
        config_options = {
            "audio_stream_index": int,     # index of audio stream in audio_file
            "audio_delay": float,          # positive or negative audio delay in seconds
            "copy_video": bool,            # stream copy video
            "copy_audio": bool,            # stream copy audio
            "subtitle_option": str,        # "none", "video", "audio", "all"
        }
        """
        is_ok, msg = self.check_binaries()
        if not is_ok:
            raise FileNotFoundError(msg)
            
        audio_stream_idx = config_options.get("audio_stream_index", 0)
        delay = config_options.get("audio_delay", 0.0)
        copy_video = config_options.get("copy_video", True)
        copy_audio = config_options.get("copy_audio", True)
        subtitle_option = config_options.get("subtitle_option", "none")
        
        # Get target duration for progress tracking (duration of video file)
        try:
            video_info = self.get_media_info(video_file)
            target_duration = video_info["duration"]
        except Exception as e:
            target_duration = 0.0
            logging.warning(f"Could not retrieve video duration: {e}")
            
        # Build command:
        # ffmpeg -y [delay_inputs] -i [video_file] -i [audio_file] -map ...
        cmd = [self.get_ffmpeg_path(), "-y"]
        
        # Apply delay logic using -itsoffset.
        # Positive delay: Audio delayed relative to video. Apply to audio file input.
        # Negative delay: Video delayed relative to audio. Apply to video file input.
        if delay > 0:
            cmd.extend(["-i", video_file])
            cmd.extend(["-itsoffset", f"{delay}", "-i", audio_file])
            video_input_idx = 0
            audio_input_idx = 1
        elif delay < 0:
            cmd.extend(["-itsoffset", f"{abs(delay)}", "-i", video_file])
            cmd.extend(["-i", audio_file])
            video_input_idx = 0
            audio_input_idx = 1
        else:
            cmd.extend(["-i", video_file])
            cmd.extend(["-i", audio_file])
            video_input_idx = 0
            audio_input_idx = 1
            
        # Add progress reporting via pipe
        cmd.extend(["-progress", "pipe:1", "-nostats"])
        
        # Map video stream from video file
        cmd.extend(["-map", f"{video_input_idx}:v:0"])
        
        # Map selected audio stream from audio file
        cmd.extend(["-map", f"{audio_input_idx}:a:{audio_stream_idx}"])
        
        # Handle subtitles
        if subtitle_option == "video":
            cmd.extend(["-map", f"{video_input_idx}:s?"])
        elif subtitle_option == "audio":
            cmd.extend(["-map", f"{audio_input_idx}:s?"])
        elif subtitle_option == "all":
            cmd.extend(["-map", f"{video_input_idx}:s?"])
            cmd.extend(["-map", f"{audio_input_idx}:s?"])
            
        # Set codecs
        if copy_video:
            cmd.extend(["-c:v", "copy"])
        else:
            # Re-encode video using libx264 as fallback
            cmd.extend(["-c:v", "libx264", "-preset", "fast", "-crf", "18"])
            
        if copy_audio:
            cmd.extend(["-c:a", "copy"])
        else:
            # Re-encode audio to AAC
            cmd.extend(["-c:a", "aac", "-b:a", "256k"])
            
        # Subtitle codec
        cmd.extend(["-c:s", "copy"])
        
        # Add output file
        cmd.append(output_file)
        
        logging.info(f"Running FFmpeg merge command: {' '.join(cmd)}")
        if status_callback:
            status_callback("Starting FFmpeg process...")
            
        # Start FFmpeg process
        startupinfo = None
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            startupinfo=startupinfo
        )
        
        # Capture stderr and stdout in separate threads or monitor stdout for progress
        error_log = []
        
        def monitor_stderr():
            for line in process.stderr:
                err_line = line.strip()
                if err_line:
                    error_log.append(err_line)
                    # Don't flood main log, but log warnings/errors
                    if "Error" in err_line or "Invalid" in err_line:
                        logging.warning(f"FFmpeg stderr: {err_line}")

        stderr_thread = threading.Thread(target=monitor_stderr, name="FFmpegStderrMonitor", daemon=True)
        stderr_thread.start()
        
        try:
            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue
                    
                # Parsing progress lines
                # Format:
                # out_time_us=5000000 (microseconds)
                # speed=1.5x
                # progress=continue/end
                if line.startswith("out_time_us="):
                    try:
                        time_us = int(line.split("=")[1])
                        seconds_done = time_us / 1000000.0
                        if target_duration > 0:
                            pct = min(100.0, (seconds_done / target_duration) * 100.0)
                            if progress_callback:
                                progress_callback(pct, seconds_done, target_duration)
                    except Exception:
                        pass
                elif line.startswith("speed="):
                    speed_str = line.split("=")[1]
                    if status_callback:
                        status_callback(f"Merging... Speed: {speed_str}")
                        
            # Wait for process to complete
            process.wait()
            
            if process.returncode == 0:
                logging.info("FFmpeg merge completed successfully.")
                if progress_callback:
                    progress_callback(100.0, target_duration, target_duration)
                if status_callback:
                    status_callback("Merge successful!")
                return True, "Success"
            else:
                err_summary = "\n".join(error_log[-5:]) if error_log else "Unknown error."
                logging.error(f"FFmpeg failed with return code {process.returncode}: {err_summary}")
                if status_callback:
                    status_callback(f"Failed with exit code {process.returncode}")
                return False, f"FFmpeg failed (Code {process.returncode}): {err_summary}"
                
        except Exception as e:
            logging.error(f"Exception during FFmpeg merge: {e}")
            if status_callback:
                status_callback("Error executing merge.")
            # Kill process if active
            if process.poll() is None:
                process.kill()
            return False, str(e)
