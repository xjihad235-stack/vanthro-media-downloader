"""Pydantic response schemas for VANTHRO API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class InfoResponse(BaseModel):
    success: bool
    platform: str
    title: str
    thumbnail: str | None = None
    duration: int | None = None
    formats: list[dict[str, Any]] = Field(default_factory=list)
    download_url: str | None = None
    message: str
    extra: dict[str, Any] | None = None


class DownloadResponse(BaseModel):
    success: bool
    platform: str
    title: str
    thumbnail: str | None = None
    duration: int | None = None
    formats: list[dict[str, Any]] = Field(default_factory=list)
    download_url: str | None = None
    message: str


class FormatsResponse(BaseModel):
    success: bool
    platform: str
    title: str
    video_formats: list[dict[str, Any]] = Field(default_factory=list)
    audio_formats: list[dict[str, Any]] = Field(default_factory=list)
    video_count: int = 0
    audio_count: int = 0
    message: str