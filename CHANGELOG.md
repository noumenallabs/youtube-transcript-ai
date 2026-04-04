# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Multi-backend transcription support (MLX, Groq, OpenAI, Local Whisper)
- Live progress dashboard with real-time ETA
- Cross-platform support (macOS, Linux, Windows)
- State persistence and auto-resume functionality
- Retry failed videos command
- Real-time download progress tracking
- Estimated transcription progress
- Multiple output formats (TXT, VTT, SRT)
- Auto-cleanup of audio files after transcription
- Configuration via environment variables
- Comprehensive CLI with 7 commands
- URL auto-fixing for shell-escaped characters
- Support for single YouTube video URLs (not just playlists)
- Single videos automatically wrapped as single-item playlists for consistent processing
- Comprehensive test coverage for single video functionality (29 new tests)

### Changed
- VideoDownloader.get_playlist_info() now accepts both playlist and single video URLs
- CLI help text updated to clarify support for "video or playlist"
- Test suite updated to reflect new single video support behavior

### Fixed
- Improved user experience by allowing single video URLs without playlist requirement

### Documentation
- Complete README with platform-specific setup
- Backend comparison guide (BACKENDS.md)
- Detailed usage guide (USAGE.md)
- Project status document
- .env.example with all options

## [1.0.0] - TBD

Initial release.
