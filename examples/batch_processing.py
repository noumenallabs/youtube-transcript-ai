#!/usr/bin/env python
"""
Batch Processing Example for YouTube Transcript AI.

This example demonstrates how to process multiple playlists
sequentially or with custom logic.
"""

import sys
import time
from pathlib import Path
from typing import List, Dict

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.factory import AppFactory
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

console = Console()


def example_sequential_playlists():
    """
    Example: Process multiple playlists sequentially.

    Useful when you have several playlists to transcribe
    and want to process them one after another.
    """
    console.print("[bold cyan]Example 1: Sequential Playlist Processing[/bold cyan]\n")

    # List of playlists to process
    playlists = [
        "https://www.youtube.com/playlist?list=PLAYLIST_ID_1",
        "https://www.youtube.com/playlist?list=PLAYLIST_ID_2",
        "https://www.youtube.com/playlist?list=PLAYLIST_ID_3",
    ]

    console.print(f"[bold]Processing {len(playlists)} playlists sequentially[/bold]\n")

    results = []
    processor = AppFactory.create_processor()

    for i, playlist_url in enumerate(playlists, 1):
        console.print(f"\n[cyan]═══ Playlist {i}/{len(playlists)} ═══[/cyan]")
        console.print(f"URL: {playlist_url}\n")

        try:
            start_time = time.time()

            # Process playlist
            processor.process_playlist(playlist_url)

            elapsed = time.time() - start_time
            results.append({
                "playlist": i,
                "url": playlist_url,
                "status": "✓ Success",
                "time": f"{elapsed:.1f}s"
            })

            # Reset state for next playlist
            processor.reset()

            console.print(f"\n[green]✓ Playlist {i} completed in {elapsed:.1f}s[/green]")

        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted by user[/yellow]")
            break
        except Exception as e:
            console.print(f"\n[red]✗ Playlist {i} failed: {e}[/red]")
            results.append({
                "playlist": i,
                "url": playlist_url,
                "status": f"✗ Failed: {e}",
                "time": "N/A"
            })

    # Print summary
    print_batch_summary(results)


def example_batch_with_filters():
    """
    Example: Process playlists with custom filters.

    Skip videos based on criteria (duration, title, etc.)
    """
    console.print("[bold cyan]Example 2: Batch Processing with Filters[/bold cyan]\n")

    playlist_url = "https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID"

    console.print("Processing with filters:")
    console.print("  • Skip videos longer than 60 minutes")
    console.print("  • Skip videos with 'trailer' in title\n")

    try:
        processor = AppFactory.create_processor()

        # Get playlist info
        playlist = processor.downloader.get_playlist_info(playlist_url)

        # Apply filters
        original_count = len(playlist.videos)
        filtered_videos = []

        for video in playlist.videos:
            # Filter by duration (if available)
            if video.duration and video.duration > 3600:  # 60 minutes
                console.print(f"[dim]Skipping (too long): {video.title}[/dim]")
                continue

            # Filter by title
            if 'trailer' in video.title.lower():
                console.print(f"[dim]Skipping (trailer): {video.title}[/dim]")
                continue

            filtered_videos.append(video)

        # Update playlist with filtered videos
        playlist.videos = filtered_videos
        console.print(f"\n[cyan]Filtered: {original_count} → {len(filtered_videos)} videos[/cyan]\n")

        # Process filtered playlist
        processor.manager.state.current_playlist = playlist
        processor.manager.state.current_video_index = 0
        processor.manager.save_state()

        processor._process_videos()

        console.print("\n[bold green]✓ Filtered batch processing completed![/bold green]")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted. Progress saved.[/yellow]")
    except Exception as e:
        console.print(f"\n[red]✗ Error: {e}[/red]")


def example_resume_all_failed():
    """
    Example: Smart retry - only process videos that failed.

    Useful after network issues or temporary failures.
    """
    console.print("[bold cyan]Example 3: Smart Retry - Failed Videos Only[/bold cyan]\n")

    try:
        processor = AppFactory.create_processor()

        if not processor.manager.state.current_playlist:
            console.print("[yellow]No playlist found. Start a batch job first.[/yellow]")
            return

        # Count failed videos
        failed_videos = [
            v for v in processor.manager.state.current_playlist.videos
            if v.status.value == "failed"
        ]

        if not failed_videos:
            console.print("[green]No failed videos to retry![/green]")
            return

        console.print(f"[yellow]Found {len(failed_videos)} failed videos[/yellow]\n")

        # Show failed videos
        table = Table(title="Failed Videos")
        table.add_column("#", style="cyan")
        table.add_column("Title", style="white")
        table.add_column("Error", style="red")

        for i, video in enumerate(failed_videos, 1):
            table.add_row(
                str(i),
                video.title[:50],
                video.error or "Unknown error"
            )

        console.print(table)
        console.print()

        # Confirm retry
        response = console.input("[cyan]Retry these videos? (yes/no):[/cyan] ")

        if response.lower() in ['yes', 'y']:
            processor.retry_failed()
            console.print("\n[bold green]✓ Retry completed![/bold green]")
        else:
            console.print("[dim]Retry cancelled.[/dim]")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted. Progress saved.[/yellow]")
    except Exception as e:
        console.print(f"\n[red]✗ Error: {e}[/red]")


