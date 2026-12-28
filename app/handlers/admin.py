from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app import texts
from app.config import settings
from app.database.crud import (
    count_banned,
    count_downloads,
    count_users,
    list_users,
    reset_downloads,
    set_ban_status,
)
from app.database.session import db
from app.keyboards.admin import admin_menu, back_to_admin_menu

logger = logging.getLogger(__name__)
router = Router(name="admin")

PAGE_SIZE = 10


def _is_admin(user_id: int) -> bool:
    return user_id in settings.admin_set


async def _safe_answer(callback: CallbackQuery, text: str | None = None, alert: bool = False) -> None:
    """callback.answer() который не роняет хендлер, если query уже устарел."""
    try:
        await callback.answer(text=text, show_alert=alert)
    except TelegramBadRequest as e:
        logger.warning("callback.answer failed: %s", e)


async def _safe_edit(callback: CallbackQuery, text: str, markup: InlineKeyboardMarkup) -> None:
    """edit_text, который не падает, если сообщение не изменилось."""
    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as e:
        # Самая частая причина: "message is not modified" — это ок
        logger.debug("edit_text skipped: %s", e)


# ============================================================
#                     КОМАНДЫ
# ============================================================

@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_ACCESS_DENIED)
        return
    await message.answer(texts.admin_menu_text(), reply_markup=admin_menu())


@router.message(Command("ban"))
async def cmd_ban(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_ACCESS_DENIED)
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer(texts.admin_usage_hint("ban"))
        return
    tg_id = int(parts[1].strip())
    if tg_id in settings.admin_set:
        await message.answer("⚠️ Нельзя забанить администратора.")
        return
    async with db.session() as session:
        user = await set_ban_status(session, tg_id, True)
    if user is None:
        await message.answer(texts.admin_action_fail(tg_id))
        return
    await message.answer(texts.admin_action_ok("Пользователь забанен 🚫", tg_id))


@router.message(Command("unban"))
async def cmd_unban(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_ACCESS_DENIED)
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer(texts.admin_usage_hint("unban"))
        return
    tg_id = int(parts[1].strip())
    async with db.session() as session:
        user = await set_ban_status(session, tg_id, False)
    if user is None:
        await message.answer(texts.admin_action_fail(tg_id))
        return
    await message.answer(texts.admin_action_ok("Пользователь разбанен ✅", tg_id))


@router.message(Command("reset"))
async def cmd_reset(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_ACCESS_DENIED)
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer(texts.admin_usage_hint("reset"))
        return
    tg_id = int(parts[1].strip())
    async with db.session() as session:
        user = await reset_downloads(session, tg_id)
    if user is None:
        await message.answer(texts.admin_action_fail(tg_id))
        return
    await message.answer(texts.admin_action_ok("Лимит сброшен ⚡", tg_id))


# ============================================================
#                  INLINE: МЕНЮ И СТАТИСТИКА
# ============================================================

