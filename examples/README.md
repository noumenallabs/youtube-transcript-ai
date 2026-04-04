# Examples

This directory contains practical examples demonstrating various usage patterns for YouTube Transcript AI.

## 📚 Available Examples

### 1. Basic Usage (`basic_usage.py`)
Simple end-to-end example showing how to transcribe a single video or playlist.

**What you'll learn:**
- Basic API usage
- Configuration setup
- Processing workflow

### 2. Custom Backend (`custom_backend.py`)
Examples of using different transcription backends (MLX, Groq, OpenAI, Local).

**What you'll learn:**
- Switching between backends
- Backend-specific configuration
- Performance comparison

### 3. Batch Processing (`batch_processing.py`)
Process multiple playlists in sequence or parallel.

**What you'll learn:**
- Processing multiple playlists
- State management
- Progress tracking

### 4. API Integration (`api_integration.py`)
Integrate YouTube Transcript AI into your Python application.

**What you'll learn:**
- Programmatic API usage
- Custom progress callbacks
- Error handling
- Result processing

## 🚀 Running Examples

### Prerequisites

1. Install dependencies:
```bash
pip install -r ../requirements.txt
```

2. Configure your environment:
```bash
cp ../.env.example ../.env
# Edit .env with your settings
```

### Running Individual Examples

```bash
# From the examples directory
python basic_usage.py

# Or from project root
python examples/basic_usage.py
```

## 📝 Example Output

All examples save transcripts to the `outputs/` directory in the project root:

```
outputs/
└── {playlist_name}/
    ├── {video_title}/
    │   ├── transcript.txt
    │   ├── transcript.vtt
    │   └── metadata.json
    └── ...
```

## 💡 Tips

1. **Start with `basic_usage.py`** - It covers the fundamentals
2. **Check logs** - Examples log to `transcript.log` in project root
3. **Interrupt safely** - Press Ctrl+C anytime - progress is saved
4. **Clean state** - Run with `--reset` flag to start fresh

## 🔗 More Resources

- [Main README](../README.md) - Project overview and installation
- [USAGE.md](../USAGE.md) - Detailed usage guide
- [BACKENDS.md](../BACKENDS.md) - Backend configuration guide
- [FAQ.md](../FAQ.md) - Frequently asked questions
