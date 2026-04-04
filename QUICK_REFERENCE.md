# Quick Reference Guide

A cheat sheet for YouTube Transcript AI commands and common tasks.

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure backend
cp .env.example .env
# Edit .env with your settings

# Test system
python examples/quick_test.py

# Transcribe playlist
python main.py transcribe "https://youtube.com/playlist?list=..."
```

---

## 📝 CLI Commands

```bash
# Transcribe a playlist
python main.py transcribe "PLAYLIST_URL"

# Resume interrupted job
python main.py resume

# Check current status
python main.py status

# Retry failed videos
python main.py retry_failed

# View configuration
python main.py config

# Reset state (keeps transcripts)
python main.py reset

# Show help
python main.py --help
```

---

## ⚙️ Configuration (.env)

```bash
# Backend Selection
WHISPER_BACKEND=mlx          # Options: mlx, groq, openai, local

# API Keys (for cloud backends)
GROQ_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here

# Model Settings
WHISPER_MODEL=mlx-community/whisper-large-v3-turbo
WHISPER_LANGUAGE=en          # or leave empty for auto-detect

# Output Settings
OUTPUT_DIR=outputs
TEMP_DIR=tmp
SAVE_TEXT=true
SAVE_VTT=true
SAVE_SRT=false

# Processing
DELETE_AUDIO_AFTER_TRANSCRIPTION=true
MAX_RETRIES=1
```

---

## 🎯 Backend Quick Reference

| Backend | Setup | Speed | Cost |
|---------|-------|-------|------|
| **mlx** | `pip install mlx-whisper` | ⚡⚡⚡⚡⚡ | FREE |
| **groq** | `pip install groq` + API key | ⚡⚡⚡⚡ | FREE tier |
| **openai** | `pip install openai` + API key | ⚡⚡⚡ | $0.006/min |
| **local** | `pip install openai-whisper` | ⚡ | FREE |

**Get API Keys:**
- Groq: https://console.groq.com
- OpenAI: https://platform.openai.com

---

## 🐍 Python API (Quick Examples)

### Simple Usage

```python
from examples.api_integration import TranscriptAPI

# Initialize
api = TranscriptAPI(backend="groq")

# Transcribe video
result = api.transcribe_video("https://youtube.com/watch?v=...")

# Get transcript text
if result["success"]:
    print(result["text"])
```

### With Progress

```python
def on_progress(stage, percent):
    print(f"{stage}: {percent:.1f}%")

result = api.transcribe_video(
    "https://youtube.com/watch?v=...",
    on_progress=on_progress
)
```

### Quick Helper

```python
# Get transcript text directly
text = api.get_transcript("https://youtube.com/watch?v=...")
print(text)
```

---

## 📂 Output Structure

```
outputs/
└── Playlist Name/
    └── Video Title/
        ├── transcript.txt      # Plain text
        ├── transcript.vtt      # WebVTT with timestamps
        ├── transcript.srt      # SubRip (optional)
        └── metadata.json       # Video info
```

---

## 🔍 Common Tasks

### Change Backend

```bash
# Edit .env
WHISPER_BACKEND=groq  # or mlx, openai, local

# Or set environment variable
export WHISPER_BACKEND=groq
python main.py transcribe "..."
```

### Force Language

```bash
# Edit .env
WHISPER_LANGUAGE=es  # Spanish
WHISPER_LANGUAGE=fr  # French
WHISPER_LANGUAGE=en  # English
WHISPER_LANGUAGE=    # Auto-detect
```

### Check Logs

```bash
# View live logs
tail -f transcript.log

# View all logs
cat transcript.log

# Last 50 lines
tail -50 transcript.log
```

### Clean Up

```bash
# Remove old outputs
rm -rf outputs/old_playlist/

