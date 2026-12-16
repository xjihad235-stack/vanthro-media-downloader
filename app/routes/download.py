"""GET /api/download and GET /api/audio."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from app.schemas import DownloadResponse
from app.services.downloader import DownloadError, resolve_download_url, ytdlp_download
from app.services.extractor import ExtractionError, extract_info, summarize_info
from app.services.platform_detector import detect_platform
from app.utils.validators import InvalidURLError, validate_url

logger = logging.getLogger("vanthro.routes.download")

router = APIRouter(tags=["Download"])


@router.get(
    "/download",
    response_model=DownloadResponse,
    summary="Resolve download URL at requested quality",
    description=(
        "Resolves a direct download URL for the requested quality "
        "(360p, 480p, 720p, 1080p, best). This does NOT proxy the file — it "
        "returns the direct CDN URL when available. Use /api/file to stream "
        "the file through VANTHRO."
    ),
)
async def download_endpoint(
    url: str = Query(..., description="Public media URL"),
    quality: str = Query("720", description="Target quality (e.g. 360, 480, 720, 1080, best)"),
):
    try:
        safe_url = validate_url(url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    platform = detect_platform(safe_url) or "Generic"

    try:
        payload = await resolve_download_url(safe_url, quality)
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}")

    info = payload["info"]
    summary = summarize_info(info)
    direct = payload["direct_url"]

    message = (
        "Direct download URL resolved"
        if direct
        else "No direct URL could be resolved for this quality; try /api/file"
    )

    return DownloadResponse(
        success=bool(direct),
        platform=platform,
        title=summary["title"],
        thumbnail=summary.get("thumbnail"),
        duration=summary.get("duration"),
        formats=[],
        download_url=direct,
        message=message,
    )


@router.get(
    "/audio",
    response_model=DownloadResponse,
    summary="Extract audio (MP3) as a direct URL",
    description=(
        "Prepares an MP3 audio rendition of the media. Because audio "
        "extraction requires FFmpeg post-processing, this returns metadata "
        "and a flag indicating the prepared file. Use /api/file?quality=audio to download."
    ),
)
async def audio_endpoint(url: str = Query(..., description="Public media URL")):
    try:
        safe_url = validate_url(url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    platform = detect_platform(safe_url) or "Generic"

    try:
        info = await extract_info(safe_url, flat=False)
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}")

    summary = summarize_info(info)

    # Best audio-only URL if available
    audio_formats = [f for f in (info.get("formats") or []) if (f.get("acodec") or "none") != "none"]
    audio_formats.sort(key=lambda f: (f.get("abr") or f.get("tbr") or 0), reverse=True)
    audio_url = audio_formats[0].get("url") if audio_formats else None

    return DownloadResponse(
        success=True,
        platform=platform,
        title=summary["title"],
        thumbnail=summary.get("thumbnail"),
        duration=summary.get("duration"),
        formats=[],
        download_url=audio_url,
        message=(
            "Audio stream URL resolved; use /api/file?quality=audio for MP3 conversion"
            if audio_url
            else "No direct audio stream URL found; use /api/file?quality=audio for MP3 conversion"
        ),
    )