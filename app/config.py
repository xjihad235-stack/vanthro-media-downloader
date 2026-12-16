"""Application configuration for VANTHRO Media Downloader."""
from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VANTHRO_", env_file=".env", extra="ignore")

    app_name: str = "VANTHRO ALL-IN-ONE MEDIA DOWNLOADER API"
    version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    host: str = "0.0.0.0"
    port: int = 8000

    temp_dir: str = "tmp"
    temp_ttl_seconds: int = 600

    max_download_size_mb: int = 200
    max_processing_seconds: int = 180

    rate_limit: str = "30/minute"

    # SSL verification for yt-dlp HTTPS calls
    ssl_verify: bool = True

    # Send yt-dlp requests a browser-like UA
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 VANTHRO/1.0"
    )

    cors_origins: list[str] = ["*"]

    @property
    def temp_path(self) -> Path:
        p = Path(self.temp_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def max_download_bytes(self) -> int:
        return self.max_download_size_mb * 1024 * 1024


settings = Settings()