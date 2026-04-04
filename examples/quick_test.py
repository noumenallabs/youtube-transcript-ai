#!/usr/bin/env python
"""
Quick Test Script for YouTube Transcript AI.

This script helps you quickly test that everything is set up correctly.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def check_python_version():
    """Check Python version."""
    import sys
    version = sys.version_info

    if version >= (3, 10):
        return True, f"✓ Python {version.major}.{version.minor}.{version.micro}"
    else:
        return False, f"✗ Python {version.major}.{version.minor} (need 3.10+)"


def check_ffmpeg():
    """Check if ffmpeg is installed."""
    import subprocess
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version = result.stdout.split('\n')[0]
            return True, f"✓ {version[:50]}"
        return False, "✗ ffmpeg not working"
    except FileNotFoundError:
        return False, "✗ ffmpeg not installed"
    except Exception as e:
        return False, f"✗ ffmpeg error: {e}"


def check_dependencies():
    """Check if required packages are installed."""
    results = []

    packages = [
        "yt_dlp",
        "click",
        "rich",
        "pydantic",
        "pydantic_settings",
    ]

    for package in packages:
        try:
            __import__(package)
            results.append((True, f"✓ {package}"))
        except ImportError:
            results.append((False, f"✗ {package}"))

    return results


def check_backend_mlx():
    """Check if MLX backend is available."""
    try:
        import mlx_whisper
        return True, "✓ mlx-whisper (Apple Silicon backend)"
    except ImportError:
        return False, "✗ mlx-whisper not installed (optional)"


def check_backend_groq():
    """Check if Groq backend is available."""
    try:
        import groq
        api_key = os.getenv("GROQ_API_KEY")
        if api_key:
            return True, "✓ groq + API key set"
        else:
            return False, "⚠ groq installed but API key not set"
    except ImportError:
        return False, "✗ groq not installed (optional)"


def check_backend_openai():
    """Check if OpenAI backend is available."""
    try:
        import openai
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            return True, "✓ openai + API key set"
        else:
            return False, "⚠ openai installed but API key not set"
    except ImportError:
        return False, "✗ openai not installed (optional)"


def check_backend_local():
    """Check if local Whisper backend is available."""
    try:
        import whisper
        return True, "✓ whisper (local backend)"
    except ImportError:
        return False, "✗ whisper not installed (optional)"


def check_env_file():
    """Check if .env file exists."""
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        return True, f"✓ .env file exists"
    else:
        return False, "⚠ .env file not found (copy from .env.example)"


def check_directories():
    """Check if required directories exist."""
    base_path = Path(__file__).parent.parent
    dirs = [
        base_path / "outputs",
        base_path / "tmp",
    ]

    results = []
    for dir_path in dirs:
        if dir_path.exists():
            results.append((True, f"✓ {dir_path.name}/"))
        else:
            results.append((False, f"✗ {dir_path.name}/ (will be created)"))

    return results


def test_import_app():
    """Test importing app modules."""
    try:
        from app.downloader import VideoDownloader
        from app.transcriber import Transcriber
        from app.processor import VideoProcessor
        from app.models import VideoInfo, VideoStatus
        from config import settings

        return True, "✓ All app modules import successfully"
    except Exception as e:
        return False, f"✗ Import error: {e}"


def run_system_check():
    """Run all system checks."""
    console.print("\n")
    console.print(Panel.fit(
        "[bold cyan]YouTube Transcript AI - System Check[/bold cyan]",
        border_style="blue"
    ))
    console.print()

    # Create results table
    table = Table(title="System Requirements", show_header=True, header_style="bold cyan")
    table.add_column("Check", style="white", width=40)
    table.add_column("Status", style="white", width=50)

    all_passed = True

    # Python version
    passed, msg = check_python_version()
    table.add_row("Python Version", f"[green]{msg}[/green]" if passed else f"[red]{msg}[/red]")
    if not passed:
        all_passed = False

    # ffmpeg
    passed, msg = check_ffmpeg()
    table.add_row("ffmpeg", f"[green]{msg}[/green]" if passed else f"[red]{msg}[/red]")
    if not passed:
        all_passed = False

    # Dependencies
    console.print(table)
    console.print()

    # Dependencies table
    table2 = Table(title="Python Dependencies", show_header=True, header_style="bold cyan")
    table2.add_column("Package", style="white", width=40)
    table2.add_column("Status", style="white", width=50)

    dep_results = check_dependencies()
    for passed, msg in dep_results:
        table2.add_row("", f"[green]{msg}[/green]" if passed else f"[red]{msg}[/red]")
        if not passed:
            all_passed = False

    console.print(table2)
    console.print()

    # Backends table
    table3 = Table(title="Optional Backends", show_header=True, header_style="bold cyan")
    table3.add_column("Backend", style="white", width=40)
    table3.add_column("Status", style="white", width=50)

    backends = [
        ("MLX (Apple Silicon)", check_backend_mlx()),
        ("Groq API", check_backend_groq()),
        ("OpenAI API", check_backend_openai()),
        ("Local Whisper", check_backend_local()),
    ]

    backends_available = 0
    for name, (passed, msg) in backends:
        color = "green" if passed else "yellow" if "⚠" in msg else "dim"
        table3.add_row(name, f"[{color}]{msg}[/{color}]")
        if passed:
            backends_available += 1

    console.print(table3)
    console.print()

    # Configuration table
    table4 = Table(title="Configuration", show_header=True, header_style="bold cyan")
    table4.add_column("Item", style="white", width=40)
    table4.add_column("Status", style="white", width=50)

    # .env file
    passed, msg = check_env_file()
    table4.add_row(".env file", f"[green]{msg}[/green]" if passed else f"[yellow]{msg}[/yellow]")

    # Directories
    for passed, msg in check_directories():
        table4.add_row("", f"[green]{msg}[/green]" if passed else f"[yellow]{msg}[/yellow]")

    # App imports
    passed, msg = test_import_app()
    table4.add_row("App modules", f"[green]{msg}[/green]" if passed else f"[red]{msg}[/red]")
    if not passed:
        all_passed = False

    console.print(table4)
    console.print()

    # Summary
    if backends_available == 0:
        console.print("[bold red]⚠ WARNING: No transcription backends available![/bold red]")
        console.print("[yellow]Install at least one backend to use the tool.[/yellow]")
        console.print()
        console.print("Options:")
        console.print("  • [cyan]pip install mlx-whisper[/cyan] (Apple Silicon)")
        console.print("  • [cyan]pip install groq[/cyan] (All platforms, get key from https://console.groq.com)")
        console.print("  • [cyan]pip install openai[/cyan] (All platforms, paid)")
        console.print("  • [cyan]pip install openai-whisper[/cyan] (All platforms, slower)")
        console.print()
        return False

    if all_passed:
        console.print("[bold green]✅ All checks passed![/bold green]")
        console.print(f"[bold green]✅ {backends_available} backend(s) available[/bold green]")
        console.print()
        console.print("Ready to transcribe! Try:")
        console.print('  [cyan]python main.py transcribe "https://youtube.com/watch?v=..."[/cyan]')
        console.print("  [cyan]python examples/basic_usage.py[/cyan]")
        console.print()
        return True
    else:
        console.print("[bold yellow]⚠ Some checks failed[/bold yellow]")
        console.print("[yellow]Please install missing dependencies.[/yellow]")
        console.print()
        console.print("Install all dependencies:")
        console.print("  [cyan]pip install -r requirements.txt[/cyan]")
        console.print()
        return False


def main():
    """Run system check."""
    try:
        success = run_system_check()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Check interrupted[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Error during check:[/bold red] {e}")
        import traceback
        console.print(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
