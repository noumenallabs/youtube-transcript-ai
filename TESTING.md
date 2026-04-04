# Testing Guide for YouTube Transcript AI

This document provides comprehensive information about the test suite for YouTube Transcript AI.

## Overview

The test suite includes:
- **Unit Tests**: 8 test modules covering all components
- **Integration Tests**: End-to-end workflow tests
- **Coverage Target**: >80% overall code coverage
- **Test Framework**: pytest with comprehensive fixtures

## Quick Start

### Installation

```bash
# Install test dependencies
pip install -r requirements-test.txt

# Or use make
make install-test
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov=config --cov-report=html

# Or use make
make test
make test-cov
```

## Test Structure

### Unit Tests

#### `test_models.py` - Data Models (100% coverage target)
Tests for Pydantic models and enums:
- `VideoInfo` model validation
- `PlaylistInfo` model behavior
- `VideoStatus` enum values
- `AppState` state management logic

**Key Tests:**
- Model creation and validation
- State transitions
- Video iteration logic
- Completion checking

#### `test_downloader.py` - Video Downloader (>90% coverage)
Tests for yt-dlp wrapper with mocked downloads:
- Playlist info extraction
- URL sanitization and shell escape handling
- Audio download with progress callbacks
- Error handling for unavailable videos

**Key Tests:**
- Filename sanitization
- Playlist parsing from YouTube URLs
- Audio format configuration
- Progress callback integration

#### `test_backends.py` - Transcription Backends (>85% coverage)
Tests for all 4 transcription backends with mocked APIs:
- MLX Whisper (Apple Silicon)
- OpenAI Whisper API
- Groq Whisper API
- Local Whisper (CPU/CUDA)

**Key Tests:**
- Backend initialization
- API client configuration
- Transcription result format standardization
- Progress reporting
- Import error handling

#### `test_transcriber.py` - Transcriber (>90% coverage)
Tests for transcription orchestration:
- Backend selection and initialization
- Output file generation (TXT, VTT, SRT)
- Metadata saving
- Timestamp formatting
- Language configuration

**Key Tests:**
- Multi-format output generation
- VTT/SRT timestamp formatting
- Progress callback propagation
- Error handling and propagation

#### `test_playlist.py` - Playlist Manager (>95% coverage)
Tests for state management and persistence:
- State file save/load
- Video status tracking
- Progress calculation
- Retry logic
- Summary generation

**Key Tests:**
- State persistence across sessions
- JSON serialization of Path objects
- Retry count management
- Progress tracking
- Summary statistics

#### `test_processor.py` - Video Processor (>80% coverage)
Tests for main orchestration logic:
- Playlist processing workflow
- Resume functionality
- Status reporting
- Retry failed videos
- Live progress display components

**Key Tests:**
- Workflow orchestration
- Status updates during processing
- Audio cleanup configuration
- Error recovery
- Display formatting

#### `test_utils.py` - Utilities (100% coverage)
Tests for utility functions:
- File cleanup operations
- Directory cleanup
- Duration formatting
- File size calculation

**Key Tests:**
- Safe file deletion
- Recursive directory removal
- Time formatting (HH:MM:SS)
- File size conversion (bytes to MB)

### Integration Tests

#### `test_integration.py` - End-to-End Workflows
Complete workflow tests with mocked external dependencies:
- Full playlist to transcript workflow
- State persistence and resume
- Multi-video processing
- Error handling and retry logic
- Output file structure and content validation

**Key Tests:**
- Complete workflow from URL to transcripts
- State persistence across sessions
- Resume after interruption
- Multiple video processing in sequence
- Output format validation (VTT, SRT, JSON)

## Test Fixtures

### Common Fixtures (in `conftest.py`)

```python
# Temporary directories
temp_dir                 # Auto-cleanup temporary directory

# Configuration
test_settings            # Test configuration with temp paths

# Sample data
sample_video            # VideoInfo object
sample_playlist         # PlaylistInfo with multiple videos
sample_app_state        # AppState with playlist
mock_yt_dlp_info        # Mock yt-dlp response
mock_transcription_result  # Mock transcription output

# File fixtures
sample_audio_file       # Fake audio file in temp dir
state_file_with_data    # Pre-populated state file

# Mock objects
mock_mlx_whisper        # Mocked MLX Whisper module
mock_openai_client      # Mocked OpenAI client
mock_groq_client        # Mocked Groq client
mock_whisper_model      # Mocked local Whisper model
mock_progress_callback  # Mock progress callback function
```

## Coverage Report

Generate HTML coverage report:

```bash
pytest --cov=app --cov=config --cov-report=html
open htmlcov/index.html
```

### Coverage Targets by Module

| Module | Target | Focus Areas |
|--------|--------|-------------|
| `models.py` | 100% | All model methods and properties |
| `downloader.py` | >90% | Core download logic, error handling |
| `transcription_backends.py` | >85% | All 4 backends, API integration |
| `transcriber.py` | >90% | Output generation, formatting |
| `playlist.py` | >95% | State management, persistence |
| `processor.py` | >80% | Workflow orchestration |
| `utils.py` | 100% | All utility functions |
| **Overall** | **>80%** | Core business logic |

## Test Markers

