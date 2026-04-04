# UI Architecture

## Overview

The UI module (`app/ui.py`) provides a clean separation between business logic and presentation logic. It implements a renderer pattern that allows the application to run in both interactive and headless modes.

## Key Components

### IProgressReporter (Interface)

Abstract interface defining the contract for progress reporting:

```python
class IProgressReporter(ABC):
    """Abstract interface for progress reporting."""

    @abstractmethod
    def report_download_progress(self, percent: float) -> None:
        """Report download progress (0-100)."""

    @abstractmethod
    def report_transcribe_progress(self, percent: float) -> None:
        """Report transcription progress (0-100)."""

    @abstractmethod
    def report_video_complete(self, video: VideoInfo) -> None:
        """Report video processing complete."""

    @abstractmethod
    def report_overall_progress(self, current: int, total: int) -> None:
        """Report overall playlist progress."""
```

### ProgressRenderer

Full-featured Rich UI implementation for interactive mode:

- **Progress Bars**: Download, transcribe, and overall progress tracking
- **Live Display**: Real-time updates with header, progress, and status panels
- **Status Panel**: Shows current video, completion stats, and overall progress
- **Formatted Messages**: Success, error, warning, and info messages

**Key Methods:**

```python
# Setup
renderer = ProgressRenderer(console)
renderer.create_progress_bars(total_videos=10, completed=0)
renderer.setup_layout()

# Display
with renderer.start_live_display():
    renderer.update_layout(video, summary)
    renderer.update_download_progress(50.0)
    renderer.update_transcribe_progress(75.0)
    renderer.update_overall_progress(5, 10)

# Messages
renderer.print_success("Operation completed!")
renderer.print_error("Error occurred")
renderer.print_warning("Warning message")
renderer.print_info("Information")

# Summary
renderer.show_summary(summary_dict)
```

### NullProgressReporter

Silent implementation for headless mode:

- All methods are no-ops (do nothing)
- No console output
- Useful for automation, CI/CD, scripts
- Zero performance overhead

**Usage:**

```python
# Create headless processor
renderer = NullProgressReporter()
processor = VideoProcessor(renderer=renderer)

# Runs silently without any UI output
processor.process_playlist(url)
```

## Architecture Benefits

### 1. Separation of Concerns

- **Business Logic** (`VideoProcessor`): Focus on workflow, state management, error handling
- **UI Logic** (`ProgressRenderer`): Focus on rendering, formatting, user interaction
- **Interface** (`IProgressReporter`): Define contract between layers

### 2. Testability

```python
# Test business logic without UI
mock_renderer = Mock(spec=IProgressReporter)
processor = VideoProcessor(renderer=mock_renderer)

# Verify business logic called UI correctly
mock_renderer.report_download_progress.assert_called_with(50.0)
```

### 3. Flexibility

Easy to swap UI implementations:

```python
# Interactive mode
renderer = ProgressRenderer()

# Headless mode
renderer = NullProgressReporter()

# Custom renderer (e.g., JSON output, web UI)
renderer = CustomRenderer()

# All work with same VideoProcessor
processor = VideoProcessor(renderer=renderer)
```

### 4. Maintainability

- UI changes don't affect business logic
- Business logic changes don't affect UI
- Clear boundaries and responsibilities
- Easy to add new UI implementations

## Usage Patterns

### Standard Interactive Mode

```python
from app.factory import AppFactory

# Factory creates processor with ProgressRenderer by default
processor = AppFactory.create_processor()
processor.process_playlist(url)
```

### Headless Mode

```python
from app.ui import NullProgressReporter
from app.processor import VideoProcessor

renderer = NullProgressReporter()
processor = VideoProcessor(renderer=renderer)
processor.process_playlist(url)
```

### Custom Renderer

```python
class WebSocketRenderer(IProgressReporter):
    """Send progress updates via WebSocket."""

    def __init__(self, websocket):
        self.ws = websocket

    def report_download_progress(self, percent: float) -> None:
        self.ws.send({"type": "download", "progress": percent})

    # ... implement other methods

renderer = WebSocketRenderer(ws_connection)
processor = VideoProcessor(renderer=renderer)
```

### Testing

```python
from unittest.mock import Mock
from app.ui import IProgressReporter

# Create mock renderer
mock_renderer = Mock(spec=IProgressReporter)

# Inject into processor
processor = VideoProcessor(renderer=mock_renderer)

# Run business logic
processor.process_single_video(video)

# Verify UI calls
assert mock_renderer.report_download_progress.called
assert mock_renderer.report_transcribe_progress.called
```

## Design Patterns Used

### 1. Interface Segregation Principle (ISP)

`IProgressReporter` defines minimal interface needed by business logic.

### 2. Dependency Injection

`VideoProcessor` receives renderer through constructor, not creating it internally.

### 3. Strategy Pattern

Different rendering strategies (Rich UI, headless, custom) can be swapped at runtime.

### 4. Template Method Pattern

`ProgressRenderer` provides template for UI rendering, subclasses can override specific behaviors.

## Future Extensions

### Possible New Implementations

1. **JSONRenderer**: Output progress as JSON for parsing by other tools
2. **WebUIRenderer**: Send updates to web dashboard
3. **LoggingRenderer**: Write progress to structured logs
4. **TUIRenderer**: Alternative terminal UI using different library
5. **SlackRenderer**: Send progress updates to Slack channel

### Adding New Methods to Interface

If adding new progress events:

1. Add abstract method to `IProgressReporter`
2. Implement in `ProgressRenderer`
3. Implement as no-op in `NullProgressReporter`
4. Update all custom implementations

Example:

```python
# Add to interface
@abstractmethod
def report_error(self, error: str) -> None:
    """Report error occurred."""

# Implement in ProgressRenderer
def report_error(self, error: str) -> None:
    self.console.print(f"[red]Error: {error}[/red]")

# Implement in NullProgressReporter
def report_error(self, error: str) -> None:
    pass  # No-op
```

## Migration Guide

### Before (Tight Coupling)

```python
class VideoProcessor:
    def process_video(self, video):
        # UI code mixed with business logic
        console.print("[green]Downloading...[/green]")
        audio = self.download(video)

        console.print("[blue]Transcribing...[/blue]")
        transcript = self.transcribe(audio)
```

### After (Clean Separation)

```python
class VideoProcessor:
    def __init__(self, renderer: IProgressReporter):
        self.renderer = renderer

    def process_video(self, video):
        # Business logic only
        self.renderer.report_download_progress(0)
        audio = self.download(video)

        self.renderer.report_transcribe_progress(0)
        transcript = self.transcribe(audio)
```

## Best Practices

1. **Never import Rich directly in business logic**: Use renderer instead
2. **Keep interface minimal**: Only methods actually needed by business logic
3. **Make no-ops truly no-ops**: NullProgressReporter should have zero overhead
4. **Test with mock renderer**: Verify business logic works independently of UI
5. **Use factory pattern**: Let factory wire up dependencies correctly

## Related Files

- `/app/ui.py` - UI module implementation
- `/app/processor.py` - VideoProcessor using renderer
- `/app/factory.py` - AppFactory for dependency injection
- `/examples/headless_example.py` - Headless mode example
- `/test_ui_integration.py` - UI integration tests
