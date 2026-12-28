from __future__ import annotations

from app.config import settings

# ---------- Разделители и эмодзи ----------

DIVIDER = "━━━━━━━━━━━━━━━━━━━━"

EMOJI_OK = "✅"
EMOJI_ERR = "❌"
EMOJI_WARN = "⚠️"
EMOJI_INFO = "💡"
EMOJI_STAR = "⭐"
EMOJI_LOCK = "🔒"
EMOJI_BAN = "🚫"
EMOJI_FIRE = "🔥"
EMOJI_DOWN = "📥"
EMOJI_TIME = "⏳"
EMOJI_WAIT = "⌛"
EMOJI_SPARKLE = "✨"
EMOJI_GIFT = "🎁"
EMOJI_USER = "👤"
EMOJI_USERS = "👥"
EMOJI_CHART = "📊"
EMOJI_GEAR = "🛠"
EMOJI_BOLT = "⚡"


# ---------- Прогресс-бар ----------

def progress_bar(current: int, total: int, length: int = 10) -> str:
    """Красивый прогресс-бар: ▰▰▰▰▰▱▱▱▱▱"""
    if total <= 0:
        return "▱" * length
    filled = int(length * current / total)
    filled = max(0, min(length, filled))
    return "▰" * filled + "▱" * (length - filled)


# ---------- Форматирование времени ----------

def format_eta(seconds: int) -> str:
    if seconds <= 0:
        return "скоро"
    hours, rem = divmod(seconds, 3600)
    minutes = rem // 60
    if hours:
        return f"{hours} ч {minutes} мин"
    if minutes:
        return f"{minutes} мин"
    return f"{rem} сек"


# ---------- Приветствие ----------

def welcome_new(first_name: str | None) -> str:
    name = first_name or "друг"
    return (
        f"{EMOJI_SPARKLE} <b>Добро пожаловать, {name}!</b>\n"
        f"{DIVIDER}\n\n"
        f"Я умею скачивать видео из <b>Instagram</b>:\n"
        f"  • Reels\n"
        f"  • Посты с видео\n"
        f"  • Stories\n"
        f"  • IGTV\n\n"
        f"{EMOJI_INFO} <i>Просто пришли ссылку — я всё сделаю сам.</i>"
    )


def welcome_back(first_name: str | None, left: int, seconds_left: int) -> str:
    name = first_name or "друг"
    lines = [
        f"{EMOJI_FIRE} <b>С возвращением, {name}!</b>\nЯ умею скачивать видео из Instagram:\n  • Reels\n  • Посты с видео\n  • Stories\n  • IGTV\n\n",
        DIVIDER,
        "",
        f"Осталось загрузок: <b>{left}</b> / {settings.max_downloads}",
    ]
    if seconds_left > 0:
        lines.append(
            f"{EMOJI_WAIT} Лимит обновится через ~<b>{format_eta(seconds_left)}</b>"
        )
    return "\n".join(lines)


def welcome_after_reset(first_name: str | None, left: int) -> str:
    name = first_name or "друг"
    return (
        f"{EMOJI_GIFT} <b>Лимит обновлён, {name}!</b>\n"
        f"{DIVIDER}\n\n"
        f"Прошло 24 часа — счётчик сброшен.\n"
        f"Доступно загрузок: <b>{left}</b>"
    )


# ---------- Справка ----------

HELP_TEXT = (
    f"{EMOJI_INFO} <b>Как пользоваться ботом</b>\n"
    f"{DIVIDER}\n\n"
    f"<b>1.</b> Пришли ссылку на Instagram:\n"
    f"   • <code>instagram.com/reel/…</code>\n"
    f"   • <code>instagram.com/reels/…</code>\n"
    f"   • <code>instagram.com/p/…</code>\n"
    f"   • <code>instagram.com/tv/…</code>\n"
    f"   • <code>instagram.com/stories/…</code>\n"
    f"   • <code>instagram.com/share/…</code>\n\n"
    f"<b>2.</b> Подожди немного — бот скачает и пришлёт видео\n\n"
    f"<b>3.</b> Готово! {EMOJI_OK}\n\n"
    f"{DIVIDER}\n"
    f"{EMOJI_BOLT} <b>Лимиты:</b>\n"
    f"  • <b>{settings.max_downloads}</b> загрузок на пользователя\n"
    f"  • Автосброс каждые <b>{int(settings.limit_reset_hours)}</b> часов\n\n"
    f"{EMOJI_LOCK} <i>Приватные аккаунты и истории недоступны.</i>"
)


