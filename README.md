# Video Audio Merger (Pro Edition)

A professional, state-of-the-art Python desktop application designed to merge high-quality video files with preferred audio streams. Featuring a modern dark-themed user interface, background processing, automatic waveform alignment, unattended folder monitoring, and automatic matching.

---

## 🚀 Key Features

*   **Premium CustomTkinter UI**: Sleek, glassmorphic dark-mode design with smooth widgets, hover micro-animations, and responsive layout.
*   **Intuitive Drag & Drop**: Drop video and audio files directly into files cards to load them instantly (powered by `tkinterdnd2`).
*   **Detailed Media Probing**: Auto-extracts metadata including stream indices, codecs, resolutions, frame rates, channel counts, languages, and titles.
*   **Waveform Auto-Sync Helper**: Dynamically computes audio delays. Extracts samples from video/audio streams and uses **NumPy cross-correlation** to find the exact offset in seconds, displaying alignment waveforms visually.
*   **Sequential Queue Worker**: Queue up multiple merging jobs. The background queue processor runs tasks sequentially without locking the GUI, providing live speed (e.g., `45.2x`), progress bar, and ETA.
*   **Smart Folder Monitor**: Watch input directories for automatic merges. Automatically matches newly added videos and audios based on string similarity (using Levenshtein distance), matches settings, and runs merges hands-free.
*   **Comprehensive Logging**: Monitor runtime progress in a live scrollable log terminal inside the app or inspect standard logging files on disk.
*   **Reporting & Alerts**: Automatically logs merged status, processing duration, and metadata to a `jobs_report.csv` file, and raises system push notifications on completion.

---

## 📁 Repository Structure

The project has a modular, well-separated architecture splitting core backend logic, user interface tabs, and utility components:

```text
├── core/
│   ├── config_manager.py     # Handles configuration loading, directory setup, and auto-detecting FFmpeg.
│   ├── ffmpeg_runner.py      # Probes media tracks and manages background sub-processes for FFmpeg execution.
│   ├── folder_monitor.py     # Scans directories, rates filename match similarity, and queues merging processes.
│   ├── notifier.py           # Sends cross-platform desktop notifications.
│   ├── queue_manager.py      # Orchestrates the sequential background job worker and handles CSV logging.
│   └── sync_helper.py        # Performs PCM audio extraction and cross-correlation similarity alignment.
│
├── gui/
│   ├── app.py                # Main application frame layout and Tab View controller.
│   ├── batch_tab.py          # UI for monitoring and managing the background job queue.
│   ├── logs_tab.py           # Real-time console terminal log streaming interface.
│   ├── monitor_tab.py        # UI for starting/stopping folder monitor scans and displaying current matches.
│   ├── settings_tab.py       # Configuration settings for system paths, language priorities, and logs.
│   ├── single_tab.py         # Advanced single-file workspace card with waveform sync visual popups.
│   └── theme.py              # Visual constants, color palette codes, and reusable styled widgets.
│
├── utils/
│   └── logger.py             # Custom logging handlers routing debug outputs to disk and the live GUI queue.
│
├── run.py                    # Entry point of the application.
├── verify_merger.py          # Automated unit test suite verifying configurations, matches, and queues.
├── requirements.txt          # Python external library dependencies list.
└── .gitignore                # Git ignore patterns for temporary directories, caches, and raw binaries.
```

---

## 🛠️ Installation & Setup

### Prerequisites

1.  **Python 3.8+** must be installed on your system.
2.  **FFmpeg & FFprobe**:
    *   **Option A (Recommended)**: Place `ffmpeg.exe` and `ffprobe.exe` binaries directly into the project's root folder. The application auto-detects them immediately.
    *   **Option B**: Install FFmpeg globally and add it to your system Environment `PATH`.
    *   **Option C**: Specify custom absolute paths in the application's **Settings Tab**.

### Step-by-Step Installation

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/your-username/video-audio-merger.git
    cd video-audio-merger
    ```

2.  **Create and Activate a Virtual Environment** (optional but highly recommended):
    *   **Windows**:
        ```bash
        python -m venv venv
        venv\Scripts\activate
        ```
    *   **macOS / Linux**:
        ```bash
        python3 -m venv venv
        source venv/bin/activate
        ```

3.  **Install Required Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

    > ⚠️ **Note on Drag-and-Drop (`tkinterdnd2`)**: On some custom Windows/Linux installations, if drag-and-drop throws missing binary errors, install the universal wheel:
    > ```bash
    > pip install tkinterdnd2-universal
    > ```

---

## 🎮 How to Use

Run the main file to start the GUI:
```bash
python run.py
```

### 1. Single Merge Tab
*   Drag and drop (or browse) your high-quality video and preferred audio files into their respective cards.
*   Once probed, select the desired **Audio Track** and **Subtitle** copy instructions.
*   If the audio and video tracks are out of sync:
    1. Click **Auto-Sync Detect**.
    2. The program will extract wave samples in the background, correlate them, and present a waveform matching plot.
    3. Click **Apply Delay** to load the computed timing offset (positive or negative) back into the main tab automatically.
*   Configure the output path, then click **Start Merge** to begin right away, or **Add to Queue** to defer processing.

### 2. Batch Queue Tab
*   Allows you to manage multiple queued merging operations.
*   Click **Start Queue** to begin processing jobs sequentially in the background.
*   Shows live ETA, completion status, speed factors, and has options to clear finished items.

### 3. Folder Monitor Tab
*   Specify input directories for videos and audios, set the scan target folder, and configure a preferred default language.
*   Click **Start Monitoring** to spin up a background folder watcher.
*   The monitor checks files as they finish copying (verifying file stability) and pairs files by scoring filename similarities. It automatically queues matches that score 50% or above.

### 4. Settings & Logs Tabs
*   **Settings**: Customize FFmpeg pathways, logs directories, default inputs/outputs, preferred audio code priorities, and visual appearance themes.
*   **Logs**: Check execution histories and debug logs in real time.

---

## 🧪 Running Unit Tests

The project comes with a unit test suite to verify configuration bindings, matching ratios, and queue managers. Run them using standard Python `unittest`:

```bash
python -m unittest verify_merger.py
```

---

## 📝 Configuration File (`config.json`)

On startup, the application creates a `config.json` in the root folder containing local preferences:
```json
{
    "ffmpeg_path": "C:\\path\\to\\ffmpeg.exe",
    "ffprobe_path": "C:\\path\\to\\ffprobe.exe",
    "video_input_dir": "C:\\path\\to\\input\\video",
    "audio_input_dir": "C:\\path\\to\\input\\audio_source",
    "output_dir": "C:\\path\\to\\output",
    "logs_dir": "C:\\path\\to\\logs",
    "theme": "dark",
    "preferred_language": "eng",
    "recent_projects": []
}
```

---

## 🤝 Contribution & License

Contributions are always welcome! If you want to submit updates, feel free to fork the repository, make improvements, and create a Pull Request.

This project is open-source and licensed under the **MIT License**.