Use pytest markers to run specific test categories:

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Skip tests requiring API keys
pytest -m "not requires_api"

# Skip tests requiring MLX (Apple Silicon)
pytest -m "not requires_mlx"
```

### Available Markers

- `unit` - Unit tests (fast, isolated)
- `integration` - Integration tests (slower, multi-component)
- `slow` - Tests that take >1 second
- `requires_api` - Tests requiring API keys
- `requires_mlx` - Tests requiring MLX/Apple Silicon

## Mocking Strategy

### External Dependencies

All external dependencies are mocked:
- **yt-dlp**: Mocked with `unittest.mock.patch`
- **Whisper backends**: Mocked API clients and responses
- **File I/O**: Uses temporary directories
- **Network calls**: No actual HTTP requests

### Example Mock Patterns

```python
# Mock yt-dlp
@patch("app.downloader.yt_dlp.YoutubeDL")
def test_download(mock_ytdl_class):
    mock_ytdl = MagicMock()
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl
    # Test code

# Mock transcription backend
@patch("app.transcription_backends.get_transcription_backend")
def test_transcribe(mock_get_backend):
    mock_backend = MagicMock()
    mock_backend.transcribe.return_value = {...}
    mock_get_backend.return_value = mock_backend
    # Test code
```

## Running Tests in CI/CD

### GitHub Actions

The project includes a GitHub Actions workflow (`.github/workflows/tests.yml`) that:
- Runs on push to main/develop
- Tests on multiple OS (Ubuntu, macOS, Windows)
- Tests on Python 3.10, 3.11, 3.12
- Generates coverage reports
- Uploads to Codecov

### Local CI Simulation

```bash
# Run tests as CI would
make test-coverage-check

# This runs tests and fails if coverage < 80%
pytest --cov=app --cov=config --cov-fail-under=80
```

## Makefile Commands

Quick reference for make commands:

```bash
make help               # Show all available commands
make install-test       # Install test dependencies
make test              # Run all tests
make test-unit         # Run unit tests only
make test-integration  # Run integration tests only
make test-cov          # Run with coverage report
make test-fast         # Skip slow tests
make test-quick        # Quick test run (fast tests, minimal output)
make test-debug        # Verbose output with debugging
make clean             # Clean test artifacts
make lint              # Run linting checks
make format            # Format code with black
```

## Writing New Tests

### Test File Template

```python
"""Unit tests for <module>."""

import pytest
from unittest.mock import MagicMock, patch

from app.<module> import <Class>


class Test<Class>:
    """Tests for <Class> class."""

    def test_<behavior>(self, fixture1, fixture2):
        """Test <specific behavior>."""
        # Arrange
        obj = <Class>()

        # Act
        result = obj.method()

        # Assert
        assert result == expected
```

### Best Practices

1. **One assertion per test** (when possible)
2. **Clear test names** describing the behavior
3. **Use fixtures** for common setup
4. **Mock external dependencies**
5. **Test edge cases** and error conditions
6. **Add docstrings** explaining what's tested
7. **Follow AAA pattern** (Arrange, Act, Assert)

## Debugging Failed Tests

### Verbose Output

```bash
# Show detailed failure information
pytest -vv --tb=long

# Show print statements
pytest -s

# Show logging output
pytest --log-cli-level=DEBUG
```

### Running Specific Tests

```bash
# Run single test file
pytest tests/test_models.py

# Run single test class
pytest tests/test_models.py::TestVideoInfo

# Run single test method
pytest tests/test_models.py::TestVideoInfo::test_video_info_creation
```

### Debugging with pdb

```python
def test_example():
    import pdb; pdb.set_trace()
    # Test code
```

Then run:
```bash
pytest -s tests/test_example.py
```

## Test Performance

### Timing Tests

```bash
# Show slowest tests
pytest --durations=10

# Profile test execution
pytest --profile
```

### Parallel Execution

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run tests in parallel
pytest -n auto
```

## Continuous Improvement

### Adding Coverage

1. Run coverage report to find gaps:
   ```bash
   pytest --cov=app --cov-report=html
   ```

2. Open `htmlcov/index.html` and identify uncovered lines

3. Add tests for uncovered code paths

4. Verify coverage improved:
   ```bash
   pytest --cov=app --cov-report=term-missing
   ```

### Refactoring Tests

- Extract common setup to fixtures
- Remove duplicate test code
- Use parametrize for similar test cases
- Group related tests in classes

## Troubleshooting

### Import Errors

```bash
# Ensure project is in PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Or install in development mode
pip install -e .
```

### Fixture Not Found

Check that fixture is defined in `conftest.py` or in the same test file.

### Mock Not Working

Ensure you're patching at the import location:
```python
# Correct - patch where it's imported
@patch("app.downloader.yt_dlp.YoutubeDL")

# Incorrect - patching original location
@patch("yt_dlp.YoutubeDL")
```

## Resources

- [pytest Documentation](https://docs.pytest.org/)
- [pytest-mock Documentation](https://pytest-mock.readthedocs.io/)
- [pytest-cov Documentation](https://pytest-cov.readthedocs.io/)
- [Python unittest.mock Guide](https://docs.python.org/3/library/unittest.mock.html)