# ---------- Ссылка не распознана ----------

NOT_LINK_TEXT = (
    f"{EMOJI_WARN} <b>Не вижу ссылку на Instagram</b>\n"
    f"{DIVIDER}\n\n"
    f"Пришли ссылку одного из форматов:\n\n"
    f"  <code>instagram.com/reel/…</code>\n"
    f"  <code>instagram.com/reels/…</code>\n"
    f"  <code>instagram.com/p/…</code>\n"
    f"  <code>instagram.com/tv/…</code>\n"
    f"  <code>instagram.com/stories/…</code>\n"
    f"  <code>instagram.com/share/…</code>"
)


# ---------- Скачивание ----------

DOWNLOADING_TEXT = (
    f"{EMOJI_TIME} <b>Скачиваю видео…</b>\n"
    f"<i>Это может занять несколько секунд</i>"
)

VIDEO_CAPTION_OK = f"{EMOJI_OK} <b>Готово!</b>  {EMOJI_DOWN}"

DOWNLOAD_FAIL_TEXT = (
    f"{EMOJI_ERR} <b>Не удалось скачать видео</b>\n"
    f"{DIVIDER}\n\n"
    f"Возможные причины:\n"
    f"  • Ссылка приватная или удалена\n"
    f"  • Видео недоступно в твоём регионе\n"
    f"  • Instagram временно блокирует загрузку\n\n"
    f"{EMOJI_INFO} Попробуй другую ссылку или повтори позже."
)

SEND_FAIL_TEXT = (
    f"{EMOJI_ERR} <b>Не удалось отправить видео</b>\n\n"
    f"{EMOJI_INFO} Видео могло быть слишком большим. "
    f"Попробуй ещё раз."
)


# ---------- Лимит исчерпан ----------

def limit_exhausted(seconds_left: int) -> str:
    return (
        f"{EMOJI_BAN} <b>Лимит исчерпан</b>\n"
        f"{DIVIDER}\n\n"
        f"Ты использовал все <b>{settings.max_downloads}</b> загрузок.\n\n"
        f"{EMOJI_WAIT} Следующий сброс через ~<b>{format_eta(seconds_left)}</b>\n\n"
        f"{EMOJI_INFO} <i>Нужно больше? Обратись к администратору.</i>"
    )


def limit_after_download(left: int, seconds_left: int) -> str:
    bar = progress_bar(settings.max_downloads - left, settings.max_downloads)
    lines = [
        f"{EMOJI_STAR} <b>Видео отправлено!</b>",
        DIVIDER,
        "",
        f"Лимит: {bar} <b>{left}</b> / {settings.max_downloads}",
    ]
    if seconds_left > 0:
        lines.append(
            f"{EMOJI_WAIT} Сброс через ~<b>{format_eta(seconds_left)}</b>"
        )
    return "\n".join(lines)


# ---------- Профиль ----------

