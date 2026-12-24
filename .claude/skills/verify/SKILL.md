---
name: verify
description: Check a change to YouTube Transcript AI with its tests and the command line tool. Use after changing code or settings, and before calling work finished.
---

# Verify YouTube Transcript AI

```sh
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-test.txt yt-dlp click rich pydantic pydantic-settings groq
pytest tests --no-cov -q
python main.py --help
```

Give pytest the `tests` folder. Plain `pytest` may collect nothing and look like an empty run, because `pytest.ini` lists overlapping folders.

On Apple Silicon, install `requirements.txt` as well, so the MLX tests can run.

## Known failures

`main` was already failing on 24 December 2026 on Linux: 384 passed, 99 failed and 50 had errors. Some need MLX or the `openai` package. Most are tests written for an older `VideoProcessor`, which no longer takes a `downloader` argument. Never add to these, and do not hide them by skipping tests. Remove this section once `main` is green.

## By hand

For a change to downloading or transcription, transcribe one short video and check the text and VTT files. This needs a transcription backend, and cloud ones may cost money, so ask first.

## Never

Delete a user's `state.json` or `outputs/`. `main.py reset` clears saved progress.
