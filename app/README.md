# Instagram Downloader Bot

Telegram-бот для скачивания видео из Instagram Reels / Stories.

## Стек
- Python 3.11+
- aiogram 3.x
- SQLAlchemy 2.x (async) + aiosqlite
- yt-dlp

## Возможности
- `/start` — регистрация пользователя в БД
- Отправка ссылки на Reel/Stories → скачивание видео
- Лимит 20 загрузок на пользователя, автосброс каждые 24 часа
- Админ-панель: статистика, список пользователей, бан/разбан, сброс лимита
- Забаненные пользователи не могут пользоваться ботом

## Установка
```bash
python -m venv .venv
source .venv/bin/activate       # Linux/macOS
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt

cp .env.example .env
# заполнить BOT_TOKEN и ADMIN_IDS

python -m app.main