# Remove temp files
rm -rf tmp/*

# Reset state (keeps transcripts)
python main.py reset
```

---

## 🐛 Quick Troubleshooting

### "ffmpeg not found"
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

### "No module named 'mlx'"
```bash
# MLX is Apple Silicon only
# Use different backend:
WHISPER_BACKEND=groq  # in .env
```

### "API key not set"
```bash
# Check .env file exists
ls -la .env

# Verify key is set
cat .env | grep API_KEY

# Restart terminal after editing .env
```

### "Permission denied"
```bash
# Fix directory permissions
chmod -R 755 outputs tmp
```

### "Download fails"
```bash
# Check internet connection
# Check if video is available
# Try different video
# Check transcript.log for details
```

---

## 📚 Examples Quick Reference

```bash
# Basic usage menu
python examples/basic_usage.py

# Backend comparison
python examples/custom_backend.py

# Batch processing
python examples/batch_processing.py

# API integration
python examples/api_integration.py

# System check
python examples/quick_test.py
```

---

## 🔗 Documentation Links

- **Full README**: [README.md](README.md)
- **Detailed Usage**: [USAGE.md](USAGE.md)
- **Backend Guide**: [BACKENDS.md](BACKENDS.md)
- **FAQ**: [FAQ.md](FAQ.md)
- **Examples**: [examples/README.md](examples/README.md)
- **Demo Guide**: [DEMO.md](DEMO.md)
- **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md)

---

## ⚡ Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `Ctrl+C` | Interrupt (progress saved) |
| `Ctrl+D` | Exit (where applicable) |
| `Ctrl+Z` | Suspend (terminal) |

---

## 🎯 Best Practices

1. ✅ **Always use virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. ✅ **Set language explicitly** (faster)
   ```bash
   WHISPER_LANGUAGE=en
   ```

3. ✅ **Enable audio cleanup** (save space)
   ```bash
   DELETE_AUDIO_AFTER_TRANSCRIPTION=true
   ```

4. ✅ **Use MLX on Apple Silicon** (fastest)
   ```bash
   WHISPER_BACKEND=mlx
   ```

5. ✅ **Check status between runs**
   ```bash
   python main.py status
   ```

---

## 📞 Getting Help

```bash
# Check system setup
python examples/quick_test.py

# Read FAQ
cat FAQ.md | grep -A5 "your question"

# View logs
cat transcript.log

# Check configuration
python main.py config
```

**More Help:**
- FAQ: [FAQ.md](FAQ.md)
- GitHub Issues: [Open an issue](https://github.com/yourusername/youtube-transcript-ai/issues)
- Examples: All examples have inline documentation

---

## 💡 Pro Tips

### Fast Transcription
```bash
# Use MLX on Apple Silicon
WHISPER_BACKEND=mlx
WHISPER_LANGUAGE=en  # Skip auto-detect
```

### Batch Processing
```python
from app.processor import VideoProcessor

playlists = ["url1", "url2", "url3"]
processor = VideoProcessor()

for url in playlists:
    processor.process_playlist(url)
    processor.reset()
```

### Custom Callbacks
```python
from examples.api_integration import TranscriptAPI

api = TranscriptAPI()

def my_callback(stage, percent):
    # Your custom logic
    print(f"Progress: {percent:.1f}%")

result = api.transcribe_video(url, on_progress=my_callback)
```

### Filter Videos
```python
from app.processor import VideoProcessor

processor = VideoProcessor()
playlist = processor.downloader.get_playlist_info(url)

# Filter out long videos
playlist.videos = [
    v for v in playlist.videos
    if v.duration and v.duration < 3600
]

# Process filtered
processor.manager.state.current_playlist = playlist
processor._process_videos()
```

---

## 🎬 Quick Demo

```bash
# 1. Test system
python examples/quick_test.py

# 2. Try basic example
python examples/basic_usage.py
# Choose option 1 (transcribe)
# Enter a short test playlist URL

# 3. Check output
ls -la outputs/*/
cat outputs/*/*/transcript.txt
```

---

**Last Updated:** 2026-04-04
**Version:** 1.0.0

For full documentation, see [README.md](README.md)
