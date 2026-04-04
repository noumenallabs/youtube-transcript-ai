# Usage Guide

## Installation

```bash
# Activate virtual environment
source venv/bin/activate
```

## Commands

### 1. Transcribe a Playlist

```bash
python main.py transcribe "https://youtube.com/playlist?list=YOUR_PLAYLIST_ID"
```

**Features:**
- 🎬 **Live Status Display** - Always-on status panel showing:
  - Playlist name and elapsed time
  - Current video being processed
  - Real-time status (Downloading/Transcribing)
  - Progress counter (e.g., 3/10)
  - Completed/Failed/Pending counts

- 📊 **Progress Bars with ETA:**
  - Overall progress with time remaining
  - Download progress
  - Transcription progress
  - Elapsed time tracking

- ⚡ **Auto-Resume:**
  - Press Ctrl+C to interrupt
  - Run `python main.py resume` to continue

### 2. Resume Interrupted Job

```bash
python main.py resume
```

Continues from where you left off. State is automatically saved after each video.

### 3. Check Status

```bash
python main.py status
```

View current processing status without starting/resuming.

### 4. View Configuration

```bash
python main.py config
```

Show all settings including:
- Output directories
- Whisper model
- Audio format/quality
- Retry settings
- Output formats

### 5. Reset State

```bash
python main.py reset
```

Clear all state and start fresh. **Warning:** This doesn't delete transcripts, only processing state.

## Output Structure

```
outputs/
└── {playlist_name}/
    └── {video_title}/
        ├── transcript.txt      # Plain text transcript
        ├── transcript.vtt      # WebVTT with timestamps
        └── metadata.json       # Video metadata
```

## Live Display Example

```
┌─ 🎬 YouTube Transcript AI ──────────────────────────────┐
│ My Awesome Playlist  •  Elapsed: 00:15:32              │
└──────────────────────────────────────────────────────────┘

⠋ Overall Progress     ━━━━━━━━━━━━━━━━━╸━━━━  75% 0:05:23 0:01:47
⠋ Downloading          ━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:15
⠋ Transcribing         ━━━━━━━━━━━╸━━━━━━━━━  55% 0:00:45 0:00:37

┌─ 📊 Status ──────────────────────────────────────────────┐
│ Current Video:  How to Build AI Apps                    │
│ Status:         🎤 Transcribing                         │
│ Progress:       8/10                                     │
│                                                          │
│ ✓ Completed:    7                                       │
│ ✗ Failed:       0                                       │
│ ⏳ Pending:     2                                       │
└──────────────────────────────────────────────────────────┘
```

## Configuration

Create a `.env` file to customize settings:

```env
# Output settings
OUTPUT_DIR=outputs
TEMP_DIR=tmp

# Whisper settings
WHISPER_MODEL=mlx-community/whisper-large-v3-turbo
WHISPER_LANGUAGE=en  # Leave empty for auto-detect

# Download settings
AUDIO_FORMAT=m4a
AUDIO_QUALITY=192

# Processing
MAX_RETRIES=1
DELETE_AUDIO_AFTER_TRANSCRIPTION=true

# Output formats
SAVE_TEXT=true
SAVE_VTT=true
SAVE_SRT=false
```

## Tips

1. **Interrupting:** Press Ctrl+C anytime - progress is saved automatically
2. **Retry Failed Videos:** Manually delete from `state.json` and run `resume`
3. **Change Settings:** Edit `.env` file, settings apply on next run
4. **View Logs:** Check `transcript.log` for detailed information
5. **Multiple Playlists:** Run `reset` between different playlists

## Troubleshooting

**"No module named 'mlx'"**
→ Make sure you're on Apple Silicon Mac and virtual environment is activated

**"Playlist extraction failed"**
→ Check if URL is correct and playlist is public

**Download fails repeatedly**
→ Check internet connection, some videos may be restricted

**Transcription is slow**
→ Normal on first run (downloads model), subsequent runs are faster
