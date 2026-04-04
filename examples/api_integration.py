#!/usr/bin/env python
"""
API Integration Example for YouTube Transcript AI.

This example shows how to integrate YouTube Transcript AI
into your own Python applications programmatically.
"""

import sys
import json
from pathlib import Path
from typing import Optional, Callable

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.models import VideoInfo, VideoStatus, PlaylistInfo
from app.playlist import PlaylistManager
from rich.console import Console

console = Console()


class TranscriptAPI:
    """
    Simple API wrapper for YouTube Transcript AI.

    This class provides a clean interface for integrating
    transcription functionality into your applications.
    """

    def __init__(self, backend: str = "mlx", output_dir: Optional[Path] = None):
        """
        Initialize the Transcript API.

        Args:
            backend: Transcription backend ('mlx', 'groq', 'openai', 'local')
            output_dir: Optional custom output directory
        """
        self.downloader = VideoDownloader()
        self.transcriber = Transcriber(backend_type=backend)
        self.manager = PlaylistManager()
        self.output_dir = output_dir or Path("outputs")

    def transcribe_video(
        self,
        video_url: str,
        on_progress: Optional[Callable[[str, float], None]] = None,
        cleanup_audio: bool = True
    ) -> dict:
        """
        Transcribe a single YouTube video.

        Args:
            video_url: YouTube video URL
            on_progress: Optional callback(stage, percent) for progress updates
            cleanup_audio: Delete audio file after transcription

        Returns:
            Dictionary with transcript data and metadata

        Example:
            >>> api = TranscriptAPI()
            >>> result = api.transcribe_video(
            ...     "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            ...     on_progress=lambda stage, pct: print(f"{stage}: {pct:.1f}%")
            ... )
            >>> print(result['text'])
        """
        # Create video info (we'll get metadata during download)
        video = VideoInfo(
            id="temp",
            title="temp",
            url=video_url,
            status=VideoStatus.PENDING
        )

        try:
            # Download audio
            if on_progress:
                on_progress("downloading", 0)

            def download_callback(d):
                if on_progress and d['status'] == 'downloading':
                    if d.get('total_bytes'):
                        percent = (d.get('downloaded_bytes', 0) / d['total_bytes']) * 100
                        on_progress("downloading", percent)

            audio_path = self.downloader.download_audio(video, progress_callback=download_callback)

            if on_progress:
                on_progress("downloading", 100)

            # Transcribe
            if on_progress:
                on_progress("transcribing", 0)

            def transcribe_callback(percent):
                if on_progress:
                    on_progress("transcribing", percent)

            output_dir = self.transcriber.transcribe(
                audio_path,
                video,
                progress_callback=transcribe_callback
            )

            if on_progress:
                on_progress("transcribing", 100)

            # Read results
            transcript_file = output_dir / "transcript.txt"
            vtt_file = output_dir / "transcript.vtt"
            metadata_file = output_dir / "metadata.json"

            result = {
                "success": True,
                "video_url": video_url,
                "output_dir": str(output_dir),
                "text": transcript_file.read_text(encoding="utf-8") if transcript_file.exists() else "",
                "vtt": vtt_file.read_text(encoding="utf-8") if vtt_file.exists() else "",
                "metadata": json.loads(metadata_file.read_text()) if metadata_file.exists() else {},
            }

            # Cleanup
            if cleanup_audio and audio_path.exists():
                audio_path.unlink()

            return result

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "video_url": video_url,
            }

    def transcribe_playlist(
        self,
        playlist_url: str,
        on_video_complete: Optional[Callable[[int, int, dict], None]] = None,
        on_video_failed: Optional[Callable[[int, int, str], None]] = None,
    ) -> dict:
        """
        Transcribe an entire YouTube playlist.

        Args:
            playlist_url: YouTube playlist URL
            on_video_complete: Callback(current, total, result) when video completes
            on_video_failed: Callback(current, total, error) when video fails

        Returns:
            Dictionary with playlist results

        Example:
            >>> api = TranscriptAPI()
            >>> def on_complete(current, total, result):
            ...     print(f"Video {current}/{total}: {result['metadata']['video_title']}")
            >>> result = api.transcribe_playlist(playlist_url, on_video_complete=on_complete)
        """
        try:
            # Get playlist info
            playlist = self.downloader.get_playlist_info(playlist_url)

            results = {
                "success": True,
                "playlist_url": playlist_url,
                "playlist_title": playlist.title,
                "total_videos": len(playlist.videos),
                "completed": [],
                "failed": [],
            }

            # Process each video
            for i, video in enumerate(playlist.videos, 1):
                try:
                    # Transcribe video
                    video_result = self.transcribe_video(video.url)

                    if video_result["success"]:
                        results["completed"].append(video_result)
                        if on_video_complete:
                            on_video_complete(i, len(playlist.videos), video_result)
                    else:
                        results["failed"].append({
                            "video_url": video.url,
                            "error": video_result.get("error", "Unknown error")
                        })
                        if on_video_failed:
                            on_video_failed(i, len(playlist.videos), video_result.get("error", "Unknown"))

                except Exception as e:
                    results["failed"].append({
                        "video_url": video.url,
                        "error": str(e)
                    })
                    if on_video_failed:
                        on_video_failed(i, len(playlist.videos), str(e))

            return results

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "playlist_url": playlist_url,
            }

    def get_transcript(self, video_url: str) -> Optional[str]:
        """
        Quick helper to get just the transcript text.

        Args:
            video_url: YouTube video URL

        Returns:
            Transcript text or None if failed

        Example:
            >>> api = TranscriptAPI()
            >>> text = api.get_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
            >>> print(text[:100])
        """
        result = self.transcribe_video(video_url)
        return result.get("text") if result.get("success") else None


