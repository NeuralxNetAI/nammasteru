"""Application configuration enforcing local-only offline execution."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for Nammasteru Stage 1 orchestrator."""

    model_config = SettingsConfigDict(
        env_prefix="NAMMASTERU_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["development", "test", "production"] = "development"
    offline_only: bool = True

    data_dir: Path = Path("./data")
    sqlite_path: Path = Path("./data/nammasteru.db")
    chroma_dir: Path = Path("./data/chroma")
    upload_dir: Path = Path("./data/uploads")
    assets_dir: Path = Path("./data/assets")
    renders_dir: Path = Path("./data/renders")
    models_dir: Path = Path("./data/models")

    llm_provider: Literal["mock", "ollama"] = "mock"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:3b"
    kokoro_voice: str = "af_heart"

    secret_key: str = Field(
        default="local-dev-secret-key-change-in-production-32chars",
        min_length=32,
    )
    teacher_pin: str = Field(default="123456", min_length=4, max_length=12)
    session_ttl_seconds: int = 3600
    max_upload_mb: int = 25

    def ensure_directories(self) -> None:
        """Create local data directories if they do not exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.renders_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
