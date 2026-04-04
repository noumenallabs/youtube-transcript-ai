# Tests for YouTube Transcript AI

This directory contains comprehensive unit and integration tests for the YouTube Transcript AI project.

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures and configuration
├── README.md                # This file
├── unit/                    # Unit tests directory
│   └── __init__.py
├── integration/             # Integration tests directory
│   └── __init__.py
├── test_models.py          # Tests for data models
├── test_downloader.py      # Tests for video downloader
├── test_backends.py        # Tests for transcription backends
├── test_transcriber.py     # Tests for transcriber
├── test_playlist.py        # Tests for playlist manager
├── test_processor.py       # Tests for video processor
├── test_utils.py           # Tests for utility functions
└── test_integration.py     # End-to-end integration tests
```

### Directory Organization

- **tests/unit/**: Contains unit tests that test individual components in isolation
- **tests/integration/**: Contains integration tests that test multiple components together
- **tests/**: Root level contains existing comprehensive test files

## Running Tests

### Install Test Dependencies

```bash
pip install -r requirements-test.txt
```

### Run All Tests

```bash
pytest
```

### Run with Coverage Report

```bash
pytest --cov=app --cov=config --cov-report=html
```

This will generate an HTML coverage report in `htmlcov/index.html`.

### Run Specific Test Files

```bash
# Run unit tests only
pytest tests/test_models.py

# Run integration tests only
pytest tests/test_integration.py -m integration
```

### Run Tests by Marker

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Skip tests requiring API keys
pytest -m "not requires_api"
```

### Run with Verbose Output

```bash
pytest -v
```

### Run with Debug Output

```bash
pytest -vv --tb=short
```

### Run Specific Test

```bash
pytest tests/test_models.py::TestVideoInfo::test_video_info_creation
```

### Run Tests in Parallel

```bash
# Run tests using multiple CPU cores (requires pytest-xdist)
pytest -n auto

# Run with specific number of workers
pytest -n 4
```

### Run Tests with Timeout

```bash
# Set timeout for tests (requires pytest-timeout)
pytest --timeout=30

# Set different timeout for specific markers
pytest --timeout=10 -m "not slow"
```

## Test Coverage

Current test coverage targets:

- **Models**: 100% coverage
- **Downloader**: >90% coverage
- **Transcription Backends**: >85% coverage
- **Transcriber**: >90% coverage
- **Playlist Manager**: >95% coverage
- **Processor**: >80% coverage
- **Utils**: 100% coverage
- **Integration Tests**: Key workflows covered

Overall target: >80% code coverage

## Test Categories

### Unit Tests

Unit tests test individual components in isolation with mocked dependencies:

- `test_models.py` - Data model validation and behavior
- `test_downloader.py` - Video downloading and playlist extraction (mocked yt-dlp)
- `test_backends.py` - Transcription backend implementations (mocked APIs)
- `test_transcriber.py` - Transcription orchestration
- `test_playlist.py` - State management and persistence
- `test_processor.py` - Main processing logic
- `test_utils.py` - Utility functions

### Integration Tests

Integration tests test complete workflows with multiple components:

- `test_integration.py` - End-to-end workflows from playlist URL to transcripts

## Writing New Tests

### Test Naming Convention

- Test files: `test_<module>.py`
- Test classes: `Test<ClassName>`
- Test functions: `test_<behavior>`

### Using Fixtures

Common fixtures are defined in `conftest.py`. All fixtures are automatically available to all tests:

```python
def test_example(sample_video, temp_dir, test_settings):
    """Test using shared fixtures."""
    # Use fixtures in your test
    assert sample_video.id == "test_video_123"
    assert temp_dir.exists()
```

### Available Fixtures

#### Core Fixtures
- **temp_dir**: Temporary directory that auto-cleans after test
- **test_settings**: Pre-configured Settings object for testing
- **clean_test_environment**: Ensures isolated test environment

#### Model Fixtures
- **sample_video**: VideoInfo instance for testing
- **sample_playlist**: PlaylistInfo with multiple videos
- **sample_app_state**: AppState with current processing context
- **mock_app_state**: Alternative AppState with more fields

#### Mock Data Fixtures
- **mock_yt_dlp_info**: Mock data from yt-dlp (deprecated, use mock_video_info)
- **mock_video_info**: Comprehensive single video info dictionary
- **mock_playlist_info**: Comprehensive playlist info with entries
- **mock_transcription_result**: Mock transcription result with segments

#### File Fixtures
- **sample_audio_file**: Basic temporary audio file (deprecated)
- **tmp_audio_file**: Realistic temporary audio file with proper structure
- **state_file_with_data**: Pre-populated state.json file
- **mock_file_handle**: Mock file handle for file operations

#### Mock Service Fixtures
- **mock_ydl**: Fully configured mock yt-dlp YoutubeDL instance
- **mock_mlx_whisper**: Mock MLX Whisper transcription
- **mock_openai_client**: Mock OpenAI API client
- **mock_groq_client**: Mock Groq API client
- **mock_whisper_model**: Mock local Whisper model
- **mock_http_response**: Generic HTTP response mock

#### Callback Fixtures
- **mock_progress_callback**: Mock progress callback function

### Mocking External Dependencies

#### Using mock_ydl Fixture

The `mock_ydl` fixture provides a comprehensive mock of yt-dlp's YoutubeDL:

