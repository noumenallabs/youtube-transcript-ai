#!/usr/bin/env python
"""Example: Using the VideoProcessor in headless mode with NullProgressReporter.

This demonstrates how to run the transcription pipeline without any UI output,
useful for automation, scripts, or CI/CD environments.
"""

import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.factory import AppFactory
from app.ui import NullProgressReporter
from app.processor import VideoProcessor
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager


def create_headless_processor() -> VideoProcessor:
    """
    Create a VideoProcessor configured for headless mode.

    Returns:
        VideoProcessor with NullProgressReporter (no UI output)
    """
    # Create components
    downloader = VideoDownloader()
    transcriber = Transcriber()
    manager = PlaylistManager()
    renderer = NullProgressReporter()  # Silent UI

    # Create processor with headless renderer
    processor = VideoProcessor(
        downloader=downloader,
        transcriber=transcriber,
        manager=manager,
        renderer=renderer,
    )

    return processor


def main():
    """Run headless transcription example."""
    # Example: Process a playlist without any UI output
    playlist_url = "https://www.youtube.com/playlist?list=EXAMPLE"

    print("Creating headless processor...")
    processor = create_headless_processor()

    print("Starting transcription (no progress UI)...")
    try:
        processor.process_playlist(playlist_url)
        print("Transcription completed successfully!")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
