from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def _parse_admins(raw: str) -> tuple[int, ...]:
    ids: list[int] = []
    for chunk in raw.split(","):
        chunk = chunk.strip()
        if chunk.isdigit():
            ids.append(int(chunk))
    return tuple(ids)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_ids: tuple[int, ...]
    database_url: str
    max_downloads: int
    limit_reset_hours: float = 24.0
    download_dir: Path = field(default_factory=lambda: BASE_DIR / "downloads")

    @property
    def admin_set(self) -> set[int]:
        return set(self.admin_ids)


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN не задан в .env")

    db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///data/database.db").strip()
    return Settings(
        bot_token=token,
        admin_ids=_parse_admins(os.getenv("ADMIN_IDS", "")),
        database_url=db_url,
        max_downloads=int(os.getenv("MAX_DOWNLOADS", "20")),
        limit_reset_hours=float(os.getenv("LIMIT_RESET_HOURS", "24")),
    )


settings = load_settings()
