from __future__ import annotations

import asyncio
import logging
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

import yt_dlp

from app.config import settings

logger = logging.getLogger(__name__)

INSTAGRAM_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?instagram\.com/"
    r"(?:reel|reels|p|tv|stories|share)/[A-Za-z0-9_\-./?=&%]+",
    re.IGNORECASE,
)



class DownloadError(Exception):
    pass


@dataclass
class DownloadResult:
    file_path: Path
    title: str | None


def extract_instagram_url(text: str) -> str | None:
    if not text:
        return None
    match = INSTAGRAM_URL_RE.search(text)
    return match.group(0) if match else None


def _extract_sync(url: str, target_dir: Path) -> DownloadResult:
    target_dir.mkdir(parents=True, exist_ok=True)
    uid = uuid.uuid4().hex
    outtmpl = str(target_dir / f"{uid}.%(ext)s")

    opts = {
        "outtmpl": outtmpl,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "format": "mp4/best",
        "retries": 3,
        "socket_timeout": 30,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            ),
        },
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as e:  # noqa: BLE001
        raise DownloadError(str(e)) from e

    if not info:
        raise DownloadError("Не удалось получить информацию о видео")

    for ext in ("mp4", "mkv", "webm", "jpg", "jpeg", "png"):
        candidate = target_dir / f"{uid}.{ext}"
        if candidate.exists():
            return DownloadResult(file_path=candidate, title=info.get("title"))

    for path in target_dir.glob(f"{uid}.*"):
        return DownloadResult(file_path=path, title=info.get("title"))

    raise DownloadError("Файл не найден после скачивания")


async def download_instagram_video(url: str) -> DownloadResult:
    """Асинхронно (в отдельном потоке) скачивает видео/историю."""
    loop = asyncio.get_running_loop()
    logger.info("Downloading: %s", url)
    return await loop.run_in_executor(None, _extract_sync, url, settings.download_dir)