def example_simple_integration():
    """Example: Simple integration - transcribe one video."""
    console.print("[bold cyan]Example 1: Simple Video Transcription[/bold cyan]\n")

    # Initialize API
    api = TranscriptAPI(backend="mlx")  # or "groq", "openai", "local"

    # Transcribe video
    video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    console.print(f"Transcribing: {video_url}\n")

    result = api.transcribe_video(video_url)

    if result["success"]:
        console.print("[bold green]✓ Transcription successful![/bold green]")
        console.print(f"\nTranscript preview:")
        console.print(f"[dim]{result['text'][:200]}...[/dim]")
        console.print(f"\nFull transcript saved to: {result['output_dir']}")
    else:
        console.print(f"[bold red]✗ Transcription failed:[/bold red] {result['error']}")


def example_with_progress_callback():
    """Example: Integration with custom progress tracking."""
    console.print("[bold cyan]Example 2: Custom Progress Tracking[/bold cyan]\n")

    # Initialize API
    api = TranscriptAPI(backend="mlx")

    # Define progress callback
    def on_progress(stage: str, percent: float):
        console.print(f"[cyan]{stage.capitalize()}:[/cyan] {percent:.1f}%")

    # Transcribe with progress tracking
    video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    console.print(f"Transcribing: {video_url}\n")

    result = api.transcribe_video(video_url, on_progress=on_progress)

    if result["success"]:
        console.print("\n[bold green]✓ Complete![/bold green]")
        console.print(f"Saved to: {result['output_dir']}")


def example_playlist_with_callbacks():
    """Example: Playlist transcription with callbacks."""
    console.print("[bold cyan]Example 3: Playlist with Callbacks[/bold cyan]\n")

    # Initialize API
    api = TranscriptAPI(backend="mlx")

    # Define callbacks
    def on_complete(current: int, total: int, result: dict):
        title = result['metadata'].get('video_title', 'Unknown')
        console.print(f"[green]✓ {current}/{total}:[/green] {title}")

    def on_failed(current: int, total: int, error: str):
        console.print(f"[red]✗ {current}/{total}:[/red] {error}")

    # Transcribe playlist
    playlist_url = "https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID"

    console.print(f"Processing: {playlist_url}\n")

    result = api.transcribe_playlist(
        playlist_url,
        on_video_complete=on_complete,
        on_video_failed=on_failed
    )

    # Print summary
    console.print(f"\n[bold cyan]Summary:[/bold cyan]")
    console.print(f"  Total: {result['total_videos']}")
    console.print(f"  [green]Completed: {len(result['completed'])}[/green]")
    console.print(f"  [red]Failed: {len(result['failed'])}[/red]")


def example_quick_transcript():
    """Example: Quick helper method to get transcript text."""
    console.print("[bold cyan]Example 4: Quick Transcript Text[/bold cyan]\n")

    # Initialize API
    api = TranscriptAPI(backend="mlx")

    # Get transcript text directly
    video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    console.print(f"Getting transcript: {video_url}\n")

    text = api.get_transcript(video_url)

    if text:
        console.print("[bold green]✓ Got transcript![/bold green]")
        console.print(f"\nPreview:\n[dim]{text[:300]}...[/dim]")
    else:
        console.print("[bold red]✗ Failed to get transcript[/bold red]")


def example_custom_output_processing():
    """Example: Custom processing of transcription results."""
    console.print("[bold cyan]Example 5: Custom Output Processing[/bold cyan]\n")

    # Initialize API
    api = TranscriptAPI(backend="mlx")

    video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    result = api.transcribe_video(video_url)

    if result["success"]:
        # Extract metadata
        metadata = result["metadata"]
        console.print(f"[bold]Video:[/bold] {metadata.get('video_title', 'N/A')}")
        console.print(f"[bold]Duration:[/bold] {metadata.get('duration', 'N/A')}s")
        console.print(f"[bold]Language:[/bold] {metadata.get('language', 'N/A')}")

        # Word count
        text = result["text"]
        word_count = len(text.split())
        console.print(f"[bold]Word Count:[/bold] {word_count:,}")

        # Save to custom location
        custom_output = Path("my_transcripts") / f"{metadata['video_id']}.txt"
        custom_output.parent.mkdir(exist_ok=True)
        custom_output.write_text(text, encoding="utf-8")

        console.print(f"\n[green]✓ Saved to custom location:[/green] {custom_output}")


def main():
    """Run API integration examples."""
    console.print("\n[bold blue]═══════════════════════════════════════════════════[/bold blue]")
    console.print("[bold blue]   YouTube Transcript AI - API Integration        [/bold blue]")
    console.print("[bold blue]═══════════════════════════════════════════════════[/bold blue]\n")

    console.print("[bold]Choose an example:[/bold]")
    console.print("1. Simple video transcription")
    console.print("2. With progress callbacks")
    console.print("3. Playlist with callbacks")
    console.print("4. Quick transcript text")
    console.print("5. Custom output processing")
    console.print("0. Exit\n")

    choice = console.input("[cyan]Enter choice (0-5):[/cyan] ")

    console.print()

    if choice == "1":
        example_simple_integration()
    elif choice == "2":
        example_with_progress_callback()
    elif choice == "3":
        example_playlist_with_callbacks()
    elif choice == "4":
        example_quick_transcript()
    elif choice == "5":
        example_custom_output_processing()
    elif choice == "0":
        console.print("[dim]Goodbye![/dim]")
    else:
        console.print("[red]Invalid choice. Please run again.[/red]")


if __name__ == "__main__":
    main()
