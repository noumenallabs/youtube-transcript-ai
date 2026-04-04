# YouTube Transcript AI

A powerful CLI tool to download YouTube playlists and transcribe them using Whisper v3 Turbo (MLX optimized for Apple Silicon).

## ✨ Features

- 🎬 **Download YouTube playlists** - Process entire playlists automatically
- 🎤 **Whisper v3 Turbo transcription** - MLX-optimized for Apple Silicon (M1/M2/M3)
- 📊 **Live progress dashboard** - Real-time status with ETA and time tracking
- 🔄 **Auto-resume capability** - Interrupt anytime, resume later
- 🧹 **Auto-cleanup** - Deletes audio files after transcription
- 💾 **State persistence** - Never lose progress
- 📝 **Multiple output formats** - Text, VTT (WebVTT), and SRT
- ⚡ **Fast and efficient** - Processes one video at a time optimally

## Requirements

### Core Requirements (All Platforms)
- Python 3.10+
- ffmpeg (for audio processing)

### Transcription Backend (Choose One)

**Option 1: MLX (Apple Silicon Only - Fastest)**
- macOS with Apple Silicon (M1/M2/M3)
- MLX framework
- ✅ **FREE** - Runs locally
- ⚡ **FASTEST** - ~10-20x real-time

**Option 2: Groq API (All Platforms)**
- Any OS (macOS, Linux, Windows)
- Groq API key (free tier available)
- ✅ **FREE TIER** available
- ⚡ **VERY FAST** - Cloud-based

**Option 3: OpenAI API (All Platforms)**
- Any OS (macOS, Linux, Windows)
- OpenAI API key (paid)
- 💰 **PAID** - $0.006/minute
- ☁️ **CLOUD** - Reliable

**Option 4: Local Whisper (All Platforms)**
- Any OS with CPU or CUDA GPU
- Works offline
- ✅ **FREE** - Runs locally
- 🐌 **SLOWER** - ~2x real-time on CPU

## 🚀 Quick Start

### 1. Install ffmpeg (Required)

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows (using Chocolatey)
choco install ffmpeg
```

### 2. Set up Python environment

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies (based on your platform)

**For Apple Silicon (M1/M2/M3) - Use MLX:**
```bash
pip install -r requirements.txt
```

**For other platforms - Choose a backend:**

```bash
# Option A: Use Groq API (free tier, fast)
pip install yt-dlp click rich pydantic pydantic-settings groq

# Option B: Use OpenAI API (paid, reliable)
pip install yt-dlp click rich pydantic pydantic-settings openai

# Option C: Use local Whisper (free, slower)
pip install yt-dlp click rich pydantic pydantic-settings openai-whisper
```

### 4. Configure backend

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` and set your backend:

```env
# For Apple Silicon
WHISPER_BACKEND=mlx

# For Groq API (get free key from https://console.groq.com)
WHISPER_BACKEND=groq
GROQ_API_KEY=your-groq-api-key

# For OpenAI API
WHISPER_BACKEND=openai
OPENAI_API_KEY=your-openai-api-key

# For local Whisper
WHISPER_BACKEND=local
```

### 5. Transcribe a playlist

```bash
python main.py transcribe "https://youtube.com/playlist?list=YOUR_PLAYLIST_ID"
```

## 📖 Usage

### Transcribe a Playlist

```bash
python main.py transcribe "https://youtube.com/playlist?list=YOUR_PLAYLIST_ID"
```

**Live Progress Display:**
```
┌─ 🎬 YouTube Transcript AI ──────────────────────────────┐
│ My Awesome Playlist  •  Elapsed: 00:15:32              │
└──────────────────────────────────────────────────────────┘

⠋ Overall Progress     ━━━━━━━━━━━━━━━━━╸━━━━  75% 0:05:23 0:01:47
⠋ Downloading (67.3%)  ━━━━━━━━━━━━━╸━━━━━━  67% 0:00:15
⠋ Transcribing         ━━━━━━━━━━━━━━━━━━━━━━   0% 0:00:00

┌─ 📊 Status ──────────────────────────────────────────────┐
│ Current Video:  How to Build AI Apps                    │
│ Status:         ⬇️  Downloading                         │
│ Progress:       8/10                                     │
│                                                          │
│ ✓ Completed:    7                                       │
│ ✗ Failed:       0                                       │
│ ⏳ Pending:     2                                       │
└──────────────────────────────────────────────────────────┘
```

**Process Flow:**
1. **Download** each video's audio (shows real-time %)
2. **Transcribe** the downloaded audio (processes one at a time)
3. **Auto-delete** audio file after transcription
4. **Move to next** video automatically

### Resume Interrupted Job

```bash
python main.py resume
```

Press **Ctrl+C** anytime to interrupt. Progress is automatically saved.

### Check Status

```bash
python main.py status
```

View current progress without starting/resuming.

### View Configuration

```bash
python main.py config
```

Display all current settings.

### Reset State

```bash
python main.py reset
```

