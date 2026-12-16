"""Temporary file cleanup utilities for VANTHRO."""
from __future__ import annotations

import asyncio
import logging
import shutil
import time
from pathlib import Path

logger = logging.getLogger("vanthro.cleanup")


def sweep_temp_dir(temp_path: Path, ttl_seconds: int) -> int:
    """Remove files/dirs older than ``ttl_seconds`` from ``temp_path``.

    Returns number of removed entries.
    """
    now = time.time()
    removed = 0
    if not temp_path.exists():
        return 0

    for entry in temp_path.iterdir():
        try:
            age = now - entry.stat().st_mtime
            if age < ttl_seconds:
                continue
            if entry.is_dir():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                entry.unlink(missing_ok=True)
            removed += 1
        except OSError as exc:
            logger.warning("Cleanup failed for %s: %s", entry, exc)
    return removed


async def background_cleanup_loop(temp_path: Path, ttl_seconds: int, interval: int = 120) -> None:
    """Periodic cleanup coroutine used by the app lifespan."""
    while True:
        try:
            removed = sweep_temp_dir(temp_path, ttl_seconds)
            if removed:
                logger.info("Cleaned %d expired temp entries", removed)
        except Exception as exc:  # pragma: no cover
            logger.exception("Cleanup loop error: %s", exc)
        await asyncio.sleep(interval)
