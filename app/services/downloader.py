"""Streaming download via HTTPX, or yt-dlp for composite sites."""
from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Any

import httpx
import yt_dlp

from app.config import settings

logger = logging.getLogger("vanthro.downloader")


class DownloadError(RuntimeError):
    """Raised when a download fails or exceeds limits."""


def _choose_format(info: dict[str, Any], quality: str) -> str:
    """Build a yt-dlp format selector string for a requested quality."""
    q = (quality or "best").lower()

    if q == "best":
        return "best[ext=mp4]/best"
    if q == "audio":
        return "bestaudio/best"

    # Normalise input: "720" or "720p" or "1080"
    digits = "".join(ch for ch in q if ch.isdigit())
    if digits:
        h = int(digits)
        # Prefer mp4 at that height, fall back to any at that height, then closest below
        return (
            f"best[height<={h}][ext=mp4]/"
            f"best[height<={h}]/"
            f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={h}]+bestaudio/best"
        )
    return "best[ext=mp4]/best"


def _pick_direct_url(info: dict[str, Any], quality: str) -> str | None:
    """Try to find a direct URL matching the requested quality for streaming."""
    q = (quality or "best").lower()
    digits = "".join(ch for ch in q if ch.isdigit())
    target = int(digits) if digits else None

    formats = info.get("formats") or []
    candidate = None

    if target:
        matches = [
            f for f in formats
            if (f.get("height") or 0) and (f.get("height") or 0) <= target
            and f.get("url") and (f.get("acodec") != "none" or f.get("vcodec") != "none")
        ]
        matches.sort(key=lambda f: (f.get("height") or 0), reverse=True)
        if matches:
            candidate = matches[0]
    else:
        # best
        matches = [f for f in formats if f.get("url")]
        matches.sort(key=lambda f: (f.get("height") or 0, f.get("tbr") or 0), reverse=True)
        if matches:
            candidate = matches[0]

    if candidate and candidate.get("url"):
        return candidate["url"]

    # Fallback to top-level URL if available (single-format sources)
    return info.get("url")


async def stream_to_tempfile(url: str, *, suffix: str = ".bin") -> tuple[Path, int]:
    """Download a direct URL to a temp file, enforcing max size."""
    filename = f"vanthro_{uuid.uuid4().hex}{suffix}"
    dest = settings.temp_path / filename
    total = 0
    timeout = httpx.Timeout(60.0, connect=20.0)

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        async with client.stream("GET", url, headers={"User-Agent": settings.user_agent}) as resp:
            if resp.status_code >= 400:
                raise DownloadError(f"Upstream returned HTTP {resp.status_code}")
            with dest.open("wb") as fh:
                async for chunk in resp.aiter_bytes(chunk_size=65536):
                    fh.write(chunk)
                    total += len(chunk)
                    if total > settings.max_download_bytes:
                        fh.close()
                        dest.unlink(missing_ok=True)
                        raise DownloadError(
                            f"Download exceeded {settings.max_download_size_mb} MB limit"
                        )
    return dest, total


def _ytdlp_download_sync(
    url: str, quality: str, out_dir: Path, audio_only: bool
) -> Path:
    """Run yt-dlp to download the media into ``out_dir``."""
    q = (quality or "best").lower()
    fmt = _choose_format({"formats": []}, q) if not audio_only else "bestaudio/best"

    if audio_only:
        fmt = "bestaudio/best"
        postprocessors = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
    else:
        postprocessors = []

    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "outtmpl": str(out_dir / "%(id)s.%(ext)s"),
        "format": fmt,
        "socket_timeout": 30,
        "retries": 3,
        "http_headers": {"User-Agent": settings.user_agent},
        "nocheckcertificate": not settings.ssl_verify,
        "postprocessors": postprocessors,
        "max_filesize": settings.max_download_bytes,
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
    except yt_dlp.utils.DownloadError as exc:
        raise DownloadError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise DownloadError(f"yt-dlp download failed: {exc}") from exc

    path = Path(filename)
    # Postprocessor may have changed the extension (e.g. .mp3)
    if not path.exists():
        candidates = list(out_dir.glob(f"{info.get('id', '*')}.*"))
        if candidates:
            path = candidates[0]
        else:
            raise DownloadError("Downloaded file not found on disk")

    size = path.stat().st_size
    if size > settings.max_download_bytes:
        path.unlink(missing_ok=True)
        raise DownloadError(
            f"Downloaded file exceeds {settings.max_download_size_mb} MB limit"
        )
    return path


async def ytdlp_download(
    url: str, quality: str = "best", *, audio_only: bool = False
) -> Path:
    """Async wrapper around yt-dlp download that returns a stored temp file."""
    job_dir = settings.temp_path / f"job_{uuid.uuid4().hex}"
    job_dir.mkdir(parents=True, exist_ok=True)

    loop = asyncio.get_running_loop()
    try:
        path = await asyncio.wait_for(
            loop.run_in_executor(
                None, _ytdlp_download_sync, url, quality, job_dir, audio_only
            ),
            timeout=settings.max_processing_seconds,
        )
    except asyncio.TimeoutError as exc:
        raise DownloadError(
            f"Download timed out after {settings.max_processing_seconds}s"
        ) from exc
    return path


async def resolve_download_url(url: str, quality: str = "best") -> dict[str, Any]:
    """Compute a direct URL (no bytes fetched) for /api/download."""
    from app.services.extractor import extract_info  # local to avoid cycle

    info = await extract_info(url, flat=False)
    direct = _pick_direct_url(info, quality)
    filename = None
    if direct:
        # Try to derive a friendly filename from the URL path
        from urllib.parse import urlparse, unquote

        p = urlparse(direct)
        base = Path(unquote(p.path)).name
        filename = base or None

    return {
        "direct_url": direct,
        "filename": filename,
        "info": info,
    }
