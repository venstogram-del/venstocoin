# Venstocoin — Telegram Bot & Mini App

Полноэкранный Telegram Mini App (Web App) + бот + backend API и админ-панель для экосистемы **venstogram.uz**.

## Структура проекта

- `app/main.py` — точка входа FastAPI (раздаёт Web App, Admin UI, API и запускает Telegram-бота + FOMO-планировщик).
- `app/bot/bot.py` — Telegram-бот на `aiogram 3` (`/start`, реферальный трекинг `/start ref_USERID`, единственная inline-кнопка `🚀 Запустить Venstocoin`).
- `app/api/routes_webapp.py` — API для Mini App (`/api/auth`, `/api/onboarding`, `/api/tap`, `/api/tasks`, `/api/venstogram/link`, `/api/daily/claim`, `/api/friends`, `/api/leaderboard`).
- `app/api/routes_admin.py` — API админ-панели (`/api/admin/stats`, `/api/admin/tasks`, `/api/admin/seasons`, `/api/admin/seasons/snapshot`, `/api/admin/seasons/new`, `/api/admin/broadcast`).
- `app/services/game_logic.py` — лиги, фоновая регенерация энергии, пакетный приём тапов, античит-лимиты (скорость + энергия + Redis), 10% реферального дохода, 7-дневный Daily Streak, снимки сезонов.
- `app/services/venstogram.py` — интеграция с `venstogram.uz` и защита привязки 1-к-1.
- `app/services/notifications.py` — FOMO-уведомления (24ч / 3д / 7д) с правилом паузы после 3 безответных сообщений до нового сезона.
- `app/web/` — мобильный Web App (RU/UZ, мультитач, 3D-наклон монеты, HapticFeedback, батчинг кликов раз в 2.5 сек) и веб-админка (`/admin`).
- `render.yaml` — конфигурация деплоя на Render (Web Service + PostgreSQL + Redis).

## Локальный запуск

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Админ-панель доступна по адресу `http://localhost:8000/admin` (секрет из `.env` -> `ADMIN_SECRET`).
- Для работы Web App кнопки в самом Telegram требуется публичный HTTPS-адрес (`WEBAPP_URL` в `.env`, например после деплоя на Render или через туннель).

## Деплой на Render (в 1 клик через Blueprint)

1. Загрузите проект в GitHub-репозиторий (`.env` и `venstocoin.db` уже добавлены в `.gitignore`).
2. В Render откройте **New → Blueprint** и выберите ваш репозиторий с файлом `render.yaml`.
3. Укажите значения переменных:
   - `BOT_TOKEN` — токен вашего Telegram-бота (`@Venstocoinbot`)
   - `ADMIN_IDS` — ваш Telegram ID (например `1477103854`), чтобы админ-панель открывалась прямо внутри APP
   - `WEBAPP_URL` — можно оставить URL вашего сервиса на Render (`https://<name>.onrender.com`), либо приложение автоматически подхватит `RENDER_EXTERNAL_URL`
   - `VENSTOGRAM_API_SECRET` — секрет API `venstogram.uz` (если ещё не используется, можно поставить `VENSTOGRAM_MOCK_MODE=true`)
4. Нажмите **Apply** — Render сам создаст PostgreSQL, Redis, запустит `uvicorn app.main:app --host 0.0.0.0 --port $PORT` и автоматически подключит Telegram webhook на `/bot/webhook`.

## Тесты

```bash
pytest -v
```
