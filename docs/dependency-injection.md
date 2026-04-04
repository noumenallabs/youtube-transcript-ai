# Dependency Injection

This document describes the dependency injection pattern used in the YouTube Transcript AI application.

## Overview

The application uses **constructor injection** to provide dependencies to components. This makes the codebase:
- More testable (inject mocks instead of patching)
- More flexible (swap implementations easily)
- More maintainable (explicit dependencies)
- Easier to understand (clear dependency graph)

## Core Components

### VideoWorkflow

The pure business logic layer that handles video processing:

```python
from app.workflow import VideoWorkflow
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager

# Create dependencies
downloader = VideoDownloader()
transcriber = Transcriber(backend_type="mlx")
manager = PlaylistManager()

# Inject dependencies
workflow = VideoWorkflow(
    downloader=downloader,
    transcriber=transcriber,
    manager=manager,
)
```

**Optional Dependencies**: All dependencies are optional. If not provided, default instances are created automatically:

```python
# Uses default dependencies
workflow = VideoWorkflow()
```

### VideoProcessor

The main orchestrator that coordinates video processing with UI:

```python
from app.processor import VideoProcessor
from app.workflow import VideoWorkflow
from app.ui import ProgressRenderer

# Create dependencies
workflow = VideoWorkflow()  # Handles business logic
renderer = ProgressRenderer()  # Handles UI

# Inject dependencies
processor = VideoProcessor(
    workflow=workflow,
    renderer=renderer,
)
```

**Optional Dependencies**: All dependencies are optional. If not provided, default instances are created automatically:

```python
# Uses default dependencies
processor = VideoProcessor()
```

### Transcriber

Handles audio transcription with configurable backends:

```python
from app.transcriber import Transcriber

# With backend configuration
transcriber = Transcriber(
    backend_type="openai",
    model_name="whisper-1"
)
```

### PlaylistManager

Manages playlist state and persistence:

```python
from app.playlist import PlaylistManager
from pathlib import Path

# With custom state file
manager = PlaylistManager(state_file=Path("custom_state.json"))

# With default state file
manager = PlaylistManager()
```

### ProgressRenderer

Handles UI rendering and progress display:

```python
from app.ui import ProgressRenderer
from rich.console import Console

# With custom console
console = Console()
renderer = ProgressRenderer(console=console)

# With default console
renderer = ProgressRenderer()
```

## AppFactory

The `AppFactory` provides convenient methods for creating components with proper wiring:

```python
from app.factory import AppFactory

# Create processor with all defaults
processor = AppFactory.create_processor()

# Create processor with specific backend
processor = AppFactory.create_processor(
    backend="openai",
    model="whisper-1"
)

# Create processor with custom dependencies
custom_transcriber = Transcriber(backend_type="groq")
processor = AppFactory.create_processor(
    transcriber=custom_transcriber
)
```

### Factory Methods

- `create_video_downloader()` - Creates a VideoDownloader
- `create_transcriber(backend, model)` - Creates a Transcriber
- `create_playlist_manager()` - Creates a PlaylistManager
- `create_progress_renderer(console)` - Creates a ProgressRenderer
- `create_workflow(...)` - Creates a fully configured VideoWorkflow
- `create_processor(...)` - Creates a fully configured VideoProcessor

## Testing with Dependency Injection

### Before (with patching)

```python
@patch("app.processor.VideoDownloader")
@patch("app.processor.Transcriber")
def test_processor(mock_downloader, mock_transcriber):
    processor = VideoProcessor()
    processor.downloader = MagicMock()
    # ... test code
```

### After (with dependency injection)

```python
def test_processor():
    # Create mocks
    mock_downloader = MagicMock()
    mock_transcriber = MagicMock()
    mock_manager = MagicMock()
    mock_renderer = MagicMock()

    # Inject mocks
    processor = VideoProcessor(
        downloader=mock_downloader,
        transcriber=mock_transcriber,
        manager=mock_manager,
        renderer=mock_renderer,
    )

    # Test with clean mocks
    processor.process_playlist("https://example.com")
    mock_downloader.get_playlist_info.assert_called_once()
```

### Benefits for Testing

1. **No patching required** - Inject mocks directly
2. **Cleaner test code** - Explicit dependencies
3. **Better isolation** - Each test has its own mocks
4. **Easier debugging** - Clear what's being mocked
5. **Type safety** - IDEs understand mock types

## CLI Integration

The CLI uses the factory to create components:

```python
from app.factory import AppFactory

@click.command()
@click.option("--backend", default=None)
def transcribe(url: str, backend: str):
    # Factory handles dependency wiring
    processor = AppFactory.create_processor(backend=backend)
    processor.process_playlist(url)
```

## Custom Implementations

You can easily swap implementations by creating custom classes and injecting them:

```python
from app.ui import IProgressReporter

class CustomProgressReporter(IProgressReporter):
    """Custom progress reporter for headless mode."""

    def report_download_progress(self, percent: float) -> None:
        # Custom implementation
        print(f"Download: {percent}%")

    # ... implement other methods

# Use custom reporter
custom_reporter = CustomProgressReporter()
processor = VideoProcessor(
    progress_renderer=custom_reporter
)
```

## Dependency Graph

```
VideoProcessor
├── VideoWorkflow
│   ├── VideoDownloader
│   ├── Transcriber
│   │   └── TranscriptionBackend (interface)
│   │       ├── MLXBackend
│   │       ├── OpenAIBackend
│   │       ├── GroqBackend
│   │       └── LocalBackend
│   └── PlaylistManager
└── ProgressRenderer (IProgressReporter)
    └── Console
```

## Best Practices

1. **Use the factory in production code** - `AppFactory.create_processor()`
2. **Use direct injection in tests** - `VideoProcessor(downloader=mock_downloader)`
3. **Inject interfaces, not implementations** - Use `IProgressReporter` not `ProgressRenderer`
4. **Keep dependencies optional** - Provide sensible defaults
5. **Document required dependencies** - Make it clear what each component needs

## Migration Notes

If you're updating existing code:

1. Replace `VideoProcessor()` with `AppFactory.create_processor()`
2. Update tests to use dependency injection fixtures
3. Remove `@patch` decorators in favor of mock injection
4. Update CLI commands to pass backend options to factory

## Example: Complete Integration

```python
from app.factory import AppFactory
from app.ui import NullProgressReporter

# Headless mode with no UI
processor = AppFactory.create_processor(
    backend="groq",
    model="whisper-large-v3-turbo",
    renderer=NullProgressReporter()  # Silent mode
)

# Process playlist
processor.process_playlist("https://youtube.com/playlist?list=...")
```
