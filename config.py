"""Configuration for YouTube Transcript AI."""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # Paths
    OUTPUT_DIR: Path = Path("outputs")
    TEMP_DIR: Path = Path("tmp")
    STATE_FILE: Path = Path("state.json")
    LOG_FILE: Path = Path("transcript.log")

    # Whisper settings
    WHISPER_BACKEND: str = "mlx"  # Options: mlx, openai, groq, local
    WHISPER_MODEL: str = "mlx-community/whisper-large-v3-turbo"
    WHISPER_LANGUAGE: str = "en"  # Auto-detect if empty

    # API Keys (for non-MLX backends)
    OPENAI_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # Download settings
    AUDIO_FORMAT: str = "m4a"
    AUDIO_QUALITY: str = "192"  # kbps

    # Processing settings
    MAX_RETRIES: int = 1
    DELETE_AUDIO_AFTER_TRANSCRIPTION: bool = True

    # Output formats
    SAVE_TEXT: bool = True
    SAVE_VTT: bool = True
    SAVE_SRT: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


def ensure_directories():
    """Create necessary directories if they don't exist."""
    settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
