#!/usr/bin/env python
"""Main CLI entry point for YouTube Transcript AI."""

import logging
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.logging import RichHandler

from config import settings, ensure_directories
from app.factory import AppFactory

console = Console()


def setup_logging(verbose: bool = False) -> None:
    """
    Set up logging configuration.

    Args:
        verbose: Enable debug logging
    """
    level = logging.DEBUG if verbose else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(console=console, rich_tracebacks=True),
            logging.FileHandler(settings.LOG_FILE),
        ],
    )


@click.group()
@click.version_option(version="0.1.0")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
def cli(verbose: bool):
    """YouTube Transcript AI - Transcribe YouTube videos and playlists with Whisper."""
    setup_logging(verbose)
    ensure_directories()


@cli.command()
@click.argument("playlist_url")
@click.option("--backend", "-b", default=None, help="Transcription backend (mlx, openai, groq, local)")
@click.option("--model", "-m", default=None, help="Whisper model name")
def transcribe(playlist_url: str, backend: str, model: str):
    """
    Transcribe a YouTube video or playlist.

    PLAYLIST_URL: YouTube video or playlist URL
    """
    try:
        processor = AppFactory.create_processor(backend=backend, model=model)
        processor.process_playlist(playlist_url)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user. Progress has been saved.[/yellow]")
        console.print("[yellow]Run 'python main.py resume' to continue.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
@click.option("--backend", "-b", default=None, help="Transcription backend (mlx, openai, groq, local)")
@click.option("--model", "-m", default=None, help="Whisper model name")
def resume(backend: str, model: str):
    """Resume interrupted transcription."""
    try:
        processor = AppFactory.create_processor(backend=backend, model=model)
        processor.resume()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user. Progress has been saved.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
def status():
    """Show current processing status."""
    try:
        processor = AppFactory.create_processor()
        processor.get_status()
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
@click.confirmation_option(prompt="Are you sure you want to reset the state?")
def reset():
    """Reset state and start fresh."""
    try:
        processor = AppFactory.create_processor()
        processor.reset()
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
@click.option("--backend", "-b", default=None, help="Transcription backend (mlx, openai, groq, local)")
@click.option("--model", "-m", default=None, help="Whisper model name")
def retry_failed(backend: str, model: str):
    """Retry only failed videos."""
    try:
        processor = AppFactory.create_processor(backend=backend, model=model)
        processor.retry_failed()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user. Progress has been saved.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
def config():
    """Show current configuration."""
    console.print("[bold cyan]Current Configuration:[/bold cyan]\n")

    # Transcription backend
    console.print("[bold yellow]Transcription Backend:[/bold yellow]")
    console.print(f"  Backend: {settings.WHISPER_BACKEND}")
    console.print(f"  Model: {settings.WHISPER_MODEL}")
    console.print(f"  Language: {settings.WHISPER_LANGUAGE or 'auto-detect'}")

    if settings.WHISPER_BACKEND == "openai":
        console.print(f"  OpenAI API Key: {'✓ Set' if settings.OPENAI_API_KEY else '✗ Not set'}")
    elif settings.WHISPER_BACKEND == "groq":
        console.print(f"  Groq API Key: {'✓ Set' if settings.GROQ_API_KEY else '✗ Not set'}")

    # Paths
    console.print(f"\n[bold yellow]Paths:[/bold yellow]")
    console.print(f"  Output Directory: {settings.OUTPUT_DIR}")
    console.print(f"  Temp Directory: {settings.TEMP_DIR}")
    console.print(f"  State File: {settings.STATE_FILE}")
    console.print(f"  Log File: {settings.LOG_FILE}")

    # Download settings
    console.print(f"\n[bold yellow]Download Settings:[/bold yellow]")
    console.print(f"  Audio Format: {settings.AUDIO_FORMAT}")
    console.print(f"  Audio Quality: {settings.AUDIO_QUALITY} kbps")

    # Processing
    console.print(f"\n[bold yellow]Processing:[/bold yellow]")
    console.print(f"  Max Retries: {settings.MAX_RETRIES}")
    console.print(f"  Delete Audio: {settings.DELETE_AUDIO_AFTER_TRANSCRIPTION}")

    # Output formats
    console.print(f"\n[bold yellow]Output Formats:[/bold yellow]")
    console.print(f"  Text: {settings.SAVE_TEXT}")
    console.print(f"  VTT: {settings.SAVE_VTT}")
    console.print(f"  SRT: {settings.SAVE_SRT}")


if __name__ == "__main__":
    cli()
