"""VANTHRO ALL-IN-ONE MEDIA DOWNLOADER API — application entry point."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app import __author__, __version__
from app.config import settings
from app.routes import download, formats, info, platforms
from app.utils.cleanup import background_cleanup_loop

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("vanthro")

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])


async def _cleanup_task():
    await background_cleanup_loop(settings.temp_path, settings.temp_ttl_seconds)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("VANTHRO API starting up — env=%s", settings.environment)
    cleanup = asyncio.create_task(_cleanup_task())
    try:
        yield
    finally:
        cleanup.cancel()
        try:
            await cleanup
        except asyncio.CancelledError:
            pass
        logger.info("VANTHRO API shutting down")


app = FastAPI(
    title=settings.app_name,
    description=(
        "**VANTHRO ALL-IN-ONE MEDIA DOWNLOADER API** provides unified access to "
        "publicly available media across 50+ platforms including social media, "
        "video platforms, audio services, and messaging apps. "
        "Only use on media you are authorized to download."
    ),
    version=settings.version,
    author=__author__,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "internal_server_error",
            "detail": str(exc) if settings.debug else "An unexpected error occurred",
            "message": "Unexpected error",
        },
    )


@app.get("/", tags=["Root"], summary="API landing page")
async def root():
    return {
        "success": True,
        "service": settings.app_name,
        "developer": __author__,
        "version": __version__,
        "docs": "/docs",
        "endpoints": {
            "info": "/api/info?url=...",
            "download": "/api/download?url=...&quality=720",
            "formats": "/api/formats?url=...",
            "file": "/api/file?url=...&quality=best",
            "audio": "/api/audio?url=...",
            "platforms": "/api/platforms",
            "health": "/api/health",
        },
        "message": "VANTHRO Media Downloader API is running",
    }


@app.get(
    "/api/health",
    tags=["Health"],
    summary="Health check",
    description="Lightweight readiness probe for Render and load balancers.",
)
async def health():
    return {
        "success": True,
        "status": "healthy",
        "service": "vanthro-media-downloader",
        "version": settings.version,
        "environment": settings.environment,
        "message": "OK",
    }


# Routers
app.include_router(info.router, prefix="/api")
app.include_router(download.router, prefix="/api")
app.include_router(formats.router, prefix="/api")
app.include_router(platforms.router, prefix="/api")
