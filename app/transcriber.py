"""Audio transcription using multiple Whisper backends."""

import json
import logging
from pathlib import Path
from typing import Optional, Callable

from config import settings
from app.models import VideoInfo
from app.transcription_backends import get_transcription_backend, TranscriptionBackend

logger = logging.getLogger(__name__)


class Transcriber:
    """Transcribe audio using configurable Whisper backend."""

    def __init__(self, backend_type: Optional[str] = None, model_name: Optional[str] = None):
        """
        Initialize the transcriber.

        Args:
            backend_type: Backend type (mlx, openai, groq, local)
            model_name: Whisper model name (defaults to config setting)
        """
        self.backend_type = backend_type or settings.WHISPER_BACKEND
        self.model_name = model_name or settings.WHISPER_MODEL
        self._backend = None  # Lazy initialization
        self._backend_kwargs = self._prepare_backend_kwargs()

    def _prepare_backend_kwargs(self) -> dict:
        """
        Prepare backend initialization kwargs.

        Returns:
            Dictionary of backend-specific arguments
        """
        backend_kwargs = {"model_name": self.model_name}

        if self.backend_type == "openai":
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY not set in config")
            backend_kwargs["api_key"] = settings.OPENAI_API_KEY
            backend_kwargs["model"] = "whisper-1"
        elif self.backend_type == "groq":
            if not settings.GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY not set in config")
            backend_kwargs["api_key"] = settings.GROQ_API_KEY
            backend_kwargs["model"] = "whisper-large-v3-turbo"

        return backend_kwargs

    @property
    def backend(self) -> TranscriptionBackend:
        """
        Get transcription backend, initializing lazily on first access.

        Returns:
            TranscriptionBackend instance
        """
        if self._backend is None:
            self._backend = get_transcription_backend(
                self.backend_type, **self._backend_kwargs
            )
            logger.info(f"Initialized transcriber with backend: {self.backend_type}")
        return self._backend

    def transcribe(self, audio_path: Path, video: VideoInfo, progress_callback: Optional[Callable] = None) -> Path:
        """
        Transcribe audio file and save outputs.

        Args:
            audio_path: Path to audio file
            video: VideoInfo object
            progress_callback: Optional callback function(percent)

        Returns:
            Path to the transcript directory

        Raises:
            Exception: If transcription fails
        """
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Create output directory
        output_dir = settings.OUTPUT_DIR / video.title
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            logger.info(f"Transcribing: {video.title}")
            logger.info(f"Audio file: {audio_path}")
            logger.info(f"Using backend: {self.backend_type}")

            # Transcribe using configured backend
            result = self.backend.transcribe(
                audio_path,
                language=settings.WHISPER_LANGUAGE if settings.WHISPER_LANGUAGE else None,
                progress_callback=progress_callback,
            )

            # Save outputs
            if settings.SAVE_TEXT:
                self._save_text(result, output_dir)

            if settings.SAVE_VTT:
                self._save_vtt(result, output_dir)

            if settings.SAVE_SRT:
                self._save_srt(result, output_dir)

            # Save metadata
            self._save_metadata(result, video, output_dir)

            if progress_callback:
                progress_callback(100)  # Complete

            logger.info(f"Transcription saved to: {output_dir}")
            return output_dir

        except Exception as e:
            logger.error(f"Transcription failed for {video.title}: {e}")
            raise

    def _save_text(self, result: dict, output_dir: Path) -> None:
        """Save plain text transcript."""
        text_file = output_dir / "transcript.txt"
        with open(text_file, "w", encoding="utf-8") as f:
            f.write(result["text"].strip())
        logger.info(f"Saved text transcript: {text_file}")

    def _save_vtt(self, result: dict, output_dir: Path) -> None:
        """Save VTT (WebVTT) format with timestamps."""
        vtt_file = output_dir / "transcript.vtt"

        with open(vtt_file, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")

            for i, segment in enumerate(result["segments"], 1):
                start = self._format_timestamp(segment["start"], "vtt")
                end = self._format_timestamp(segment["end"], "vtt")
                text = segment["text"].strip()

                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")

        logger.info(f"Saved VTT transcript: {vtt_file}")

    def _save_srt(self, result: dict, output_dir: Path) -> None:
        """Save SRT (SubRip) format with timestamps."""
        srt_file = output_dir / "transcript.srt"

        with open(srt_file, "w", encoding="utf-8") as f:
            for i, segment in enumerate(result["segments"], 1):
                start = self._format_timestamp(segment["start"], "srt")
                end = self._format_timestamp(segment["end"], "srt")
                text = segment["text"].strip()

                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")

        logger.info(f"Saved SRT transcript: {srt_file}")

    def _save_metadata(self, result: dict, video: VideoInfo, output_dir: Path) -> None:
        """Save transcription metadata as JSON."""
        metadata = {
            "video_id": video.id,
            "video_title": video.title,
            "video_url": video.url,
            "duration": video.duration,
            "language": result.get("language", "unknown"),
            "segments_count": len(result.get("segments", [])),
        }

        metadata_file = output_dir / "metadata.json"
        with open(metadata_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"Saved metadata: {metadata_file}")

    @staticmethod
    def _format_timestamp(seconds: float, format_type: str = "vtt") -> str:
        """
        Format timestamp for subtitle formats (vtt or srt).

        Args:
            seconds: Time in seconds
            format_type: Format type ("vtt" or "srt")

        Returns:
            Formatted timestamp (HH:MM:SS.mmm for vtt, HH:MM:SS,mmm for srt)

        Raises:
            ValueError: If format_type is not supported
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60

        if format_type == "vtt":
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
        elif format_type == "srt":
            milliseconds = int((secs % 1) * 1000)
            secs = int(secs)
            return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
        else:
            raise ValueError(f"Unknown format type: {format_type}")
