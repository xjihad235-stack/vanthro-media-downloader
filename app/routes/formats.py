"""GET /api/formats and GET /api/file."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse

from app.config import settings
from app.schemas import FormatsResponse
from app.services.downloader import DownloadError, ytdlp_download
from app.services.extractor import ExtractionError, extract_info, summarize_formats
from app.services.platform_detector import detect_platform
from app.utils.validators import InvalidURLError, validate_url

router = APIRouter(tags=["Formats & File"])


@router.get(
    "/formats",
    response_model=FormatsResponse,
    summary="List available formats",
    description=(
        "Returns every video and audio format detected by the extractor, "
        "sorted by resolution and bitrate. Useful for choosing a `quality` "
        "value for /api/download or /api/file."
    ),
)
async def formats_endpoint(url: str = Query(..., description="Public media URL")):
    try:
        safe_url = validate_url(url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    platform = detect_platform(safe_url) or "Generic"

    try:
        info = await extract_info(safe_url, flat=False)
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}")

    fmt = summarize_formats(info)

    return FormatsResponse(
        success=True,
        platform=platform,
        title=info.get("title") or "Unknown title",
        video_formats=fmt["video_formats"],
        audio_formats=fmt["audio_formats"],
        video_count=fmt["video_count"],
        audio_count=fmt["audio_count"],
        message="Formats retrieved",
    )


@router.get(
    "/file",
    summary="Download file through VANTHRO (proxied)",
    description=(
        "Streams the media file through the server, cleaning up temp files "
        "automatically. Use `quality=audio` for MP3 audio. "
        "Because yt-dlp must assemble some media (e.g. separate video+audio "
        "streams), this endpoint may buffer the file before serving it."
    ),
    responses={
        200: {"description": "Media file stream"},
        422: {"description": "Invalid URL"},
        502: {"description": "Extraction or download failure"},
    },
)
async def file_endpoint(
    url: str = Query(..., description="Public media URL"),
    quality: str = Query("best", description="Video quality (e.g. 720, 1080, best) or `audio`"),
):
    try:
        safe_url = validate_url(url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    audio_only = quality.lower() == "audio"

    try:
        path = await ytdlp_download(safe_url, quality, audio_only=audio_only)
    except DownloadError as exc:
        raise HTTPException(status_code=502, detail=f"Download failed: {exc}")
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}")

    media_type = "audio/mpeg" if audio_only else "video/mp4"
    return FileResponse(
        path=str(path),
        media_type=media_type,
        filename=path.name,
        background=None,  # use periodic cleanup
    )