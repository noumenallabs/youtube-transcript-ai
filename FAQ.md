# Frequently Asked Questions (FAQ)

## 📦 Installation

### Q: What are the system requirements?

**A:** Minimum requirements:
- Python 3.10 or higher
- ffmpeg (for audio processing)
- 4GB RAM (8GB+ recommended for MLX)
- 5GB free disk space (for models and temporary files)

Platform-specific:
- **MLX backend**: macOS with Apple Silicon (M1/M2/M3/M4)
- **Groq/OpenAI backends**: Any OS (macOS, Linux, Windows)
- **Local backend**: Any OS with CPU or CUDA GPU

---

### Q: How do I install ffmpeg?

**A:** Installation instructions by platform:

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows (Chocolatey):**
```bash
choco install ffmpeg
```

**Windows (Manual):**
1. Download from https://ffmpeg.org/download.html
2. Extract to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to PATH

Verify installation:
```bash
ffmpeg -version
```

---

### Q: Which Python version should I use?

**A:** Python 3.10 or higher is required. We recommend Python 3.11 for best performance.

Check your version:
```bash
python --version
# or
python3 --version
```

---

### Q: Installation fails with "No module named 'mlx'"

**A:** MLX is only available on Apple Silicon Macs. Solutions:

1. **If you're on Apple Silicon (M1/M2/M3)**:
   ```bash
   pip install mlx-whisper
   ```

2. **If you're on Intel Mac or other platforms**:
   - Use Groq backend (free, fast): Set `WHISPER_BACKEND=groq` in `.env`
   - Use OpenAI backend (paid): Set `WHISPER_BACKEND=openai` in `.env`
   - Use Local backend (free, slower): Set `WHISPER_BACKEND=local` in `.env`

---

## 🔑 API Keys & Backends

### Q: Which backend should I use?

**A:** Choose based on your situation:

| Situation | Recommended Backend | Why |
|-----------|-------------------|-----|
| Mac M1/M2/M3 user | **MLX** | Fastest, free, runs locally |
| Want free option (any OS) | **Groq** | Free tier, fast cloud processing |
| Need reliability/enterprise | **OpenAI** | Most reliable, best support |
| Privacy/offline required | **Local** | Runs offline, fully private |
| Slow internet | **MLX** or **Local** | No upload needed |

---

### Q: How do I get a Groq API key?

**A:** Groq offers a generous free tier:

1. Visit https://console.groq.com
2. Sign up with email or GitHub
3. Navigate to "API Keys" section
4. Click "Create API Key"
5. Copy the key and add to `.env`:
   ```env
   GROQ_API_KEY=your-key-here
   WHISPER_BACKEND=groq
   ```

**Free tier limits:** Very generous for personal use. Check current limits at https://console.groq.com/settings/limits

---

### Q: How much does OpenAI API cost?

**A:** OpenAI Whisper API pricing:
- **Cost**: $0.006 per minute of audio
- **Example**: A 1-hour video costs $0.36
- **100-video playlist** (avg 30 min each): ~$18

Get API key:
1. Visit https://platform.openai.com
2. Create account and add payment method
3. Generate API key
4. Add to `.env`:
   ```env
   OPENAI_API_KEY=your-key-here
   WHISPER_BACKEND=openai
   ```

---

### Q: Is there a completely free option?

**A:** Yes, three free options:

1. **MLX** (Apple Silicon Macs only)
   - Fastest option
   - Runs locally
   - No API key needed

2. **Groq** (All platforms)
   - Free tier available
   - Fast cloud-based
   - Requires free API key

3. **Local Whisper** (All platforms)
   - Runs offline
   - Slower than cloud options
   - No API key needed

---

## 🚀 Usage

### Q: How do I transcribe a single video?

**A:** Single videos work the same as playlists:

```bash
# Create a playlist with just that video
python main.py transcribe "https://www.youtube.com/watch?v=VIDEO_ID"
```

Or use the Python API:
```python
from app.processor import VideoProcessor

processor = VideoProcessor()
processor.process_playlist("https://www.youtube.com/watch?v=VIDEO_ID")
```

---

### Q: Can I resume if interrupted?

**A:** Yes! Progress is automatically saved:

```bash
# Just run resume command
python main.py resume
```

Your progress is saved to `state.json` after each video. You can interrupt anytime with Ctrl+C and resume later.

---

### Q: How do I transcribe in a different language?

**A:** Set the language in `.env`:

```env
# For specific language (faster)
WHISPER_LANGUAGE=es  # Spanish
WHISPER_LANGUAGE=fr  # French
WHISPER_LANGUAGE=de  # German
WHISPER_LANGUAGE=ja  # Japanese

# For auto-detection (works for any language)
WHISPER_LANGUAGE=
```

