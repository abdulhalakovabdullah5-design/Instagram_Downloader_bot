from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📊 Статистика", callback_data="admin:stats"
                )
            ],
            [
                InlineKeyboardButton(
                    text="👥 Пользователи", callback_data="admin:users:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🚫 Забанить", callback_data="admin:ban_prompt"
                ),
                InlineKeyboardButton(
                    text="✅ Разбанить", callback_data="admin:unban_prompt"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="⚡ Сбросить лимит", callback_data="admin:reset_prompt"
                )
            ],
        ]
    )


def back_to_admin_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅ Назад", callback_data="admin:menu")]
        ]
    )


def users_nav(page: int, has_next: bool) -> InlineKeyboardMarkup:
    row: list[InlineKeyboardButton] = []
    if page > 0:
        row.append(
            InlineKeyboardButton(text="⬅", callback_data=f"admin:users:{page - 1}")
        )
    if has_next:
        row.append(
            InlineKeyboardButton(text="➡", callback_data=f"admin:users:{page + 1}")
        )
    kb_rows = []
    if row:
        kb_rows.append(row)
    kb_rows.append([InlineKeyboardButton(text="⬅ В меню", callback_data="admin:menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb_rows)

def user_actions_kb(tg_id: int, is_banned: bool) -> InlineKeyboardMarkup:
    """Кнопки действий для конкретного пользователя."""
    if is_banned:
        toggle = InlineKeyboardButton(
            text="✅ Разбанить", callback_data=f"admin:toggle_ban:{tg_id}:0"
        )
    else:
        toggle = InlineKeyboardButton(
            text="🚫 Забанить", callback_data=f"admin:toggle_ban:{tg_id}:1"
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [toggle],
            [
                InlineKeyboardButton(
                    text="⚡ Сбросить лимит",
                    callback_data=f"admin:reset_limit:{tg_id}",
                )
            ],
        ]
    )