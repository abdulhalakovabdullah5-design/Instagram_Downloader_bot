from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from app.config import settings
from app.database.session import db
from app.handlers import get_root_router
from app.middlewares.ban import BanCheckMiddleware
from app.services.scheduler import LimitResetScheduler


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="🚀 Старт и регистрация"),
            BotCommand(command="profile", description="👤 Мой профиль"),
            BotCommand(command="help", description="💡 Помощь"),
        ]
    )


async def main() -> None:
    configure_logging()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    dp.update.middleware(BanCheckMiddleware())
    dp.include_router(get_root_router())

    await db.create_all()
    await set_commands(bot)

    scheduler = LimitResetScheduler(interval_seconds=3600)
    scheduler.start()

    try:
        logging.info("Бот запущен")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await scheduler.stop()
        await bot.session.close()
        await db.dispose()
        logging.info("Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())
