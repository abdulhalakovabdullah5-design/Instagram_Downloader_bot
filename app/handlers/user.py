from __future__ import annotations

import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, FSInputFile, Message

from app import texts
from app.config import settings
from app.database.crud import (
    create_download,
    get_or_create_user_safe,
    increment_downloads,
    maybe_reset_user_limit,
    seconds_until_reset,
)
from app.database.session import db
from app.keyboards.user import user_menu
from app.services.downloader import (
    DownloadError,
    download_instagram_video,
    extract_instagram_url,
)

logger = logging.getLogger(__name__)
router = Router(name="user")


def _safe_unlink(path: Path | None) -> None:
    if not path:
        return
    try:
        if path.exists():
            path.unlink()
    except Exception as e:  # noqa: BLE001
        logger.warning("Не удалось удалить файл %s: %s", path, e)


# ---------- /start ----------

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    async with db.session() as session:
        user, created = await get_or_create_user_safe(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )
        was_reset = await maybe_reset_user_limit(session, user)
        downloads_used = user.downloads_count
        left = max(0, settings.max_downloads - downloads_used)
        seconds_left = seconds_until_reset(user)

    if created:
        text = texts.welcome_new(message.from_user.first_name)
    elif was_reset:
        text = texts.welcome_after_reset(message.from_user.first_name, left)
    else:
        text = texts.welcome_back(message.from_user.first_name, left, seconds_left)

    await message.answer(text, reply_markup=user_menu())


# ---------- /help ----------

@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP_TEXT, reply_markup=user_menu())


# ---------- /profile (команда) ----------

@router.message(Command("profile"))
async def cmd_profile(message: Message) -> None:
    async with db.session() as session:
        user, _ = await get_or_create_user_safe(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )
        await maybe_reset_user_limit(session, user)
        card = texts.profile_card(
            user_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            downloads_used=user.downloads_count,
            seconds_left=seconds_until_reset(user),
        )
    await message.answer(card, reply_markup=user_menu())


# ---------- Inline кнопки пользователя ----------

@router.callback_query(F.data == "user:profile")
async def cb_profile(callback: CallbackQuery) -> None:
    async with db.session() as session:
        user, _ = await get_or_create_user_safe(
            session,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            first_name=callback.from_user.first_name,
        )
        await maybe_reset_user_limit(session, user)
        card = texts.profile_card(
            user_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            downloads_used=user.downloads_count,
            seconds_left=seconds_until_reset(user),
        )
    await callback.message.edit_text(card, reply_markup=user_menu())
    await callback.answer()


@router.callback_query(F.data == "user:help")
async def cb_help(callback: CallbackQuery) -> None:
    await callback.message.edit_text(texts.HELP_TEXT, reply_markup=user_menu())
    await callback.answer()


# ---------- Обработка ссылки ----------

@router.message(F.text)
async def handle_link(message: Message) -> None:
    url = extract_instagram_url(message.text or "")
    if not url:
        await message.answer(texts.NOT_LINK_TEXT, reply_markup=user_menu())
        return

    async with db.session() as session:
        user, _ = await get_or_create_user_safe(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )

        await maybe_reset_user_limit(session, user)

        if user.downloads_count >= settings.max_downloads:
            seconds_left = seconds_until_reset(user)
            await message.answer(texts.limit_exhausted(seconds_left))
            return

        user_id = user.id
        file_path: Path | None = None
        status_msg = await message.answer(texts.DOWNLOADING_TEXT)

        try:
            result = await download_instagram_video(url)
            file_path = result.file_path
        except DownloadError as e:
            logger.exception("DownloadError: %s", e)
            await status_msg.edit_text(texts.DOWNLOAD_FAIL_TEXT)
            return

        try:
            await message.answer_video(
                FSInputFile(file_path),
                caption=texts.VIDEO_CAPTION_OK,
                supports_streaming=True,
            )
        except Exception as e:  # noqa: BLE001
            logger.exception("Ошибка отправки видео: %s", e)
            await status_msg.edit_text(texts.SEND_FAIL_TEXT)
            _safe_unlink(file_path)
            return

        await increment_downloads(session, user)
        await create_download(
            session, user_id=user_id, url=url, file_path=str(file_path)
        )
        left = max(0, settings.max_downloads - user.downloads_count)
        seconds_left = seconds_until_reset(user)

    try:
        await status_msg.delete()
    except Exception:  # noqa: BLE001
        pass

    _safe_unlink(file_path)

    await message.answer(
        texts.limit_after_download(left, seconds_left),
        reply_markup=user_menu(),
    )
