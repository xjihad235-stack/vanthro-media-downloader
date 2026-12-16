"""GET /api/info — media metadata."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.config import settings
from app.schemas import InfoResponse
from app.services.extractor import ExtractionError, extract_info, summarize_info
from app.services.platform_detector import detect_platform
from app.utils.validators import InvalidURLError, validate_url

router = APIRouter(tags=["Info"])


@router.get(
    "/info",
    response_model=InfoResponse,
    summary="Get media metadata",
    description=(
        "Fetches metadata (title, thumbnail, duration, format counts) for any "
        "public media URL supported by VANTHRO's extractor engine. "
        "No media bytes are downloaded."
    ),
)
async def get_info(url: str = Query(..., description="Public media URL to inspect")):
    try:
        safe_url = validate_url(url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    platform = detect_platform(safe_url) or "Generic"

    try:
        info = await extract_info(safe_url, flat=True)
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}")

    summary = summarize_info(info)

    return InfoResponse(
        success=True,
        platform=platform,
        title=summary["title"],
        thumbnail=summary.get("thumbnail"),
        duration=summary.get("duration"),
        formats=[],
        download_url=None,
        message="Media information retrieved",
        extra={
            "uploader": summary.get("uploader"),
            "upload_date": summary.get("upload_date"),
            "view_count": summary.get("view_count"),
            "like_count": summary.get("like_count"),
            "webpage_url": summary.get("webpage_url"),
            "extractor": summary.get("extractor"),
            "is_live": summary.get("is_live"),
            "format_count": summary.get("format_count"),
            "description": summary.get("description"),
        },
    )