def profile_card(
    user_id: int,
    username: str | None,
    first_name: str | None,
    downloads_used: int,
    seconds_left: int,
) -> str:
    left = max(0, settings.max_downloads - downloads_used)
    bar = progress_bar(downloads_used, settings.max_downloads)
    username_str = f"@{username}" if username else "—"
    lines = [
        f"{EMOJI_USER} <b>Профиль</b>",
        DIVIDER,
        "",
        f"<b>ID:</b> <code>{user_id}</code>",
        f"<b>Имя:</b> {first_name or '—'}",
        f"<b>Ник:</b> {username_str}",
        "",
        f"{DIVIDER}",
        f"{EMOJI_DOWN} <b>Использовано:</b> {downloads_used} / {settings.max_downloads}",
        f"Прогресс: {bar}",
        f"{EMOJI_OK} <b>Осталось:</b> {left}",
    ]
    if seconds_left > 0:
        lines.append(
            f"{EMOJI_WAIT} <b>Сброс через:</b> ~{format_eta(seconds_left)}"
        )
    return "\n".join(lines)


# ---------- Бан ----------

BANNED_MESSAGE = (
    f"{EMOJI_BAN} <b>Вы забанены</b>\n"
    f"{DIVIDER}\n\n"
    f"Обратитесь к администратору для разблокировки."
)


# ---------- Админка ----------

def admin_menu_text() -> str:
    return (
        f"{EMOJI_GEAR} <b>Админ-панель</b>\n"
        f"{DIVIDER}\n\n"
        f"Выберите действие ниже:"
    )


def admin_stats(users: int, banned: int, downloads: int) -> str:
    return (
        f"{EMOJI_CHART} <b>Статистика</b>\n"
        f"{DIVIDER}\n\n"
        f"{EMOJI_USERS} Пользователей: <b>{users}</b>\n"
        f"{EMOJI_BAN} Забанено: <b>{banned}</b>\n"
        f"{EMOJI_DOWN} Загрузок всего: <b>{downloads}</b>"
    )


def admin_users_page(lines: list[str], page: int) -> str:
    header = (
        f"{EMOJI_USERS} <b>Пользователи</b>  "
        f"<i>стр. {page + 1}</i>\n"
        f"{DIVIDER}\n"
    )
    return header + "\n".join(lines) if lines else header + "\n<i>Пусто</i>"


ADMIN_ACCESS_DENIED = f"{EMOJI_BAN} <b>Доступ запрещён</b>"

ADMIN_BAN_PROMPT = (
    f"{EMOJI_BAN} <b>Забанить пользователя</b>\n"
    f"{DIVIDER}\n\n"
    f"Отправь команду:\n"
    f"<code>/ban &lt;telegram_id&gt;</code>\n\n"
    f"{EMOJI_INFO} Пример: <code>/ban 123456789</code>"
)

ADMIN_UNBAN_PROMPT = (
    f"{EMOJI_OK} <b>Разбанить пользователя</b>\n"
    f"{DIVIDER}\n\n"
    f"Отправь команду:\n"
    f"<code>/unban &lt;telegram_id&gt;</code>\n\n"
    f"{EMOJI_INFO} Пример: <code>/unban 123456789</code>"
)

ADMIN_RESET_PROMPT = (
    f"{EMOJI_BOLT} <b>Сбросить лимит</b>\n"
    f"{DIVIDER}\n\n"
    f"Отправь команду:\n"
    f"<code>/reset &lt;telegram_id&gt;</code>\n\n"
    f"{EMOJI_INFO} Пример: <code>/reset 123456789</code>"
)


def admin_action_ok(action: str, tg_id: int) -> str:
    return f"{EMOJI_OK} <b>{action}</b>\n\nПользователь: <code>{tg_id}</code>"


def admin_action_fail(tg_id: int) -> str:
    return (
        f"{EMOJI_ERR} <b>Пользователь не найден</b>\n\n"
        f"ID: <code>{tg_id}</code>"
    )


def admin_usage_hint(command: str, example_id: int = 123456789) -> str:
    """Подсказка под конкретную команду: /ban, /unban, /reset."""
    return (
        f"{EMOJI_WARN} <b>Неверный формат команды</b>\n"
        f"{DIVIDER}\n\n"
        f"Использование:\n"
        f"<code>/{command} &lt;telegram_id&gt;</code>\n\n"
        f"{EMOJI_INFO} Пример: "
        f"<code>/{command} {example_id}</code>"
    )