def example_batch_progress_tracking():
    """
    Example: Track progress across multiple playlist jobs.

    Maintain a job queue and track overall progress.
    """
    console.print("[bold cyan]Example 4: Batch Progress Tracking[/bold cyan]\n")

    # Job queue
    jobs = [
        {"name": "Python Tutorial", "url": "https://www.youtube.com/playlist?list=PLAYLIST_1"},
        {"name": "JavaScript Basics", "url": "https://www.youtube.com/playlist?list=PLAYLIST_2"},
        {"name": "React Course", "url": "https://www.youtube.com/playlist?list=PLAYLIST_3"},
    ]

    console.print(f"[bold]Job Queue: {len(jobs)} playlists[/bold]\n")

    # Show job queue
    table = Table(title="Batch Job Queue")
    table.add_column("#", style="cyan")
    table.add_column("Playlist", style="white")
    table.add_column("Status", style="yellow")

    for i, job in enumerate(jobs, 1):
        table.add_row(str(i), job["name"], "⏳ Pending")

    console.print(table)
    console.print()

    # Process with progress tracking
    processor = AppFactory.create_processor()
    completed_jobs = []
    failed_jobs = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console,
    ) as progress:

        job_task = progress.add_task("[cyan]Processing jobs...", total=len(jobs))

        for i, job in enumerate(jobs, 1):
            progress.update(
                job_task,
                description=f"[cyan]Job {i}/{len(jobs)}: {job['name']}"
            )

            try:
                processor.process_playlist(job["url"])
                completed_jobs.append(job["name"])
                processor.reset()

            except KeyboardInterrupt:
                console.print("\n[yellow]Batch interrupted[/yellow]")
                break
            except Exception as e:
                console.print(f"\n[red]Job {i} failed: {e}[/red]")
                failed_jobs.append((job["name"], str(e)))

            progress.advance(job_task)

    # Final summary
    console.print(f"\n[bold cyan]Batch Summary:[/bold cyan]")
    console.print(f"  Total jobs: {len(jobs)}")
    console.print(f"  [green]Completed: {len(completed_jobs)}[/green]")
    console.print(f"  [red]Failed: {len(failed_jobs)}[/red]")

    if failed_jobs:
        console.print("\n[bold red]Failed Jobs:[/bold red]")
        for name, error in failed_jobs:
            console.print(f"  • {name}: {error}")


def print_batch_summary(results: List[Dict]):
    """Print summary of batch processing results."""
    console.print("\n[bold cyan]═══════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]        Batch Processing Summary        [/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════[/bold cyan]\n")

    table = Table()
    table.add_column("Playlist", style="cyan")
    table.add_column("Status", style="white")
    table.add_column("Time", style="yellow")

    for result in results:
        status_style = "green" if "Success" in result["status"] else "red"
        table.add_row(
            f"#{result['playlist']}",
            f"[{status_style}]{result['status']}[/{status_style}]",
            result["time"]
        )

    console.print(table)

    # Calculate success rate
    success_count = sum(1 for r in results if "Success" in r["status"])
    success_rate = (success_count / len(results) * 100) if results else 0

    console.print(f"\n[bold]Success Rate:[/bold] {success_rate:.1f}%")
    console.print(f"[green]Completed:[/green] {success_count}/{len(results)}\n")


def main():
    """Run batch processing examples."""
    console.print("\n[bold blue]═══════════════════════════════════════════════════[/bold blue]")
    console.print("[bold blue]   YouTube Transcript AI - Batch Processing       [/bold blue]")
    console.print("[bold blue]═══════════════════════════════════════════════════[/bold blue]\n")

    console.print("[bold]Choose an example:[/bold]")
    console.print("1. Sequential playlist processing")
    console.print("2. Process with filters (duration, title)")
    console.print("3. Smart retry (failed videos only)")
    console.print("4. Batch progress tracking")
    console.print("0. Exit\n")

    choice = console.input("[cyan]Enter choice (0-4):[/cyan] ")

    console.print()

    if choice == "1":
        example_sequential_playlists()
    elif choice == "2":
        example_batch_with_filters()
    elif choice == "3":
        example_resume_all_failed()
    elif choice == "4":
        example_batch_progress_tracking()
    elif choice == "0":
        console.print("[dim]Goodbye![/dim]")
    else:
        console.print("[red]Invalid choice. Please run again.[/red]")


if __name__ == "__main__":
    main()