@router.callback_query(F.data == "admin:menu")
async def cb_menu(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return
    await _safe_edit(callback, texts.admin_menu_text(), admin_menu())
    await _safe_answer(callback)


@router.callback_query(F.data == "admin:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return
    async with db.session() as session:
        users = await count_users(session)
        banned = await count_banned(session)
        downloads = await count_downloads(session)

    await _safe_edit(callback, texts.admin_stats(users, banned, downloads), back_to_admin_menu())
    await _safe_answer(callback)


# ============================================================
#                  INLINE: СПИСОК ПОЛЬЗОВАТЕЛЕЙ
# ============================================================

async def _render_users_page(callback: CallbackQuery, page: int) -> None:
    """Общая логика отрисовки страницы со списком. Не отвечает на callback."""
    offset = page * PAGE_SIZE
    async with db.session() as session:
        users = list(await list_users(session, limit=PAGE_SIZE + 1, offset=offset))

    has_next = len(users) > PAGE_SIZE
    users = users[:PAGE_SIZE]

    lines: list[str] = []
    kb_rows: list[list[InlineKeyboardButton]] = []

    for u in users:
        status = "🚫" if u.is_banned else "✅"
        username = f"@{u.username}" if u.username else "—"
        name = u.first_name or "—"
        lines.append(
            f"{status} <code>{u.telegram_id}</code>  {name}  {username}\n"
            f"      📥 {u.downloads_count} / {settings.max_downloads}"
        )
        # По кнопке действий на каждого пользователя
        if u.is_banned:
            kb_rows.append([
                InlineKeyboardButton(
                    text=f"✅ Разбанить {u.telegram_id}",
                    callback_data=f"admin:toggle_ban:{u.telegram_id}:0",
                ),
                InlineKeyboardButton(
                    text=f"⚡ Сброс {u.telegram_id}",
                    callback_data=f"admin:reset_limit:{u.telegram_id}",
                ),
            ])
        else:
            kb_rows.append([
                InlineKeyboardButton(
                    text=f"🚫 Забанить {u.telegram_id}",
                    callback_data=f"admin:toggle_ban:{u.telegram_id}:1",
                ),
                InlineKeyboardButton(
                    text=f"⚡ Сброс {u.telegram_id}",
                    callback_data=f"admin:reset_limit:{u.telegram_id}",
                ),
            ])

    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅", callback_data=f"admin:users:{page - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton(text="➡", callback_data=f"admin:users:{page + 1}"))
    if nav:
        kb_rows.append(nav)
    kb_rows.append([InlineKeyboardButton(text="⬅ В меню", callback_data="admin:menu")])

    text = texts.admin_users_page(lines, page)
    if not lines:
        text = f"👥 <b>Пользователи</b>\n━━━━━━━━━━━━━━━━━━━━\n\n<i>Пока пусто</i>"

    await _safe_edit(callback, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("admin:users:"))
async def cb_users(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return

    try:
        page = int(callback.data.split(":")[2])
    except (ValueError, IndexError):
        page = 0

    try:
        await _render_users_page(callback, page)
    except Exception as e:  # noqa: BLE001
        logger.exception("cb_users упал: %s", e)
        await _safe_answer(callback, "❌ Ошибка загрузки списка", alert=True)
        return

    await _safe_answer(callback)


@router.callback_query(F.data.startswith("admin:toggle_ban:"))
async def cb_toggle_ban(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return

    try:
        _, _, tg_id_str, flag = callback.data.split(":")
        tg_id = int(tg_id_str)
        make_banned = flag == "1"
    except (ValueError, IndexError):
        await _safe_answer(callback, "❌ Некорректная кнопка", alert=True)
        return

    if make_banned and tg_id in settings.admin_set:
        await _safe_answer(callback, "⚠️ Нельзя забанить администратора.", alert=True)
        return

    async with db.session() as session:
        user = await set_ban_status(session, tg_id, make_banned)

    if user is None:
        await _safe_answer(callback, "❌ Пользователь не найден", alert=True)
        return

    action = "забанен 🚫" if make_banned else "разбанен ✅"
    # Отвечаем ОДИН раз — и только потом перерисовываем
    await _safe_answer(callback, f"Пользователь {tg_id} {action}", alert=True)

    # Перерисовываем ту же страницу. Страницу вычисляем из текущего списка —
    # её номер хранить негде, но т.к. кнопки привязаны к странице, а мы
    # всегда возвращаемся на 0 после действия — этого достаточно.
    try:
        await _render_users_page(callback, 0)
    except Exception as e:  # noqa: BLE001
        logger.exception("Перерисовка после toggle_ban упала: %s", e)


@router.callback_query(F.data.startswith("admin:reset_limit:"))
async def cb_reset_limit(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return

    try:
        tg_id = int(callback.data.split(":")[2])
    except (ValueError, IndexError):
        await _safe_answer(callback, "❌ Некорректный ID", alert=True)
        return

    async with db.session() as session:
        user = await reset_downloads(session, tg_id)

    if user is None:
        await _safe_answer(callback, "❌ Пользователь не найден", alert=True)
        return

    await _safe_answer(callback, f"⚡ Лимит для {tg_id} сброшен", alert=True)

    try:
        await _render_users_page(callback, 0)
    except Exception as e:  # noqa: BLE001
        logger.exception("Перерисовка после reset_limit упала: %s", e)


# ============================================================
#      INLINE: ПОДСКАЗКИ КОМАНД (ban / unban / reset prompt)
# ============================================================

@router.callback_query(F.data == "admin:ban_prompt")
async def cb_ban_prompt(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return
    await _safe_edit(callback, texts.ADMIN_BAN_PROMPT, back_to_admin_menu())
    await _safe_answer(callback)


@router.callback_query(F.data == "admin:unban_prompt")
async def cb_unban_prompt(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return
    await _safe_edit(callback, texts.ADMIN_UNBAN_PROMPT, back_to_admin_menu())
    await _safe_answer(callback)


@router.callback_query(F.data == "admin:reset_prompt")
async def cb_reset_prompt(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await _safe_answer(callback, "🚫 Доступ запрещён", alert=True)
        return
    await _safe_edit(callback, texts.ADMIN_RESET_PROMPT, back_to_admin_menu())
    await _safe_answer(callback)
