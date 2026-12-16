"""GET /api/platforms — enumerate supported platforms by category."""
from __future__ import annotations

from fastapi import APIRouter

from app.services.platform_detector import all_platforms

router = APIRouter(tags=["Platforms"])


@router.get(
    "/platforms",
    summary="List supported platforms",
    description=(
        "Returns VANTHRO's curated supported-platform catalogue grouped by "
        "category. Since extraction is delegated to yt-dlp, many additional "
        "sites are also handled automatically."
    ),
)
async def platforms_endpoint():
    data = all_platforms()
    return {
        "success": True,
        "message": "Platform catalogue retrieved",
        **data,
    }
