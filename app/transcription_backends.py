"""Transcription backend implementations for different providers."""

import logging
import threading
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class TranscriptionBackend(ABC):
    """Abstract base class for transcription backends."""

    @abstractmethod
    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        """
        Transcribe audio file.

        Args:
            audio_path: Path to audio file
            language: Language code (e.g., 'en')
            progress_callback: Optional callback for progress updates

        Returns:
            Dictionary with 'text' and 'segments' keys
        """
        pass

    def _run_with_progress_estimator(
        self,
        transcribe_fn: Callable,
        progress_callback: Optional[Callable] = None,
        estimated_duration: float = 30.0,
    ) -> dict:
        """
        Run transcription with estimated progress updates.

        Args:
            transcribe_fn: Function that performs the actual transcription
            progress_callback: Optional callback for progress updates
            estimated_duration: Estimated duration in seconds for transcription

        Returns:
            Dictionary with transcription results
        """
        result = None
        stop_progress = threading.Event()
        progress_thread = None

        # Start progress estimator
        if progress_callback:

            def update_progress():
                start_time = time.time()
                while not stop_progress.is_set():
                    elapsed = time.time() - start_time
                    progress = min(95, (elapsed / estimated_duration) * 95)
                    progress_callback(progress)
                    time.sleep(0.5)

            progress_thread = threading.Thread(target=update_progress, daemon=True)
            progress_thread.start()

        try:
            result = transcribe_fn()
        finally:
            if progress_callback:
                stop_progress.set()
                if progress_thread:
                    progress_thread.join(timeout=1.0)
                progress_callback(95)

        return result


class MLXWhisperBackend(TranscriptionBackend):
    """MLX Whisper backend for Apple Silicon."""

    def __init__(self, model_name: str):
        """Initialize MLX Whisper backend."""
        try:
            import mlx_whisper
            self.mlx_whisper = mlx_whisper
            self.model_name = model_name
            logger.info(f"Initialized MLX Whisper with model: {model_name}")
        except ImportError:
            raise ImportError(
                "mlx-whisper not installed. Install with: pip install mlx-whisper"
            )

    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        """Transcribe using MLX Whisper."""
        return self._run_with_progress_estimator(
            transcribe_fn=lambda: self.mlx_whisper.transcribe(
                str(audio_path),
                path_or_hf_repo=self.model_name,
                language=language,
                word_timestamps=True,
            ),
            progress_callback=progress_callback,
            estimated_duration=30.0,
        )


class OpenAIWhisperBackend(TranscriptionBackend):
    """OpenAI Whisper API backend."""

    def __init__(self, api_key: str, model: str = "whisper-1"):
        """Initialize OpenAI Whisper backend."""
        try:
            import openai
            self.client = openai.OpenAI(api_key=api_key)
            self.model = model
            logger.info(f"Initialized OpenAI Whisper with model: {model}")
        except ImportError:
            raise ImportError("openai not installed. Install with: pip install openai")

    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        """Transcribe using OpenAI API."""
        if progress_callback:
            progress_callback(10)

        with open(audio_path, "rb") as audio_file:
            if progress_callback:
                progress_callback(30)

            response = self.client.audio.transcriptions.create(
                model=self.model,
                file=audio_file,
                response_format="verbose_json",
                timestamp_granularities=["word", "segment"],
                language=language,
            )

            if progress_callback:
                progress_callback(90)

        # Convert to compatible format
        result = {
            "text": response.text,
            "language": response.language,
            "segments": [
                {
                    "start": seg.get("start", 0),
                    "end": seg.get("end", 0),
                    "text": seg.get("text", ""),
                }
                for seg in response.segments
            ]
            if hasattr(response, "segments")
            else [],
        }

        return result


class GroqWhisperBackend(TranscriptionBackend):
    """Groq Whisper API backend (fast and free tier)."""

    def __init__(self, api_key: str, model: str = "whisper-large-v3-turbo"):
        """Initialize Groq Whisper backend."""
        try:
            import groq
            self.client = groq.Groq(api_key=api_key)
            self.model = model
            logger.info(f"Initialized Groq Whisper with model: {model}")
        except ImportError:
            raise ImportError("groq not installed. Install with: pip install groq")

    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        """Transcribe using Groq API."""
        if progress_callback:
            progress_callback(10)

        with open(audio_path, "rb") as audio_file:
            if progress_callback:
                progress_callback(30)

            response = self.client.audio.transcriptions.create(
                model=self.model,
                file=audio_file,
                response_format="verbose_json",
                language=language,
            )

            if progress_callback:
                progress_callback(90)

        # Convert to compatible format
        result = {
            "text": response.text,
            "language": getattr(response, "language", language or "en"),
            "segments": [
                {
                    "start": seg.get("start", 0),
                    "end": seg.get("end", 0),
                    "text": seg.get("text", ""),
                }
                for seg in getattr(response, "segments", [])
            ],
        }

        return result


class LocalWhisperBackend(TranscriptionBackend):
    """Local Whisper backend for CPU/CUDA (Linux/Windows)."""

    def __init__(self, model_name: str = "large-v3-turbo"):
        """Initialize local Whisper backend."""
        try:
            import whisper
            self.model = whisper.load_model(model_name)
            self.model_name = model_name
            logger.info(f"Initialized local Whisper with model: {model_name}")
        except ImportError:
            raise ImportError(
                "openai-whisper not installed. Install with: pip install openai-whisper"
            )

    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        """Transcribe using local Whisper."""
        return self._run_with_progress_estimator(
            transcribe_fn=lambda: self.model.transcribe(
                str(audio_path),
                language=language,
                word_timestamps=True,
            ),
            progress_callback=progress_callback,
            estimated_duration=60.0,
        )


def get_transcription_backend(backend_type: str, **kwargs) -> TranscriptionBackend:
    """
    Factory function to get transcription backend.

    Args:
        backend_type: Type of backend ('mlx', 'openai', 'groq', 'local')
        **kwargs: Backend-specific arguments (api_key, model, etc.)

    Returns:
        TranscriptionBackend instance

    Raises:
        ValueError: If backend type is unknown
    """
    backends = {
        "mlx": MLXWhisperBackend,
        "openai": OpenAIWhisperBackend,
        "groq": GroqWhisperBackend,
        "local": LocalWhisperBackend,
    }

    if backend_type not in backends:
        raise ValueError(
            f"Unknown backend: {backend_type}. "
            f"Available: {', '.join(backends.keys())}"
        )

    backend_class = backends[backend_type]

    # Extract relevant kwargs for each backend
    if backend_type == "mlx":
        return backend_class(model_name=kwargs.get("model_name"))
    elif backend_type in ["openai", "groq"]:
        return backend_class(
            api_key=kwargs.get("api_key"), model=kwargs.get("model", None)
        )
    elif backend_type == "local":
        return backend_class(model_name=kwargs.get("model_name", "large-v3-turbo"))

    raise ValueError(f"Cannot instantiate backend: {backend_type}")
