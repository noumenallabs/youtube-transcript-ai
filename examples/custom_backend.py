#!/usr/bin/env python
"""
Custom Backend Example for YouTube Transcript AI.

This example shows how to use different transcription backends
(MLX, Groq, OpenAI, Local Whisper) for different use cases.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.transcriber import Transcriber
from app.downloader import VideoDownloader
from app.models import VideoInfo, VideoStatus
from rich.console import Console
from rich.table import Table

console = Console()


def example_mlx_backend():
    """
    Example: Use MLX backend (Apple Silicon only).

    Fastest option for Mac users with M1/M2/M3 chips.
    Runs locally, no API key needed.
    """
    console.print("[bold cyan]Example 1: MLX Backend (Apple Silicon)[/bold cyan]\n")

    try:
        # Initialize transcriber with MLX backend
        transcriber = Transcriber(
            backend_type="mlx",
            model_name="mlx-community/whisper-large-v3-turbo"
        )

        console.print("[green]✓ MLX backend initialized successfully[/green]")
        console.print("[dim]  Speed: ~10-20x real-time[/dim]")
        console.print("[dim]  Cost: FREE (runs locally)[/dim]")
        console.print("[dim]  Best for: Apple Silicon Macs[/dim]\n")

        return transcriber

    except Exception as e:
        console.print(f"[red]✗ MLX backend failed:[/red] {e}")
        console.print("[yellow]Note: MLX requires Apple Silicon (M1/M2/M3)[/yellow]")
        return None


def example_groq_backend():
    """
    Example: Use Groq API backend.

    Fast cloud-based option with free tier.
    Works on all platforms.
    """
    console.print("[bold cyan]Example 2: Groq API Backend[/bold cyan]\n")

    # Check for API key
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        console.print("[yellow]⚠ GROQ_API_KEY not set in environment[/yellow]")
        console.print("[dim]Get a free key from: https://console.groq.com[/dim]\n")
        return None

    try:
        # Initialize transcriber with Groq backend
        transcriber = Transcriber(
            backend_type="groq",
            model_name="whisper-large-v3-turbo"
        )

        console.print("[green]✓ Groq backend initialized successfully[/green]")
        console.print("[dim]  Speed: Very fast (cloud-based)[/dim]")
        console.print("[dim]  Cost: FREE tier available[/dim]")
        console.print("[dim]  Best for: All platforms, fast processing[/dim]\n")

        return transcriber

    except Exception as e:
        console.print(f"[red]✗ Groq backend failed:[/red] {e}")
        return None


def example_openai_backend():
    """
    Example: Use OpenAI API backend.

    Most reliable cloud option, but paid.
    Works on all platforms.
    """
    console.print("[bold cyan]Example 3: OpenAI API Backend[/bold cyan]\n")

    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        console.print("[yellow]⚠ OPENAI_API_KEY not set in environment[/yellow]")
        console.print("[dim]Get a key from: https://platform.openai.com[/dim]\n")
        return None

    try:
        # Initialize transcriber with OpenAI backend
        transcriber = Transcriber(
            backend_type="openai",
            model_name="whisper-1"
        )

        console.print("[green]✓ OpenAI backend initialized successfully[/green]")
        console.print("[dim]  Speed: Fast (cloud-based)[/dim]")
        console.print("[dim]  Cost: $0.006/minute[/dim]")
        console.print("[dim]  Best for: Reliability, enterprise use[/dim]\n")

        return transcriber

    except Exception as e:
        console.print(f"[red]✗ OpenAI backend failed:[/red] {e}")
        return None


def example_local_backend():
    """
    Example: Use local Whisper backend.

    Runs on CPU/CUDA, works offline.
    Slower but fully private.
    """
    console.print("[bold cyan]Example 4: Local Whisper Backend[/bold cyan]\n")

    try:
        # Initialize transcriber with local backend
        transcriber = Transcriber(
            backend_type="local",
            model_name="base"  # Options: tiny, base, small, medium, large
        )

        console.print("[green]✓ Local Whisper backend initialized successfully[/green]")
        console.print("[dim]  Speed: ~2x real-time (CPU)[/dim]")
        console.print("[dim]  Cost: FREE (runs locally)[/dim]")
        console.print("[dim]  Best for: Privacy, offline use[/dim]\n")

        return transcriber

    except Exception as e:
        console.print(f"[red]✗ Local backend failed:[/red] {e}")
        console.print("[yellow]Install with: pip install openai-whisper[/yellow]")
        return None


def compare_backends():
    """Compare all available backends."""
    console.print("[bold cyan]Backend Comparison[/bold cyan]\n")

    # Create comparison table
    table = Table(title="Transcription Backend Comparison")

    table.add_column("Backend", style="cyan", no_wrap=True)
    table.add_column("Platform", style="blue")
    table.add_column("Speed", style="green")
    table.add_column("Cost", style="yellow")
    table.add_column("Quality", style="magenta")
    table.add_column("Best For", style="white")

    table.add_row(
        "MLX",
        "Apple Silicon",
        "⚡⚡⚡⚡⚡ Fastest",
        "FREE",
        "★★★★★",
        "Mac M1/M2/M3"
    )
    table.add_row(
        "Groq",
        "All",
        "⚡⚡⚡⚡ Very Fast",
        "FREE tier",
        "★★★★★",
        "Free cloud option"
    )
    table.add_row(
        "OpenAI",
        "All",
        "⚡⚡⚡ Fast",
        "$0.006/min",
        "★★★★★",
        "Reliability"
    )
    table.add_row(
        "Local",
        "All",
        "⚡ Slow",
        "FREE",
        "★★★★★",
        "Privacy/Offline"
    )

    console.print(table)
    console.print()


def transcribe_with_backend(backend_type: str, test_video_url: str):
    """
    Transcribe a test video with specified backend.

    Args:
        backend_type: One of 'mlx', 'groq', 'openai', 'local'
        test_video_url: YouTube video URL to test with
    """
    console.print(f"\n[bold cyan]Testing {backend_type.upper()} Backend[/bold cyan]\n")

    try:
        # Initialize backend
        if backend_type == "mlx":
            transcriber = example_mlx_backend()
        elif backend_type == "groq":
            transcriber = example_groq_backend()
        elif backend_type == "openai":
            transcriber = example_openai_backend()
        elif backend_type == "local":
            transcriber = example_local_backend()
        else:
            console.print(f"[red]Unknown backend: {backend_type}[/red]")
            return

        if not transcriber:
            console.print("[yellow]Backend not available, skipping test[/yellow]")
            return

        # Download test video
        console.print("[dim]Downloading test video...[/dim]")
        downloader = VideoDownloader()

        # Create dummy video info
        video = VideoInfo(
            id="test",
            title="test_video",
            url=test_video_url,
            status=VideoStatus.PENDING
        )

        audio_path = downloader.download_audio(video)

        # Transcribe
        console.print("[dim]Transcribing...[/dim]")
        output_dir = transcriber.transcribe(audio_path, video)

        console.print(f"[bold green]✓ Success![/bold green]")
        console.print(f"[dim]Output: {output_dir}[/dim]\n")

        # Cleanup
        if audio_path.exists():
            audio_path.unlink()

    except Exception as e:
        console.print(f"[red]✗ Test failed:[/red] {e}\n")


def main():
    """Run custom backend examples."""
    console.print("\n[bold blue]═══════════════════════════════════════════════════[/bold blue]")
    console.print("[bold blue]    YouTube Transcript AI - Custom Backends       [/bold blue]")
    console.print("[bold blue]═══════════════════════════════════════════════════[/bold blue]\n")

    # Show comparison table
    compare_backends()

    # Show menu
    console.print("[bold]Choose an option:[/bold]")
    console.print("1. Test MLX backend")
    console.print("2. Test Groq backend")
    console.print("3. Test OpenAI backend")
    console.print("4. Test Local backend")
    console.print("5. Show comparison table")
    console.print("0. Exit\n")

    choice = console.input("[cyan]Enter choice (0-5):[/cyan] ")

    console.print()

    # Test video URL (short video for testing)
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    if choice == "1":
        example_mlx_backend()
    elif choice == "2":
        example_groq_backend()
    elif choice == "3":
        example_openai_backend()
    elif choice == "4":
        example_local_backend()
    elif choice == "5":
        compare_backends()
    elif choice == "0":
        console.print("[dim]Goodbye![/dim]")
    else:
        console.print("[red]Invalid choice. Please run again.[/red]")


if __name__ == "__main__":
    main()
