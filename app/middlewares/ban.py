from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, Update

from app import texts
from app.config import settings
from app.database.crud import get_user_by_telegram_id
from app.database.session import db


class BanCheckMiddleware(BaseMiddleware):
    """Блокирует любые действия забаненных пользователей, кроме админов."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user_tg = None
        if isinstance(event, Update):
            if event.message and event.message.from_user:
                user_tg = event.message.from_user
            elif event.callback_query and event.callback_query.from_user:
                user_tg = event.callback_query.from_user
        elif isinstance(event, (Message, CallbackQuery)):
            user_tg = event.from_user

        if user_tg is None:
            return await handler(event, data)

        if user_tg.id in settings.admin_set:
            return await handler(event, data)

        async with db.session() as session:
            user = await get_user_by_telegram_id(session, user_tg.id)
            if user and user.is_banned:
                if isinstance(event, Message):
                    await event.answer(texts.BANNED_MESSAGE)
                elif isinstance(event, CallbackQuery):
                    await event.answer("🚫 Вы забанены.", show_alert=True)
                return None

        return await handler(event, data)
