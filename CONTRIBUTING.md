# Contributing to YouTube Transcript AI

Thank you for considering contributing to YouTube Transcript AI!

## How to Contribute

### Reporting Bugs

Before creating bug reports, please check existing issues. When creating a bug report, include:

- Clear, descriptive title
- Steps to reproduce
- Expected vs actual behavior
- Your environment (OS, Python version, backend used)
- Relevant log output from `transcript.log`

### Suggesting Features

Feature requests are welcome! Please:

- Check existing feature requests first
- Clearly describe the feature and use case
- Explain why it would be useful
- Consider implementation complexity

### Pull Requests

1. **Fork** the repository
2. **Create a branch** (`git checkout -b feature/amazing-feature`)
3. **Make your changes** following our code standards
4. **Add tests** for new functionality
5. **Run tests** (`pytest`)
6. **Run linters** (`black . && ruff check .`)
7. **Commit** with clear messages
8. **Push** to your fork
9. **Open a Pull Request**

## Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/youtube-transcript-ai.git
cd youtube-transcript-ai

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies (including dev)
pip install -r requirements.txt
pip install pytest pytest-mock pytest-cov responses

# Install pre-commit hooks (optional)
pip install pre-commit
pre-commit install
```

## Code Style

- **Format**: Use `black` for formatting
- **Lint**: Use `ruff` for linting
- **Type hints**: Add type hints to new code
- **Docstrings**: Add docstrings to public functions/classes
- **Comments**: Add comments for complex logic

```bash
# Format code
black .

# Lint code
ruff check .

# Fix auto-fixable issues
ruff check --fix .
```

## Testing

- Write tests for new features
- Maintain or improve code coverage
- Use mocking for external services (YouTube, APIs)

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_downloader.py
```

## Project Structure

```
youtube-transcript-ai/
├── app/                    # Main application code
│   ├── downloader.py      # YouTube download logic
│   ├── transcriber.py     # Transcription orchestration
│   ├── transcription_backends.py  # Backend implementations
│   ├── models.py          # Data models
│   ├── playlist.py        # State management
│   ├── processor.py       # Main orchestrator
│   └── utils.py           # Utility functions
├── tests/                 # Test suite
├── main.py                # CLI entry point
├── config.py              # Configuration
└── requirements.txt       # Dependencies
```

## Commit Messages

Use clear, descriptive commit messages:

- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation changes
- **style**: Formatting changes
- **refactor**: Code refactoring
- **test**: Adding tests
- **chore**: Maintenance tasks

Examples:
```
feat: add support for SRT subtitle format
fix: handle network errors during download
docs: update backend configuration guide
```

## Adding a New Backend

To add a new transcription backend:

1. Create backend class in `app/transcription_backends.py`:
   ```python
   class MyBackend(TranscriptionBackend):
       def transcribe(self, audio_path, language=None, progress_callback=None):
           # Implementation
           pass
   ```

2. Register in `get_transcription_backend()` function

3. Update configuration in `config.py`

4. Add documentation to `BACKENDS.md`

5. Add tests in `tests/test_backends.py`

## Questions?

- Open an issue for questions
- Check existing documentation
- Review closed issues/PRs

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
