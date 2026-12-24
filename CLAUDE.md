# YouTube Transcript AI

A Python 3.10+ command line tool that downloads YouTube audio and transcribes it with Whisper.

- `main.py`: commands. `config.py`: settings, read from `.env`. `app/workflow.py` and `app/processor.py`: the main flow. `app/transcription_backends.py`: MLX, Groq, OpenAI and local Whisper.
- `app/processor_original.py` and `app/processor_refactored.py` are older variants. Check what is imported before editing them.
- Progress is stored in `state.json`, and results in `outputs/`. Never delete either without asking.

## Principles and checks

- `docs/PRODUCT.md`: goals and limits. `SECURITY.md`: keys, privacy and reporting.
- `CONTRIBUTING.md`: code style
- Before calling work finished, use the `verify` skill in `.claude/skills/verify/`. It lists the tests that already fail on `main`.
