from __future__ import annotations

import asyncio
import logging
from contextlib import suppress

from app.database.crud import reset_expired_limits
from app.database.session import db

logger = logging.getLogger(__name__)


class LimitResetScheduler:
    """
    Фоновая задача: раз в `interval_seconds` сбрасывает просроченные лимиты.
    Запускается в главном event loop вместе с polling.
    """

    def __init__(self, interval_seconds: int = 3600) -> None:
        self._interval = interval_seconds
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    async def _run(self) -> None:
        logger.info("LimitResetScheduler запущен (интервал %s сек)", self._interval)
        while not self._stop.is_set():
            try:
                async with db.session() as session:
                    affected = await reset_expired_limits(session)
                if affected:
                    logger.info("Сброшен лимит у %s пользователей", affected)
            except Exception:
                logger.exception("Ошибка в LimitResetScheduler")

            try:
                await asyncio.wait_for(self._stop.wait(), timeout=self._interval)
            except asyncio.TimeoutError:
                continue
        logger.info("LimitResetScheduler остановлен")

    def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stop.clear()
        self._task = asyncio.create_task(self._run(), name="limit-reset-scheduler")

    async def stop(self) -> None:
        if not self._task:
            return
        self._stop.set()
        self._task.cancel()
        with suppress(asyncio.CancelledError):
            await self._task
        self._task = None
