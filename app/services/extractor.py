"""Thin async wrapper around yt-dlp for metadata extraction."""
from __future__ import annotations

import asyncio
import logging
from functools import partial
from typing import Any

import yt_dlp

from app.config import settings

logger = logging.getLogger("vanthro.extractor")


class ExtractionError(RuntimeError):
    """Raised when yt-dlp fails to extract metadata."""


def _yt_opts(*, flat: bool = True) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "extract_flat": "in_playlist" if flat else False,
        "http_headers": {"User-Agent": settings.user_agent},
        "nocheckcertificate": not settings.ssl_verify,
        "retries": 2,
        "extractor_retries": 1,
    }
    return opts


def _extract_sync(url: str, *, flat: bool) -> dict[str, Any]:
    opts = _yt_opts(flat=flat)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise ExtractionError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise ExtractionError(f"yt-dlp error: {exc}") from exc

    if not info:
        raise ExtractionError("yt-dlp returned no data for the supplied URL")

    # A playlist/entry wrapper may appear even with noplaylist=True for some sites
    if info.get("_type") in {"playlist", "multi_video"} and info.get("entries"):
        try:
            info = next(e for e in info["entries"] if e)
        except StopIteration as exc:
            raise ExtractionError("No playable entries found in the response") from exc

    return info


async def extract_info(url: str, *, flat: bool = True, timeout: int | None = None) -> dict[str, Any]:
    """Async entry point used by routes. Runs yt-dlp in a worker thread."""
    timeout = timeout or settings.max_processing_seconds
    loop = asyncio.get_running_loop()
    func = partial(_extract_sync, url, flat=flat)
    try:
        return await asyncio.wait_for(loop.run_in_executor(None, func), timeout=timeout)
    except asyncio.TimeoutError as exc:
        raise ExtractionError(f"Extraction timed out after {timeout}s") from exc


def summarize_info(info: dict[str, Any]) -> dict[str, Any]:
    """Return a JSON-safe summary for /api/info."""
    duration = info.get("duration")
    try:
        duration = int(round(float(duration))) if duration is not None else None
    except (TypeError, ValueError):
        duration = None

    return {
        "id": info.get("id"),
        "title": info.get("title") or info.get("fulltitle") or "Unknown title",
        "uploader": info.get("uploader") or info.get("channel") or info.get("uploader_id"),
        "thumbnail": info.get("thumbnail"),
        "duration": duration,
        "upload_date": info.get("upload_date"),
        "view_count": info.get("view_count"),
        "like_count": info.get("like_count"),
        "description": (info.get("description") or "")[:2000],
        "webpage_url": info.get("webpage_url") or info.get("original_url"),
        "extractor": info.get("extractor_key") or info.get("extractor"),
        "is_live": bool(info.get("is_live")),
        "format_count": len(info.get("formats") or []),
    }


def summarize_formats(info: dict[str, Any]) -> dict[str, Any]:
    """Collapse yt-dlp's format table into a friendly list for /api/formats."""
    raw = info.get("formats") or []
    video: list[dict[str, Any]] = []
    audio: list[dict[str, Any]] = []

    for f in raw:
        fid = f.get("format_id") or ""
        vcodec = f.get("vcodec") or "none"
        acodec = f.get("acodec") or "none"
        height = f.get("height")
        ext = f.get("ext") or "?"
        size = f.get("filesize") or f.get("filesize_approx")
        tl = f.get("tbr") or f.get("vbr") or f.get("abr")
        has_video = vcodec != "none" or (height and height > 0)
        has_audio = acodec != "none"

        entry = {
            "format_id": fid,
            "ext": ext,
            "resolution": f"{height}p" if height else (f.get("resolution") or "audio-only"),
            "height": height,
            "fps": f.get("fps"),
            "vcodec": vcodec,
            "acodec": acodec,
            "bitrate_kbps": round(tl) if isinstance(tl, (int, float)) else None,
            "filesize_bytes": int(size) if isinstance(size, (int, float)) else None,
            "note": f.get("format_note"),
            "protocol": f.get("protocol"),
        }

        if has_video and has_audio:
            video.append(entry)
        elif has_video:
            video.append(entry)
        elif has_audio:
            audio.append(entry)

    # Sort video by height desc
    video.sort(key=lambda e: (e["height"] or 0), reverse=True)
    audio.sort(key=lambda e: (e["bitrate_kbps"] or 0), reverse=True)

    return {
        "video_formats": video,
        "audio_formats": audio,
        "video_count": len(video),
        "audio_count": len(audio),
    }