Supported languages: 100+ languages. See [full list](https://github.com/openai/whisper#available-models-and-languages).

---

### Q: Where are transcripts saved?

**A:** Default location: `outputs/{playlist_name}/{video_title}/`

Structure:
```
outputs/
└── My Playlist Name/
    ├── Video 1 Title/
    │   ├── transcript.txt      # Plain text
    │   ├── transcript.vtt      # WebVTT with timestamps
    │   └── metadata.json       # Video info
    └── Video 2 Title/
        └── ...
```

Change output directory in `.env`:
```env
OUTPUT_DIR=my_custom_folder
```

---

### Q: Can I get timestamps with the transcript?

**A:** Yes! Timestamps are included in VTT and SRT formats:

**Enable in `.env`:**
```env
SAVE_VTT=true   # WebVTT format (enabled by default)
SAVE_SRT=true   # SubRip format (optional)
```

**Example VTT output:**
```
WEBVTT

1
00:00:00.000 --> 00:00:05.120
Welcome to this tutorial on Python programming.

2
00:00:05.120 --> 00:00:10.500
Today we'll cover the basics of functions and classes.
```

---

## ⚡ Performance

### Q: How long does transcription take?

**A:** Depends on backend:

| Backend | Speed | 1-hour video |
|---------|-------|--------------|
| MLX (M1/M2/M3) | 10-20x real-time | 3-6 minutes |
| Groq API | Very fast | 2-5 minutes |
| OpenAI API | Fast | 5-10 minutes |
| Local Whisper | 1-2x real-time | 30-60 minutes |

*Speeds vary based on hardware, network, and video length*

---

### Q: First run is slow - downloading model?

**A:** Yes, first-time model download:

**MLX/Local backends:**
- Downloads model (~1.5GB) on first run
- Stored in cache for reuse
- Subsequent runs are much faster

**Location:**
- MLX: `~/.cache/huggingface/`
- Local: `~/.cache/whisper/`

**Cloud backends (Groq/OpenAI):**
- No model download needed
- Fast from first use

---

### Q: Can I process multiple playlists simultaneously?

**A:** Not recommended due to:
- High memory usage
- API rate limits
- Download bandwidth

**Better approach:**
```python
# Process sequentially
playlists = ["url1", "url2", "url3"]
processor = VideoProcessor()

for url in playlists:
    processor.process_playlist(url)
    processor.reset()  # Clear state between playlists
```

See `examples/batch_processing.py` for more patterns.

---

## 🐛 Troubleshooting

### Q: "yt-dlp error: Video unavailable"

**A:** Common causes and solutions:

1. **Private/Unlisted video**: Make sure playlist is public
2. **Region-restricted**: Video may not be available in your region
3. **Age-restricted**: Some videos can't be downloaded without authentication
4. **Removed/Deleted**: Video may have been removed

**Workaround:**
- The tool automatically skips unavailable videos
- Check state.json for error details
- Use `python main.py retry_failed` to retry after fixing issues

---

### Q: "Permission denied" when saving files

**A:** Fix directory permissions:

```bash
# Make directories writable
chmod -R 755 outputs tmp

# Or change output location in .env
OUTPUT_DIR=/path/to/writable/directory
```

---

### Q: Downloads keep failing

**A:** Common issues:

1. **Network instability**: Try increasing retries in `.env`:
   ```env
   MAX_RETRIES=3
   ```

2. **Firewall/Proxy**: Configure yt-dlp proxy settings

3. **Rate limiting**: YouTube may throttle downloads. Wait and retry.

4. **Check logs**: View `transcript.log` for detailed errors

---

### Q: Transcription produces gibberish or wrong language

**A:** Solutions:

1. **Force language** in `.env`:
   ```env
   WHISPER_LANGUAGE=en  # Force English
   ```

2. **Try different backend**: Some backends handle certain audio better

3. **Check audio quality**: Poor audio = poor transcription

4. **Use larger model** (local backend only):
   ```env
   WHISPER_MODEL=large-v3  # More accurate but slower
   ```

---

### Q: "Out of memory" error

**A:** Solutions:

1. **MLX backend**: Reduce batch size or use smaller model

2. **Local backend**: Use smaller model:
   ```env
   WHISPER_MODEL=base  # Options: tiny, base, small, medium, large
   ```

3. **Close other applications**: Free up RAM

4. **Use cloud backend**: Groq or OpenAI don't use local memory

---

### Q: API key errors with Groq/OpenAI

**A:** Checklist:

1. **Check .env file exists** and is in project root
2. **Verify key is correct** (no extra spaces or quotes)
3. **Check backend is set**:
   ```env
   WHISPER_BACKEND=groq
   GROQ_API_KEY=your-key-here
   ```
4. **Restart terminal** after editing .env
5. **Check API quota**: May have exceeded free tier

Test your API key:
```python
# For Groq
import groq
client = groq.Groq(api_key="your-key")
# If no error, key is valid

# For OpenAI
import openai
client = openai.OpenAI(api_key="your-key")
# If no error, key is valid
```

---

## 📊 Output & Results

### Q: Can I change the output format?

**A:** Yes, configure in `.env`:

```env
SAVE_TEXT=true   # Plain text transcript
SAVE_VTT=true    # WebVTT with timestamps
SAVE_SRT=true    # SubRip subtitles
```

You can enable/disable any combination.

---

### Q: How do I read the transcript files?

**A:**

**Plain text (.txt):**
```bash
cat outputs/playlist_name/video_title/transcript.txt
```

**In Python:**
```python
from pathlib import Path

transcript = Path("outputs/playlist_name/video_title/transcript.txt")
text = transcript.read_text(encoding="utf-8")
print(text)
```

**Metadata (.json):**
```python
import json

metadata_file = Path("outputs/playlist_name/video_title/metadata.json")
metadata = json.loads(metadata_file.read_text())
print(metadata)
```

---

### Q: Can I process the transcripts further?

**A:** Yes! Common use cases:

**1. Search across transcripts:**
```python
from pathlib import Path

def search_transcripts(query, output_dir="outputs"):
    for txt_file in Path(output_dir).rglob("transcript.txt"):
        text = txt_file.read_text()
        if query.lower() in text.lower():
            print(f"Found in: {txt_file.parent.name}")
```

**2. Generate summaries** (with AI):
```python
import openai

transcript = Path("outputs/.../transcript.txt").read_text()
client = openai.OpenAI()
summary = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": f"Summarize: {transcript}"}]
)
```

**3. Create notes/documentation:**
See `examples/api_integration.py` for more ideas.

---

### Q: How accurate are the transcripts?

**A:** Accuracy depends on:

- **Audio quality**: Clear audio = better transcripts
- **Speaker accent**: Native speakers transcribe better
- **Background noise**: Quiet audio works best
- **Technical terms**: May need correction for jargon

**Tips for best accuracy:**
1. Use videos with clear audio
2. Force correct language setting
3. Review and edit important transcripts
4. Use larger models for critical content (local backend)

---

## 🔧 Advanced

### Q: Can I customize the processing workflow?

**A:** Yes! The codebase is designed for extension:

```python
from app.processor import VideoProcessor

class CustomProcessor(VideoProcessor):
    def _process_single_video_live(self, video, progress, ...):
        # Add custom logic before processing
        super()._process_single_video_live(video, progress, ...)
        # Add custom logic after processing
```

See `examples/api_integration.py` for programmatic usage.

---

### Q: How do I integrate this into my application?

**A:** Use the programmatic API:

```python
from examples.api_integration import TranscriptAPI

# Initialize
api = TranscriptAPI(backend="groq")

# Transcribe with callbacks
result = api.transcribe_video(
    "https://www.youtube.com/watch?v=VIDEO_ID",
    on_progress=lambda stage, pct: print(f"{stage}: {pct}%")
)

# Access results
if result["success"]:
    print(result["text"])
```

Full examples in `examples/api_integration.py`.

---

### Q: Can I use a custom Whisper model?

**A:** Yes, for MLX and Local backends:

**MLX:**
```env
WHISPER_MODEL=mlx-community/whisper-large-v3-turbo
# Or any compatible MLX model from HuggingFace
```

**Local:**
```env
WHISPER_MODEL=large-v3-turbo
# Options: tiny, base, small, medium, large, large-v2, large-v3, large-v3-turbo
```

---

### Q: Where are logs stored?

**A:** Logs are saved to `transcript.log` in the project root.

**View logs:**
```bash
tail -f transcript.log  # Follow in real-time
cat transcript.log      # View all logs
```

**Change log file** in `.env`:
```env
LOG_FILE=my_custom_log.log
```

---

## 🆘 Still Need Help?

### Didn't find your question?

1. **Check the documentation:**
   - [README.md](README.md) - Main documentation
   - [USAGE.md](USAGE.md) - Detailed usage guide
   - [BACKENDS.md](BACKENDS.md) - Backend-specific info

2. **Run examples:**
   - `examples/basic_usage.py` - Basic operations
   - `examples/custom_backend.py` - Backend configuration
   - `examples/batch_processing.py` - Advanced workflows
   - `examples/api_integration.py` - Programmatic usage

3. **Check logs:**
   ```bash
   cat transcript.log
   ```

4. **Open an issue:**
   - GitHub Issues: [Project Issues](https://github.com/yourusername/youtube-transcript-ai/issues)
   - Include: OS, Python version, backend, error message, logs

5. **Community support:**
   - GitHub Discussions (coming soon)
   - Stack Overflow (tag: `youtube-transcript-ai`)

---

## 💡 Tips & Best Practices

### For best results:

1. ✅ **Use MLX on Apple Silicon** - Fastest and free
2. ✅ **Set language explicitly** - Faster than auto-detect
3. ✅ **Clean output directories** - Delete old outputs regularly
4. ✅ **Monitor disk space** - Audio files and models use space
5. ✅ **Check state.json** - Track progress between runs
6. ✅ **Use retry_failed** - Don't restart entire playlists
7. ✅ **Enable audio cleanup** - Save disk space (enabled by default)
8. ✅ **Review transcripts** - Edit for accuracy if needed

### Common pitfalls to avoid:

1. ❌ Don't run multiple instances simultaneously
2. ❌ Don't delete state.json during processing
3. ❌ Don't use tiny model for important content
4. ❌ Don't forget to set API keys for cloud backends
5. ❌ Don't transcribe very long videos (>4 hours) without testing first
6. ❌ Don't ignore disk space warnings

---

**Last Updated:** 2026-04-04
**Version:** 1.0.0
