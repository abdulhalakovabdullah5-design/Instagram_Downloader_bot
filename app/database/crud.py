from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database.models import Download, User


# ---------- Users ----------

async def get_user_by_telegram_id(
    session: AsyncSession, telegram_id: int
) -> User | None:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def get_user_by_id(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: str | None,
    first_name: str | None,
) -> tuple[User, bool]:
    """Возвращает (user, created). Обновляет username/first_name при изменении."""
    user = await get_user_by_telegram_id(session, telegram_id)
    created = False
    if user is None:
        user = User(telegram_id=telegram_id, username=username, first_name=first_name)
        session.add(user)
        await session.flush()
        created = True
    else:
        changed = False
        if username and user.username != username:
            user.username = username
            changed = True
        if first_name and user.first_name != first_name:
            user.first_name = first_name
            changed = True
        if changed:
            await session.flush()
    return user, created


async def get_or_create_user_safe(
    session: AsyncSession,
    telegram_id: int,
    username: str | None,
    first_name: str | None,
) -> tuple[User, bool]:
    """Обёртка, устойчивая к гонкам (IntegrityError по unique telegram_id)."""
    try:
        return await get_or_create_user(session, telegram_id, username, first_name)
    except IntegrityError:
        await session.rollback()
        user = await get_user_by_telegram_id(session, telegram_id)
        if user is None:
            raise
        return user, False


async def set_ban_status(
    session: AsyncSession, telegram_id: int, banned: bool
) -> User | None:
    user = await get_user_by_telegram_id(session, telegram_id)
    if user is None:
        return None
    user.is_banned = banned
    await session.flush()
    return user


async def reset_downloads(session: AsyncSession, telegram_id: int) -> User | None:
    user = await get_user_by_telegram_id(session, telegram_id)
    if user is None:
        return None
    user.downloads_count = 0
    user.last_reset_at = datetime.now(timezone.utc)
    await session.flush()
    return user


async def increment_downloads(session: AsyncSession, user: User) -> None:
    user.downloads_count += 1
    await session.flush()


async def count_users(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(User)) or 0)


async def count_banned(session: AsyncSession) -> int:
    return int(
        await session.scalar(
            select(func.count()).select_from(User).where(User.is_banned.is_(True))
        )
        or 0
    )


async def list_users(
    session: AsyncSession, limit: int = 20, offset: int = 0
) -> Sequence[User]:
    result = await session.execute(
        select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
    )
    return result.scalars().all()


# ---------- Limit reset ----------

def _to_utc(dt: datetime) -> datetime:
    """SQLite возвращает naive datetime — считаем его UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


async def maybe_reset_user_limit(session: AsyncSession, user: User) -> bool:
    """
    Ленивый сброс: если с last_reset_at прошло >= LIMIT_RESET_HOURS
    и есть что сбрасывать — обнуляет счётчик.
    Возвращает True, если сброс произошёл.
    """
    now = datetime.now(timezone.utc)

    if user.downloads_count == 0:
        # счётчик пуст — просто подтягиваем метку, чтобы не «копить» просрочку
        user.last_reset_at = now
        await session.flush()
        return False

    last = _to_utc(user.last_reset_at)
    if now - last >= timedelta(hours=settings.limit_reset_hours):
        user.downloads_count = 0
        user.last_reset_at = now
        await session.flush()
        return True

    return False


async def reset_expired_limits(session: AsyncSession) -> int:
    """
    Массовый сброс лимитов у всех, у кого прошло >= LIMIT_RESET_HOURS.
    Возвращает количество затронутых пользователей.
    """
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=settings.limit_reset_hours)

    stmt = (
        update(User)
        .where(User.downloads_count > 0)
        .where(User.last_reset_at <= cutoff)
        .values(downloads_count=0, last_reset_at=now)
    )
    result = await session.execute(stmt)
    await session.flush()
    return int(result.rowcount or 0)


def seconds_until_reset(user: User) -> int:
    """Сколько секунд осталось до следующего сброса (0, если сбрасывать нечего)."""
    if user.downloads_count == 0:
        return 0
    last = _to_utc(user.last_reset_at)
    delta = timedelta(hours=settings.limit_reset_hours) - (
        datetime.now(timezone.utc) - last
    )
    return max(0, int(delta.total_seconds()))


# ---------- Downloads ----------

async def create_download(
    session: AsyncSession,
    user_id: int,
    url: str,
    file_path: str | None = None,
) -> Download:
    download = Download(user_id=user_id, url=url, file_path=file_path)
    session.add(download)
    await session.flush()
    return download


async def count_downloads(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(Download)) or 0)


async def user_downloads(
    session: AsyncSession, user_id: int, limit: int = 10
) -> Sequence[Download]:
    result = await session.execute(
        select(Download)
        .where(Download.user_id == user_id)
        .order_by(Download.created_at.desc())
        .limit(limit)
        .options(selectinload(Download.user))
    )
    return result.scalars().all()