Clear processing state (doesn't delete transcripts).

## 🔧 Backend Comparison

| Backend | Platform | Cost | Speed | Quality | Notes |
|---------|----------|------|-------|---------|-------|
| **MLX** | Apple Silicon only | FREE | ⚡⚡⚡⚡⚡ Fastest | ★★★★★ | Runs locally, ~10-20x real-time |
| **Groq** | All | FREE tier | ⚡⚡⚡⚡ Very Fast | ★★★★★ | Free tier available, cloud-based |
| **OpenAI** | All | $0.006/min | ⚡⚡⚡ Fast | ★★★★★ | Most reliable, paid service |
| **Local** | All | FREE | ⚡ Slow | ★★★★★ | Works offline, ~2x real-time on CPU |

**Recommendations:**
- 🍎 **Apple Silicon users**: Use `mlx` (fastest, free)
- 💰 **Free users**: Use `groq` (fast, free tier)
- 🌐 **Need reliability**: Use `openai` (paid but very reliable)
- 🔒 **Privacy/offline**: Use `local` (slower but private)

## ⚙️ Configuration

Create a `.env` file to customize settings:

```env
# Whisper Backend (REQUIRED)
WHISPER_BACKEND=mlx  # Options: mlx, groq, openai, local

# API Keys (only for cloud backends)
GROQ_API_KEY=your-groq-api-key-here
OPENAI_API_KEY=your-openai-api-key-here

# Whisper settings
WHISPER_MODEL=mlx-community/whisper-large-v3-turbo
WHISPER_LANGUAGE=en  # Leave empty for auto-detect

# Output settings
OUTPUT_DIR=outputs
TEMP_DIR=tmp
STATE_FILE=state.json
LOG_FILE=transcript.log

# Download settings
AUDIO_FORMAT=m4a
AUDIO_QUALITY=192  # kbps

# Processing
MAX_RETRIES=1
DELETE_AUDIO_AFTER_TRANSCRIPTION=true

# Output formats
SAVE_TEXT=true
SAVE_VTT=true
SAVE_SRT=false
```

You can copy `.env.example` to `.env` and modify as needed.

### Getting API Keys

**Groq (Free Tier):**
1. Visit https://console.groq.com
2. Sign up for free account
3. Generate API key
4. Add to `.env`: `GROQ_API_KEY=your-key`

**OpenAI (Paid):**
1. Visit https://platform.openai.com
2. Create account and add payment method
3. Generate API key
4. Add to `.env`: `OPENAI_API_KEY=your-key`

## 📁 Output Structure

```
outputs/
└── {playlist_name}/
    ├── {video_001_title}/
    │   ├── transcript.txt      # Plain text transcript
    │   ├── transcript.vtt      # WebVTT with timestamps
    │   └── metadata.json       # Video metadata (ID, URL, duration, etc.)
    ├── {video_002_title}/
    │   ├── transcript.txt
    │   ├── transcript.vtt
    │   └── metadata.json
    └── ...
```

**File Formats:**
- **transcript.txt** - Clean plain text, perfect for reading or analysis
- **transcript.vtt** - WebVTT format with word-level timestamps
- **transcript.srt** - SubRip format (optional, enable in config)
- **metadata.json** - Video information and transcription metadata

## 💡 Tips

1. **Interrupting:** Press Ctrl+C anytime - progress is saved automatically
2. **Multiple Playlists:** Run `python main.py reset` between different playlists
3. **Retry Failed Videos:** Edit `state.json` manually to retry specific videos
4. **Change Settings:** Edit `.env` file - settings apply on next run
5. **View Logs:** Check `transcript.log` for detailed information
6. **First Run:** Model download happens automatically (one-time, ~1.5GB)

## 🔧 Troubleshooting

**"No module named 'mlx'"**
```bash
# Make sure you're on Apple Silicon Mac (M1/M2/M3)
# Activate virtual environment
source venv/bin/activate
```

**"Playlist extraction failed"**
- Verify the playlist URL is correct
- Check if playlist is public (not private)
- Ensure stable internet connection

**"Download fails repeatedly"**
- Some videos may be region-restricted
- Check internet connection stability
- Videos might be age-restricted or removed

**"Transcription is slow"**
- First run downloads the Whisper model (~1.5GB)
- Subsequent runs are much faster
- Transcription speed depends on video length

**"Permission denied" errors**
```bash
# Check directory permissions
chmod -R 755 outputs tmp
```

## 🏗️ Architecture

```
User Input (Playlist URL)
    ↓
Playlist Parser (yt-dlp) → Extract video list
    ↓
Video Queue Manager → Track progress with state.json
    ↓
For each video:
    ↓
    Video Downloader (yt-dlp) → Download audio only
    ↓
    Transcription Engine (mlx-whisper) → Transcribe with v3-turbo
    ↓
    Auto-cleanup → Delete audio file
    ↓
    Save → transcript.txt, transcript.vtt, metadata.json
    ↓
Next video
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT

## 🙏 Acknowledgments

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - YouTube downloader
- [MLX](https://github.com/ml-explore/mlx) - Apple Silicon ML framework
- [Whisper](https://github.com/openai/whisper) - OpenAI's speech recognition model
# youtube-transcript-ai
