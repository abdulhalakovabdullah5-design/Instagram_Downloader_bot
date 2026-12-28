from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def user_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👤 Профиль", callback_data="user:profile"
                ),
                InlineKeyboardButton(
                    text="💡 Помощь", callback_data="user:help"
                ),
            ],
        ]
    )
