#!/usr/bin/env python
"""
Basic Usage Example for YouTube Transcript AI.

This example demonstrates the simplest way to transcribe YouTube videos.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.factory import AppFactory
from rich.console import Console

console = Console()


def example_single_playlist():
    """Example: Transcribe a YouTube playlist."""
    console.print("[bold cyan]Example 1: Transcribe a Playlist[/bold cyan]\n")

    # Replace with your playlist URL
    playlist_url = "https://www.youtube.com/playlist?list=PLZoTAELRMXVMdJ5sqbCK2LiM0HhQVWNzm"

    console.print(f"Processing playlist: {playlist_url}\n")

    try:
        # Create processor
        processor = AppFactory.create_processor()

        # Process the playlist
        processor.process_playlist(playlist_url)

        console.print("\n[bold green]✓ Transcription completed successfully![/bold green]")
        console.print(f"[cyan]Transcripts saved to:[/cyan] outputs/")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user. Progress saved.[/yellow]")
        console.print("[yellow]Run this script again to resume.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


def example_resume_interrupted():
    """Example: Resume an interrupted transcription job."""
    console.print("[bold cyan]Example 2: Resume Interrupted Job[/bold cyan]\n")

    try:
        processor = AppFactory.create_processor()

        # Check if there's anything to resume
        if not processor.manager.state.current_playlist:
            console.print("[yellow]No interrupted job found to resume.[/yellow]")
            console.print("[dim]Start a new job with example_single_playlist()[/dim]")
            return

        # Resume processing
        console.print("Resuming previous job...\n")
        processor.resume()

        console.print("\n[bold green]✓ Resumed transcription completed![/bold green]")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted again. Progress saved.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


def example_check_status():
    """Example: Check status of current job."""
    console.print("[bold cyan]Example 3: Check Current Status[/bold cyan]\n")

    processor = AppFactory.create_processor()
    processor.get_status()


def example_retry_failed():
    """Example: Retry only failed videos."""
    console.print("[bold cyan]Example 4: Retry Failed Videos[/bold cyan]\n")

    try:
        processor = AppFactory.create_processor()

        if not processor.manager.state.current_playlist:
            console.print("[yellow]No playlist found. Start a new job first.[/yellow]")
            return

        # Retry failed videos
        processor.retry_failed()

        console.print("\n[bold green]✓ Retry completed![/bold green]")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted. Progress saved.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")


def example_reset_state():
    """Example: Reset state to start fresh."""
    console.print("[bold cyan]Example 5: Reset State[/bold cyan]\n")

    processor = AppFactory.create_processor()

    # Show current state
    console.print("Current state:")
    processor.get_status()

    # Confirm reset
    console.print("\n[yellow]This will clear all progress (transcripts are kept).[/yellow]")
    response = console.input("[yellow]Are you sure? (yes/no):[/yellow] ")

    if response.lower() in ['yes', 'y']:
        processor.reset()
        console.print("[bold green]✓ State reset successfully![/bold green]")
    else:
        console.print("[dim]Reset cancelled.[/dim]")


def main():
    """Run basic usage examples."""
    console.print("\n[bold blue]═══════════════════════════════════════════════════[/bold blue]")
    console.print("[bold blue]      YouTube Transcript AI - Basic Usage         [/bold blue]")
    console.print("[bold blue]═══════════════════════════════════════════════════[/bold blue]\n")

    # Show menu
    console.print("[bold]Choose an example:[/bold]")
    console.print("1. Transcribe a playlist")
    console.print("2. Resume interrupted job")
    console.print("3. Check current status")
    console.print("4. Retry failed videos")
    console.print("5. Reset state")
    console.print("0. Exit\n")

    choice = console.input("[cyan]Enter choice (0-5):[/cyan] ")

    console.print()

    if choice == "1":
        example_single_playlist()
    elif choice == "2":
        example_resume_interrupted()
    elif choice == "3":
        example_check_status()
    elif choice == "4":
        example_retry_failed()
    elif choice == "5":
        example_reset_state()
    elif choice == "0":
        console.print("[dim]Goodbye![/dim]")
    else:
        console.print("[red]Invalid choice. Please run again.[/red]")


if __name__ == "__main__":
    main()