```python
from unittest.mock import patch

def test_download_with_mock_ydl(mock_ydl):
    """Test video download using the mock_ydl fixture."""
    with patch('app.downloader.yt_dlp.YoutubeDL') as mock_ytdl_class:
        # Configure the mock to return our fixture
        mock_ytdl_class.return_value.__enter__.return_value = mock_ydl

        # Now test your downloader code
        # The mock_ydl will handle extract_info, download, etc.
        downloader = VideoDownloader(settings)
        result = downloader.download("https://youtube.com/watch?v=test")

        # Verify mock was called correctly
        mock_ydl.extract_info.assert_called_once()
```

#### Manual Mocking

```python
from unittest.mock import patch, MagicMock

@patch("app.downloader.yt_dlp.YoutubeDL")
def test_with_manual_mock(mock_ytdl_class):
    """Test with manually configured mock."""
    mock_ytdl = MagicMock()
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl
    mock_ytdl.extract_info.return_value = {"id": "test", "title": "Test"}
    # Test code here
```

### Testing Async Code

```python
@pytest.mark.asyncio
async def test_async_function():
    """Test async function."""
    result = await some_async_function()
    assert result is not None
```

## Continuous Integration

These tests are designed to run in CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Run tests
  run: |
    pip install -r requirements-test.txt
    pytest --cov=app --cov-report=xml

- name: Upload coverage
  uses: codecov/codecov-action@v3
```

## Test Best Practices

1. **Isolation**: Each test should be independent and not rely on other tests
2. **Mocking**: Mock external dependencies (API calls, file I/O, network)
3. **Fixtures**: Use fixtures for common test data and setup
4. **Assertions**: Use clear, specific assertions
5. **Documentation**: Add docstrings explaining what each test does
6. **Markers**: Use pytest markers to categorize tests
7. **Coverage**: Aim for high coverage but focus on meaningful tests

## Fixture Reference

### temp_dir
Creates a temporary directory that is automatically cleaned up after the test.

**Type**: `Path`
**Auto-cleanup**: Yes
**Usage**:
```python
def test_file_operations(temp_dir):
    test_file = temp_dir / "test.txt"
    test_file.write_text("content")
    assert test_file.exists()
```

### test_settings
Pre-configured Settings object with test-appropriate values.

**Type**: `Settings`
**Dependencies**: temp_dir
**Usage**:
```python
def test_with_settings(test_settings):
    assert test_settings.WHISPER_BACKEND == "mlx"
    assert test_settings.OUTPUT_DIR.exists()
```

### mock_ydl
Comprehensive mock of yt-dlp's YoutubeDL instance.

**Type**: `MagicMock`
**Methods Mocked**: extract_info, download, prepare_filename, sanitize_info
**Usage**:
```python
def test_downloader(mock_ydl):
    with patch('app.downloader.yt_dlp.YoutubeDL') as mock_class:
        mock_class.return_value.__enter__.return_value = mock_ydl
        # Your test code
```

### mock_video_info
Complete video information dictionary as returned by yt-dlp.

**Type**: `Dict[str, Any]`
**Fields**: id, title, url, duration, formats, etc.
**Usage**:
```python
def test_video_parsing(mock_video_info):
    assert mock_video_info["id"] == "test_video_123"
    assert mock_video_info["duration"] == 300
```

### mock_playlist_info
Complete playlist information with multiple video entries.

**Type**: `Dict[str, Any]`
**Dependencies**: mock_video_info
**Usage**:
```python
def test_playlist_parsing(mock_playlist_info):
    assert len(mock_playlist_info["entries"]) == 2
    assert mock_playlist_info["_type"] == "playlist"
```

### tmp_audio_file
Realistic temporary audio file with proper structure.

**Type**: `Path`
**Format**: m4a
**Auto-cleanup**: Yes
**Usage**:
```python
def test_audio_processing(tmp_audio_file):
    assert tmp_audio_file.exists()
    assert tmp_audio_file.suffix == ".m4a"
```

### mock_transcription_result
Mock transcription output with text and segments.

**Type**: `Dict[str, Any]`
**Fields**: text, language, segments
**Usage**:
```python
def test_transcription(mock_transcription_result):
    assert "text" in mock_transcription_result
    assert len(mock_transcription_result["segments"]) == 2
```

### clean_test_environment
Ensures isolated test environment with cleared env vars.

**Auto-use**: No (must be explicitly requested)
**Dependencies**: temp_dir, monkeypatch
**Usage**:
```python
def test_isolated(clean_test_environment):
    # Environment is clean, no API keys set
    import os
    assert "OPENAI_API_KEY" not in os.environ
```

## Troubleshooting

### Tests Fail Due to Missing Dependencies

```bash
pip install -r requirements-test.txt
```

### Tests Create Files in Wrong Location

Make sure you're using the `temp_dir` fixture which provides a temporary directory that's automatically cleaned up.

### Mock Not Working

Ensure you're patching at the correct import location:

```python
# Patch where it's used, not where it's defined
@patch("app.downloader.yt_dlp.YoutubeDL")  # Correct
# Not: @patch("yt_dlp.YoutubeDL")
```

### Coverage Report Not Generated

Make sure pytest-cov is installed:

```bash
pip install pytest-cov
```

## Additional Resources

- [pytest documentation](https://docs.pytest.org/)
- [pytest-mock documentation](https://pytest-mock.readthedocs.io/)
- [pytest-cov documentation](https://pytest-cov.readthedocs.io/)
