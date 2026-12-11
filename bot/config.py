from pathlib import Path
from typing import Annotated, List, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    bot_token: str
    api_id: Optional[int] = None
    api_hash: Optional[str] = None
    admin_ids: Annotated[List[int], NoDecode] = []
    required_channels: Annotated[List[str], NoDecode] = []
    database_path: Path = Path("data/tinglabot.db")
    throttle_rate: float = 1.5
    max_file_size_mb: int = 50
    download_dir: Path = Path("downloads")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("api_id", mode="before")
    @classmethod
    def parse_optional_int(cls, value: object) -> Optional[int]:
        if value is None or str(value).strip() == "":
            return None
        return int(str(value).strip())

    @field_validator("api_hash", mode="before")
    @classmethod
    def parse_optional_str(cls, value: object) -> Optional[str]:
        if value is None or str(value).strip() == "":
            return None
        return str(value).strip()

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, value: object) -> List[int]:
        if isinstance(value, list):
            return [int(v) for v in value]
        if isinstance(value, str):
            return [int(item.strip()) for item in value.split(",") if item.strip()]
        if isinstance(value, int):
            return [value]
        return []

    @field_validator("required_channels", mode="before")
    @classmethod
    def parse_required_channels(cls, value: object) -> List[str]:
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return []

    @property
    def has_mtproto(self) -> bool:
        return bool(self.api_id and self.api_hash)

    @property
    def effective_max_file_size_mb(self) -> int:
        return max(self.max_file_size_mb, 2000) if self.has_mtproto else min(self.max_file_size_mb, 50)


def load_settings() -> Settings:
    """Load and prepare application settings and directories."""
    settings = Settings()
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    settings.download_dir.mkdir(parents=True, exist_ok=True)
    return settings
